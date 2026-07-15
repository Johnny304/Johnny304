"""
Fetches OHLCV data and company info for Vietnamese stocks (HOSE / HNX / UPCOM)
using the vnstock 4.x API.
"""

from __future__ import annotations

import warnings
import logging
from datetime import date, timedelta
from typing import Optional

import pandas as pd

warnings.filterwarnings("ignore")
logging.getLogger("vnstock").setLevel(logging.ERROR)

# Suppress vnstock promotional banners
try:
    import vnai as _vnai_mod  # type: ignore

    def _silent(*_a, **_kw):
        pass

    for _attr in ("exec_time", "show_ads", "check_update"):
        if hasattr(_vnai_mod, _attr):
            try:
                setattr(_vnai_mod, _attr, _silent)
            except Exception:
                pass
except Exception:
    pass


def get_price_history(
    symbol: str,
    start: Optional[str] = None,
    end: Optional[str] = None,
    interval: str = "1D",
    source: str = "VCI",
) -> pd.DataFrame:
    """Return OHLCV DataFrame for *symbol*.

    Parameters
    ----------
    symbol:   Ticker (e.g. 'VNM', 'ACB', 'HPG')
    start:    'YYYY-MM-DD', defaults to 1 year ago
    end:      'YYYY-MM-DD', defaults to today
    interval: '1D', '1W', '1M', '1H', '15', '5', '1'
    source:   Data source – 'VCI' (default) or 'TCBS'
    """
    from vnstock.api.quote import Quote  # lazy import to skip banner at module level

    if end is None:
        end = date.today().isoformat()
    if start is None:
        start = (date.today() - timedelta(days=365)).isoformat()

    q = Quote(symbol=symbol.upper(), source=source)
    df = q.history(start=start, end=end, interval=interval)
    df["time"] = pd.to_datetime(df["time"])
    df = df.sort_values("time").reset_index(drop=True)
    return df


def get_all_symbols(source: str = "VCI") -> pd.DataFrame:
    """Return a DataFrame of all listed tickers with exchange and sector info."""
    from vnstock.api.listing import Listing

    listing = Listing(source=source)
    df = listing.symbols_by_exchange()
    return df


def get_symbols_by_exchange(exchange: str = "HSX", source: str = "VCI") -> pd.DataFrame:
    """Return tickers for a specific exchange (HSX / HNX / UPCOM)."""
    df = get_all_symbols(source=source)
    return df[df["exchange"].str.upper() == exchange.upper()].reset_index(drop=True)


def search_symbol(query: str, source: str = "VCI") -> pd.DataFrame:
    """Search for a ticker by keyword."""
    from vnstock.api.listing import Listing

    listing = Listing(source=source)
    return listing.search_symbol(query)


def get_company_info(symbol: str, source: str = "VCI") -> dict:
    """Return basic company information for *symbol*."""
    from vnstock import Vnstock  # type: ignore

    try:
        stock = Vnstock().stock(symbol=symbol.upper(), source=source)
        info = stock.company.overview()
        if hasattr(info, "to_dict"):
            return info.iloc[0].to_dict() if len(info) > 0 else {}
        return {}
    except Exception:
        return {}


def get_financial_ratios(symbol: str, source: str = "VCI") -> pd.DataFrame:
    """Return financial ratios (P/E, P/B, ROE, ROA …) for *symbol*."""
    from vnstock import Vnstock  # type: ignore

    try:
        stock = Vnstock().stock(symbol=symbol.upper(), source=source)
        return stock.finance.ratio(period="year", lang="en")
    except Exception:
        return pd.DataFrame()
