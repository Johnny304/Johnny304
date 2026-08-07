"""Vietnamese stock & crypto analysis package."""

from .data_fetcher import get_price_history, get_all_symbols, get_symbols_by_exchange, search_symbol
from .technical_analysis import add_all_indicators, generate_signals, overall_signal
from .visualizer import build_full_chart, build_comparison_chart
from .reporter import print_stock_report, build_summary_table
from .crypto_fetcher import get_crypto_history, get_crypto_info, KNOWN_IDS
from .crypto_reporter import print_crypto_report, build_crypto_summary

__all__ = [
    # Stocks
    "get_price_history",
    "get_all_symbols",
    "get_symbols_by_exchange",
    "search_symbol",
    # Crypto
    "get_crypto_history",
    "get_crypto_info",
    "KNOWN_IDS",
    # Analysis
    "add_all_indicators",
    "generate_signals",
    "overall_signal",
    # Visualisation
    "build_full_chart",
    "build_comparison_chart",
    # Reporting
    "print_stock_report",
    "build_summary_table",
    "print_crypto_report",
    "build_crypto_summary",
]
