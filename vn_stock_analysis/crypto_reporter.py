"""
Rich terminal reporter for crypto analysis.
Extends the stock reporter with crypto-specific fields (market cap, ATH, etc.)
"""

from __future__ import annotations

from typing import Optional

import pandas as pd
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns
from rich import box

from .reporter import _color


def print_crypto_report(
    ticker: str,
    df: pd.DataFrame,
    signals: dict,
    overall: str,
    coin_info: Optional[dict] = None,
    console: Optional[Console] = None,
) -> None:
    """Print a full crypto analysis report."""
    console = console or Console()
    last = df.iloc[-1]
    prev = df.iloc[-2] if len(df) > 1 else last

    pct_change = (last["close"] - prev["close"]) / prev["close"] * 100
    change_color = "green" if pct_change >= 0 else "red"
    arrow = "▲" if pct_change >= 0 else "▼"

    def fmt_usd(v) -> str:
        if v is None:
            return "–"
        if v >= 1_000_000_000:
            return f"${v/1e9:.2f}B"
        if v >= 1_000_000:
            return f"${v/1e6:.2f}M"
        return f"${v:,.2f}"

    name = coin_info.get("name", ticker) if coin_info else ticker
    rank = coin_info.get("market_cap_rank") if coin_info else None

    header_lines = [f"[bold white]{ticker}  {name}[/bold white]"]
    if rank:
        header_lines.append(f"[dim]CoinGecko Rank #{rank}[/dim]")
    header_lines += [
        f"\n[bold {change_color}]Giá: ${last['close']:,.4f}  {arrow} {pct_change:+.2f}% (1 ngày)[/bold {change_color}]",
    ]
    if coin_info:
        p7 = coin_info.get("price_change_7d_pct")
        p30 = coin_info.get("price_change_30d_pct")
        parts = []
        if p7 is not None:
            c = "green" if p7 >= 0 else "red"
            parts.append(f"[{c}]7 ngày: {p7:+.2f}%[/{c}]")
        if p30 is not None:
            c = "green" if p30 >= 0 else "red"
            parts.append(f"[{c}]30 ngày: {p30:+.2f}%[/{c}]")
        if parts:
            header_lines.append("  ".join(parts))
    header_lines.append(f"[dim]Ngày: {last['time'].strftime('%d/%m/%Y')}[/dim]")

    console.print(Panel("\n".join(header_lines), title="[bold cyan]PHÂN TÍCH CRYPTO[/bold cyan]", expand=False))

    # ── Statistics ─────────────────────────────────────────────────────────
    stat_table = Table(box=box.ROUNDED, show_header=True, header_style="bold cyan")
    stat_table.add_column("Chỉ số", style="dim", width=22)
    stat_table.add_column("Giá trị", justify="right")

    high_all = df["high"].max()
    low_all = df["low"].min()
    avg_vol = df["volume"].tail(20).mean()

    stats = [
        ("Mở cửa", f"${last['open']:,.4f}"),
        ("Cao nhất phiên", f"${last['high']:,.4f}"),
        ("Thấp nhất phiên", f"${last['low']:,.4f}"),
        ("Đóng cửa", f"${last['close']:,.4f}"),
        ("Cao nhất (lịch sử chart)", f"${high_all:,.4f}"),
        ("Thấp nhất (lịch sử chart)", f"${low_all:,.4f}"),
        ("KL TB 20 phiên", fmt_usd(avg_vol)),
    ]
    if coin_info:
        if coin_info.get("market_cap_usd"):
            stats.append(("Vốn hóa thị trường", fmt_usd(coin_info["market_cap_usd"])))
        if coin_info.get("ath_usd"):
            stats.append(("ATH (mọi thời đại)", f"${coin_info['ath_usd']:,.4f}"))
        if coin_info.get("ath_change_pct") is not None:
            stats.append(("% so với ATH", f"{coin_info['ath_change_pct']:+.2f}%"))

    for name_s, val in stats:
        stat_table.add_row(name_s, val)

    # ── Signals ─────────────────────────────────────────────────────────────
    sig_table = Table(box=box.ROUNDED, show_header=True, header_style="bold magenta")
    sig_table.add_column("Chỉ báo", style="dim", width=14)
    sig_table.add_column("Giá trị", justify="right", width=14)
    sig_table.add_column("Tín hiệu", justify="center", width=14)
    sig_table.add_column("Ghi chú", width=38)

    for ind_name, data in signals.items():
        sig = data["signal"]
        val = data["value"]
        if val is None:
            val_str = "–"
        elif isinstance(val, float):
            val_str = f"{val:,.4f}" if val < 1 else f"{val:,.2f}"
        else:
            val_str = f"{val:,}"
        sig_table.add_row(
            ind_name,
            val_str,
            f"[{_color(sig)}]{sig}[/{_color(sig)}]",
            data["note"],
        )

    console.print(Columns([stat_table, sig_table]))

    console.print(
        Panel(
            f"[{_color(overall)}]  {overall}  [/{_color(overall)}]",
            title="[bold white]KHUYẾN NGHỊ TỔNG HỢP[/bold white]",
            expand=False,
        )
    )
    console.print()


def build_crypto_summary(
    results: list[dict],
    console: Optional[Console] = None,
) -> None:
    console = console or Console()
    table = Table(
        title="Bảng Tóm Tắt Phân Tích Crypto",
        box=box.ROUNDED,
        show_header=True,
        header_style="bold cyan",
    )
    cols = [
        ("Token", "left", 8),
        ("Giá (USD)", "right", 12),
        ("% 24h", "right", 8),
        ("% 7 ngày", "right", 9),
        ("RSI", "right", 6),
        ("MACD", "center", 10),
        ("Vốn hóa", "right", 12),
        ("Tổng hợp", "center", 16),
    ]
    for name, justify, width in cols:
        table.add_column(name, justify=justify, width=width)

    for r in results:
        sig = r.get("overall", "–")
        mcap = r.get("market_cap_usd")
        if mcap and mcap >= 1e9:
            mcap_str = f"${mcap/1e9:.2f}B"
        elif mcap and mcap >= 1e6:
            mcap_str = f"${mcap/1e6:.1f}M"
        else:
            mcap_str = "–"

        close = r.get("close", 0)
        close_str = f"{close:,.4f}" if close < 10 else f"{close:,.2f}"

        table.add_row(
            r.get("ticker", "–"),
            f"${close_str}",
            f"{r.get('pct_24h', 0):+.2f}%",
            f"{r.get('pct_7d', 0):+.2f}%" if r.get("pct_7d") is not None else "–",
            str(r.get("rsi", "–")),
            r.get("macd_sig", "–"),
            mcap_str,
            f"[{_color(sig)}]{sig}[/{_color(sig)}]",
        )
    console.print(table)
