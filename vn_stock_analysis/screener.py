"""
Crypto screener using OKX public market data API.

Screens all USDT spot pairs listed on OKX for:
  - Weekly EMA20 alignment (price > / < EMA20)
  - Additional filters: trend strength, RSI, volume
"""

from __future__ import annotations

import json
import time
import urllib.request
import urllib.parse
from typing import Optional

import pandas as pd
import numpy as np

_OKX = "https://www.okx.com/api/v5"
_HEADERS = {"User-Agent": "crypto-screener/1.0"}
_CALL_DELAY = 0.25   # ~4 calls/sec sequential – safe for OKX free tier


def _get(path: str, params: Optional[dict] = None) -> dict:
    url = f"{_OKX}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=_HEADERS)
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read())


# ── Data fetching ────────────────────────────────────────────────────────────


def get_all_usdt_tickers() -> pd.DataFrame:
    """
    Return DataFrame of all USDT spot pairs with current price and 24h volume.
    Columns: symbol, last, vol_usdt_24h, change_24h_pct
    """
    data = _get("/market/tickers", {"instType": "SPOT"})
    rows = []
    for d in data["data"]:
        if not d["instId"].endswith("-USDT"):
            continue
        try:
            last = float(d["last"]) if d["last"] else 0
            vol = float(d["volCcy24h"]) if d["volCcy24h"] else 0
            open24 = float(d["open24h"]) if d["open24h"] else last
            chg = (last - open24) / open24 * 100 if open24 else 0
            rows.append({
                "symbol": d["instId"],
                "last": last,
                "vol_usdt_24h": vol,
                "change_24h_pct": round(chg, 2),
            })
        except (ValueError, ZeroDivisionError):
            continue
    df = pd.DataFrame(rows)
    return df.sort_values("vol_usdt_24h", ascending=False).reset_index(drop=True)


def get_candles(symbol: str, bar: str = "1W", limit: int = 100) -> pd.DataFrame:
    """
    Fetch up to *limit* candles for *symbol* from OKX.

    Parameters
    ----------
    bar : OKX interval – '1D', '2D', '3D', '1W', '1M', '4H', …

    Returns DataFrame: time, open, high, low, close, volume (base), vol_usdt
    """
    try:
        data = _get("/market/history-candles", {
            "instId": symbol,
            "bar": bar,
            "limit": limit,
        })
        candles = data.get("data", [])
        if not candles:
            return pd.DataFrame()
        rows = []
        for c in candles:
            # [ts, open, high, low, close, vol_base, vol_ccy, vol_quote, confirm]
            rows.append({
                "time": pd.Timestamp(int(c[0]), unit="ms"),
                "open": float(c[1]),
                "high": float(c[2]),
                "low": float(c[3]),
                "close": float(c[4]),
                "volume": float(c[5]),
                "vol_usdt": float(c[7]) if len(c) > 7 else float(c[5]),
            })
        df = pd.DataFrame(rows).sort_values("time").reset_index(drop=True)
        return df
    except Exception:
        return pd.DataFrame()


def get_weekly_candles(symbol: str, limit: int = 100) -> pd.DataFrame:
    """Backward-compatible alias for weekly candles."""
    return get_candles(symbol, bar="1W", limit=limit)


# ── Indicators (fast, numpy-based) ──────────────────────────────────────────


def calc_ema(series: pd.Series, period: int) -> pd.Series:
    return series.ewm(span=period, adjust=False).mean()


def calc_rsi(series: pd.Series, period: int = 14) -> float:
    delta = series.diff().dropna()
    if len(delta) < period:
        return float("nan")
    gain = delta.clip(lower=0).rolling(period).mean().iloc[-1]
    loss = (-delta.clip(upper=0)).rolling(period).mean().iloc[-1]
    if loss == 0:
        return 100.0
    return round(100 - 100 / (1 + gain / loss), 2)


def calc_atr(df: pd.DataFrame, period: int = 14) -> float:
    prev = df["close"].shift(1)
    tr = pd.concat([
        df["high"] - df["low"],
        (df["high"] - prev).abs(),
        (df["low"] - prev).abs(),
    ], axis=1).max(axis=1)
    return tr.rolling(period).mean().iloc[-1]


# ── Screener core ─────────────────────────────────────────────────────────────


