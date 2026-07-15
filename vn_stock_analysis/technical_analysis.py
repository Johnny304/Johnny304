"""
Technical indicators computed on an OHLCV DataFrame.

All functions accept a DataFrame with at least columns:
  time, open, high, low, close, volume

and return a copy of that DataFrame with additional indicator columns.
"""

from __future__ import annotations

import pandas as pd
import numpy as np


# ── Moving Averages ─────────────────────────────────────────────────────────


def add_sma(df: pd.DataFrame, periods: list[int] = (20, 50, 200)) -> pd.DataFrame:
    df = df.copy()
    for p in periods:
        df[f"sma_{p}"] = df["close"].rolling(window=p).mean()
    return df


def add_ema(df: pd.DataFrame, periods: list[int] = (12, 26)) -> pd.DataFrame:
    df = df.copy()
    for p in periods:
        df[f"ema_{p}"] = df["close"].ewm(span=p, adjust=False).mean()
    return df


# ── RSI ─────────────────────────────────────────────────────────────────────


def add_rsi(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    df = df.copy()
    delta = df["close"].diff()
    gain = delta.clip(lower=0).rolling(window=period).mean()
    loss = (-delta.clip(upper=0)).rolling(window=period).mean()
    rs = gain / loss.replace(0, np.nan)
    df["rsi"] = 100 - (100 / (1 + rs))
    return df


# ── MACD ────────────────────────────────────────────────────────────────────


def add_macd(
    df: pd.DataFrame,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
) -> pd.DataFrame:
    df = df.copy()
    ema_fast = df["close"].ewm(span=fast, adjust=False).mean()
    ema_slow = df["close"].ewm(span=slow, adjust=False).mean()
    df["macd"] = ema_fast - ema_slow
    df["macd_signal"] = df["macd"].ewm(span=signal, adjust=False).mean()
    df["macd_hist"] = df["macd"] - df["macd_signal"]
    return df


# ── Bollinger Bands ─────────────────────────────────────────────────────────


def add_bollinger(
    df: pd.DataFrame,
    period: int = 20,
    std_dev: float = 2.0,
) -> pd.DataFrame:
    df = df.copy()
    mid = df["close"].rolling(window=period).mean()
    std = df["close"].rolling(window=period).std()
    df["bb_upper"] = mid + std_dev * std
    df["bb_mid"] = mid
    df["bb_lower"] = mid - std_dev * std
    df["bb_width"] = (df["bb_upper"] - df["bb_lower"]) / df["bb_mid"]
    return df


# ── Volume ──────────────────────────────────────────────────────────────────


def add_volume_ma(df: pd.DataFrame, period: int = 20) -> pd.DataFrame:
    df = df.copy()
    df[f"vol_ma_{period}"] = df["volume"].rolling(window=period).mean()
    return df


def add_obv(df: pd.DataFrame) -> pd.DataFrame:
    """On-Balance Volume."""
    df = df.copy()
    direction = np.sign(df["close"].diff())
    direction.iloc[0] = 0
    df["obv"] = (df["volume"] * direction).cumsum()
    return df


# ── ATR ─────────────────────────────────────────────────────────────────────


def add_atr(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    df = df.copy()
    prev_close = df["close"].shift(1)
    tr = pd.concat(
        [
            df["high"] - df["low"],
            (df["high"] - prev_close).abs(),
            (df["low"] - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    df["atr"] = tr.rolling(window=period).mean()
    return df


# ── Stochastic Oscillator ────────────────────────────────────────────────────


def add_stochastic(
    df: pd.DataFrame, k_period: int = 14, d_period: int = 3
) -> pd.DataFrame:
    df = df.copy()
    low_min = df["low"].rolling(window=k_period).min()
    high_max = df["high"].rolling(window=k_period).max()
    df["stoch_k"] = 100 * (df["close"] - low_min) / (high_max - low_min).replace(0, np.nan)
    df["stoch_d"] = df["stoch_k"].rolling(window=d_period).mean()
    return df


# ── Aggregate helper ────────────────────────────────────────────────────────


def add_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Add all standard indicators in one call."""
    df = add_sma(df, [20, 50, 200])
    df = add_ema(df, [12, 26])
    df = add_rsi(df)
    df = add_macd(df)
    df = add_bollinger(df)
    df = add_volume_ma(df)
    df = add_obv(df)
    df = add_atr(df)
    df = add_stochastic(df)
    return df


# ── Signals ─────────────────────────────────────────────────────────────────


def generate_signals(df: pd.DataFrame) -> dict:
    """
    Derive trading signals from the most recent row of a fully-enriched DataFrame.
    Returns a dict with signal name → (signal: str, value: float | None, note: str).
    """
    if df.empty:
        return {}

    row = df.iloc[-1]
    prev = df.iloc[-2] if len(df) > 1 else row
    signals: dict[str, dict] = {}

    # RSI
    if "rsi" in df.columns and pd.notna(row["rsi"]):
        rsi = row["rsi"]
        if rsi < 30:
            sig, note = "MUA MANH", "Vùng quá bán (< 30)"
        elif rsi < 45:
            sig, note = "MUA", "RSI thấp, có thể hồi phục"
        elif rsi > 70:
            sig, note = "BAN MANH", "Vùng quá mua (> 70)"
        elif rsi > 55:
            sig, note = "BAN", "RSI cao, cân nhắc chốt lời"
        else:
            sig, note = "TRUNG TINH", "RSI trung tính (45–55)"
        signals["RSI"] = {"signal": sig, "value": round(rsi, 2), "note": note}

    # MACD crossover
    if "macd" in df.columns and pd.notna(row["macd"]):
        macd_cross = row["macd"] - row["macd_signal"]
        prev_cross = prev["macd"] - prev["macd_signal"]
        if macd_cross > 0 and prev_cross <= 0:
            sig, note = "MUA", "MACD cắt lên Signal line"
        elif macd_cross < 0 and prev_cross >= 0:
            sig, note = "BAN", "MACD cắt xuống Signal line"
        elif macd_cross > 0:
            sig, note = "GIU", "MACD trên Signal line"
        else:
            sig, note = "THEO DOI", "MACD dưới Signal line"
        signals["MACD"] = {"signal": sig, "value": round(row["macd"], 4), "note": note}

    # SMA 20/50 trend
    if "sma_20" in df.columns and "sma_50" in df.columns:
        if pd.notna(row["sma_20"]) and pd.notna(row["sma_50"]):
            close = row["close"]
            if close > row["sma_20"] > row["sma_50"]:
                sig, note = "TANG", "Giá > SMA20 > SMA50 – xu hướng tăng"
            elif close < row["sma_20"] < row["sma_50"]:
                sig, note = "GIAM", "Giá < SMA20 < SMA50 – xu hướng giảm"
            else:
                sig, note = "RANG DONG", "Giá nằm giữa các đường MA"
            signals["SMA Trend"] = {
                "signal": sig,
                "value": round(row["sma_20"], 2),
                "note": note,
            }

    # Bollinger Bands
    if "bb_upper" in df.columns and pd.notna(row["bb_upper"]):
        close = row["close"]
        if close >= row["bb_upper"]:
            sig, note = "BAN", "Giá chạm dải trên Bollinger"
        elif close <= row["bb_lower"]:
            sig, note = "MUA", "Giá chạm dải dưới Bollinger"
        else:
            sig, note = "TRUNG TINH", "Giá trong dải Bollinger"
        signals["Bollinger"] = {"signal": sig, "value": round(close, 2), "note": note}

    # Volume surge
    if "vol_ma_20" in df.columns and pd.notna(row["vol_ma_20"]) and row["vol_ma_20"] > 0:
        vol_ratio = row["volume"] / row["vol_ma_20"]
        if vol_ratio >= 2.0:
            sig, note = "CHU Y", f"Khối lượng bùng nổ ({vol_ratio:.1f}x MA20)"
        elif vol_ratio >= 1.5:
            sig, note = "TANG", f"Khối lượng cao ({vol_ratio:.1f}x MA20)"
        else:
            sig, note = "BINH THUONG", f"Khối lượng bình thường ({vol_ratio:.1f}x MA20)"
        signals["Volume"] = {"signal": sig, "value": int(row["volume"]), "note": note}

    # Stochastic
    if "stoch_k" in df.columns and pd.notna(row["stoch_k"]):
        k = row["stoch_k"]
        d = row.get("stoch_d", k)
        if k < 20:
            sig, note = "MUA", "Stochastic K < 20 – quá bán"
        elif k > 80:
            sig, note = "BAN", "Stochastic K > 80 – quá mua"
        else:
            sig, note = "TRUNG TINH", f"%K={k:.1f}"
        signals["Stochastic"] = {"signal": sig, "value": round(k, 2), "note": note}

    return signals


def overall_signal(signals: dict) -> str:
    """Aggregate individual signals into one overall recommendation."""
    score_map = {
        "MUA MANH": 2,
        "MUA": 1,
        "GIU": 0,
        "TRUNG TINH": 0,
        "RANG DONG": 0,
        "TANG": 1,
        "BINH THUONG": 0,
        "CHU Y": 0,
        "THEO DOI": 0,
        "GIAM": -1,
        "BAN": -1,
        "BAN MANH": -2,
    }
    total = sum(score_map.get(v["signal"], 0) for v in signals.values())
    n = len(signals)
    avg = total / n if n else 0
    if avg >= 1.2:
        return "MUA MANH"
    if avg >= 0.4:
        return "MUA"
    if avg <= -1.2:
        return "BAN MANH"
    if avg <= -0.4:
        return "BAN"
    return "TRUNG TINH / GIU"
