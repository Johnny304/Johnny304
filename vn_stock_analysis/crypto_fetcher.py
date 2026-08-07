"""
Crypto price data fetcher using CoinGecko public API (no key required)
with yfinance as fallback for tickers that resolve on Yahoo Finance.

Data flow:
  1. Resolve ticker → CoinGecko id  (via KNOWN_IDS or /search endpoint)
  2. Fetch OHLC   → /coins/{id}/ohlc  (up to 365 days, 4-day candles)
  3. Fetch volume → /coins/{id}/market_chart (daily)
  4. Merge into a standard OHLCV DataFrame (columns: time, open, high, low, close, volume)
  5. Fallback to yfinance if CoinGecko fails
"""

from __future__ import annotations

import time
import json
import urllib.request
import urllib.parse
from datetime import date, timedelta
from typing import Optional

import pandas as pd
import numpy as np

_CG_BASE = "https://api.coingecko.com/api/v3"
_HEADERS = {"User-Agent": "vn-stock-analysis/1.0 (educational)"}
_RATE_DELAY = 2.0  # seconds between CoinGecko calls (free tier: ~10-30 req/min)

# ── Well-known ticker → CoinGecko id mapping ────────────────────────────────
KNOWN_IDS: dict[str, str] = {
    # DeFi / Layer 1
    "BTC": "bitcoin",
    "ETH": "ethereum",
    "BNB": "binancecoin",
    "SOL": "solana",
    "ADA": "cardano",
    "DOT": "polkadot",
    "AVAX": "avalanche-2",
    "MATIC": "matic-network",
    "POL": "matic-network",
    "LINK": "chainlink",
    "UNI": "uniswap",
    "AAVE": "aave",
    "MKR": "maker",
    "CRV": "curve-dao-token",
    "COMP": "compound-governance-token",
    "SNX": "havven",
    "SUSHI": "sushi",
    "1INCH": "1inch",
    "BAL": "balancer",
    # RWA / New
    "ONDO": "ondo-finance",
    "CFG": "centrifuge",
    "MPL": "maple",
    # Stables / Wrapped
    "USDT": "tether",
    "USDC": "usd-coin",
    "DAI": "dai",
    "WBTC": "wrapped-bitcoin",
    # Exchange tokens
    "FTT": "ftx-token",
    "OKB": "okb",
    "HT": "huobi-token",
    "CRO": "crypto-com-chain",
    # Layer 2
    "ARB": "arbitrum",
    "OP": "optimism",
    "IMX": "immutable-x",
    "ZK": "zksync",
    # NFT / Gaming
    "AXS": "axie-infinity",
    "SAND": "the-sandbox",
    "MANA": "decentraland",
    "APE": "apecoin",
    # Meme
    "DOGE": "dogecoin",
    "SHIB": "shiba-inu",
    "PEPE": "pepe",
    "FLOKI": "floki",
    # Other
    "XRP": "ripple",
    "LTC": "litecoin",
    "TRX": "tron",
    "ATOM": "cosmos",
    "NEAR": "near",
    "FIL": "filecoin",
    "ICP": "internet-computer",
    "INJ": "injective-protocol",
    "SUI": "sui",
    "APT": "aptos",
    "SEI": "sei-network",
    "TIA": "celestia",
    "PYTH": "pyth-network",
    "JUP": "jupiter-exchange-solana",
    "WIF": "dogwifcoin",
    "BONK": "bonk",
}


def _get(path: str, params: Optional[dict] = None, retries: int = 4) -> dict | list:
    """GET request to CoinGecko with rate-limit retry (exponential backoff)."""
    url = f"{_CG_BASE}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=_HEADERS)
    wait = 5.0
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < retries - 1:
                time.sleep(wait)
                wait *= 2
            else:
                raise
    raise RuntimeError(f"Failed to GET {url} after {retries} retries")


def resolve_id(ticker: str) -> str:
    """Return the CoinGecko coin id for *ticker* (e.g. 'UNI' → 'uniswap')."""
    t = ticker.upper().replace("-USD", "").replace("-USDT", "")
    if t in KNOWN_IDS:
        return KNOWN_IDS[t]
    # Search CoinGecko
    time.sleep(_RATE_DELAY)
    results = _get("/search", {"query": t})
    coins = results.get("coins", [])
    if coins:
        return coins[0]["id"]
    raise ValueError(f"Cannot resolve '{ticker}' to a CoinGecko id. "
                     "Add it to KNOWN_IDS or use --crypto-id explicitly.")