def _screen_symbol(symbol: str, bar: str = "1W") -> Optional[dict]:
    """Fetch OHLCV and compute EMA20 signal for one symbol on *bar* timeframe."""
    df = get_candles(symbol, bar=bar, limit=100)
    if len(df) < 22:   # need at least 22 bars for stable EMA20
        return None

    close = df["close"]
    ema20 = calc_ema(close, 20)
    ema50 = calc_ema(close, 50) if len(df) >= 52 else pd.Series([float("nan")] * len(df))

    last_close = close.iloc[-1]
    last_ema20 = ema20.iloc[-1]
    last_ema50 = ema50.iloc[-1]

    if pd.isna(last_ema20) or last_ema20 == 0:
        return None

    above_ema20 = last_close > last_ema20
    above_ema50 = last_close > last_ema50 if not pd.isna(last_ema50) else None

    dist_ema20 = (last_close - last_ema20) / last_ema20 * 100
    rsi = calc_rsi(close, 14)

    atr = calc_atr(df, 14)
    atr_pct = atr / last_close * 100 if last_close > 0 else float("nan")

    # Short / medium lookbacks (~30d / ~90d) depending on timeframe
    # 1W → 5 / 13 bars; 3D → 10 / 30 bars; 1D → 30 / 90 bars
    short_n, mid_n = {
        "1W": (5, 13),
        "3D": (10, 30),
        "2D": (15, 45),
        "1D": (30, 90),
    }.get(bar, (5, 13))

    perf_short = (last_close / close.iloc[-short_n] - 1) * 100 if len(close) >= short_n else float("nan")
    perf_mid = (last_close / close.iloc[-mid_n] - 1) * 100 if len(close) >= mid_n else float("nan")

    ema20_slope = (last_ema20 - ema20.iloc[-4]) / ema20.iloc[-4] * 100 if len(ema20) >= 4 else 0
    ema20_up = ema20_slope > 0

    return {
        "symbol": symbol.replace("-USDT", ""),
        "close": last_close,
        "ema20": round(last_ema20, 6),
        "dist_ema20_pct": round(dist_ema20, 2),
        "above_ema20": above_ema20,
        "above_ema50": above_ema50,
        "ema20_slope_pct": round(ema20_slope, 3),
        "ema20_up": ema20_up,
        "rsi_weekly": rsi,   # RSI on selected TF (name kept for CSV compat)
        "perf_4w_pct": round(perf_short, 2) if not pd.isna(perf_short) else None,
        "perf_12w_pct": round(perf_mid, 2) if not pd.isna(perf_mid) else None,
        "atr_pct": round(atr_pct, 2) if not pd.isna(atr_pct) else None,
        "candles": len(df),
        "bar": bar,
    }


def run_screener(
    min_vol_usdt: float = 5_000_000,
    top_n: int = 300,
    workers: int = 8,       # kept for API compat, not used (sequential mode)
    progress_cb=None,
    bar: str = "1W",
) -> pd.DataFrame:
    """
    Screen all OKX USDT spot pairs for EMA20 position on *bar* timeframe.

    Parameters
    ----------
    min_vol_usdt : Minimum 24h USDT volume filter
    top_n        : Max number of pairs to screen (sorted by volume)
    workers      : Unused (sequential mode for OKX stability)
    progress_cb  : Optional callback(done, total) for progress reporting
    bar          : OKX candle interval – '1W', '3D', '1D', …

    Returns
    -------
    DataFrame with all screened pairs, sorted by above_ema20 + dist_ema20_pct
    """
    tickers = get_all_usdt_tickers()
    tickers = tickers[tickers["vol_usdt_24h"] >= min_vol_usdt].head(top_n)

    symbols = tickers["symbol"].tolist()
    total = len(symbols)
    results = []

    for i, sym in enumerate(symbols):
        time.sleep(_CALL_DELAY)
        result = _screen_symbol(sym, bar=bar)
        if result:
            row = tickers[tickers["symbol"] == sym].iloc[0]
            result["vol_usdt_24h"] = row["vol_usdt_24h"]
            result["change_24h_pct"] = row["change_24h_pct"]
            results.append(result)
        if progress_cb:
            progress_cb(i + 1, total)

    df = pd.DataFrame(results)
    if df.empty:
        return df

    df = df.sort_values(
        ["above_ema20", "dist_ema20_pct"],
        ascending=[False, False],
    ).reset_index(drop=True)
    return df