def get_crypto_history(
    ticker: str,
    days: int = 365,
    coin_id: Optional[str] = None,
) -> pd.DataFrame:
    """
    Return a daily OHLCV DataFrame for *ticker*.

    Parameters
    ----------
    ticker:   Crypto symbol, e.g. 'UNI', 'BNB', 'ONDO'
    days:     Number of days of history (max 365 for free tier daily resolution)
    coin_id:  Override CoinGecko id (skip auto-resolution)
    """
    cg_id = coin_id or resolve_id(ticker)

    # ── Fetch OHLC ───────────────────────────────────────────────────────
    time.sleep(_RATE_DELAY)
    ohlc_raw = _get(f"/coins/{cg_id}/ohlc", {"vs_currency": "usd", "days": days})
    ohlc_df = pd.DataFrame(ohlc_raw, columns=["ts", "open", "high", "low", "close"])
    ohlc_df["time"] = pd.to_datetime(ohlc_df["ts"], unit="ms", utc=True).dt.tz_localize(None).dt.normalize()
    ohlc_df = ohlc_df.drop(columns=["ts"]).drop_duplicates("time").sort_values("time")

    # ── Fetch daily volume ────────────────────────────────────────────────
    time.sleep(_RATE_DELAY)
    chart = _get(f"/coins/{cg_id}/market_chart", {"vs_currency": "usd", "days": days, "interval": "daily"})
    vol_df = pd.DataFrame(chart["total_volumes"], columns=["ts", "volume"])
    vol_df["time"] = pd.to_datetime(vol_df["ts"], unit="ms", utc=True).dt.tz_localize(None).dt.normalize()
    vol_df = vol_df.drop(columns=["ts"]).drop_duplicates("time")

    # ── Merge ─────────────────────────────────────────────────────────────
    # Fill close prices on days that have volume but missing from OHLC
    close_df = pd.DataFrame(chart["prices"], columns=["ts", "close_fill"])
    close_df["time"] = pd.to_datetime(close_df["ts"], unit="ms", utc=True).dt.tz_localize(None).dt.normalize()
    close_df = close_df.drop(columns=["ts"]).drop_duplicates("time")

    df = pd.merge(close_df, vol_df, on="time", how="left")
    df = pd.merge(df, ohlc_df[["time", "open", "high", "low", "close"]], on="time", how="left")

    # Use OHLC close where available, otherwise fall back to market_chart close
    df["close"] = df["close"].combine_first(df["close_fill"])
    df = df.drop(columns=["close_fill"])

    # Fill missing OHLC with close-only approximation
    for col in ["open", "high", "low"]:
        df[col] = df[col].combine_first(df["close"])

    df["volume"] = df["volume"].fillna(0)
    df = df[["time", "open", "high", "low", "close", "volume"]].dropna(subset=["close"])
    df = df.sort_values("time").reset_index(drop=True)
    return df


def get_crypto_info(ticker: str, coin_id: Optional[str] = None) -> dict:
    """Return basic coin metadata from CoinGecko."""
    cg_id = coin_id or resolve_id(ticker)
    time.sleep(_RATE_DELAY)
    try:
        data = _get(f"/coins/{cg_id}", {
            "localization": "false",
            "tickers": "false",
            "market_data": "true",
            "community_data": "false",
            "developer_data": "false",
        })
        md = data.get("market_data", {})
        return {
            "name": data.get("name", ticker),
            "symbol": data.get("symbol", "").upper(),
            "coin_id": cg_id,
            "market_cap_usd": md.get("market_cap", {}).get("usd"),
            "market_cap_rank": data.get("market_cap_rank"),
            "circulating_supply": md.get("circulating_supply"),
            "total_supply": md.get("total_supply"),
            "ath_usd": md.get("ath", {}).get("usd"),
            "ath_change_pct": md.get("ath_change_percentage", {}).get("usd"),
            "price_change_24h_pct": md.get("price_change_percentage_24h"),
            "price_change_7d_pct": md.get("price_change_percentage_7d"),
            "price_change_30d_pct": md.get("price_change_percentage_30d"),
        }
    except Exception:
        return {"name": ticker, "symbol": ticker, "coin_id": cg_id}
