"""
Generates a rich text / terminal report for a single stock.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

import pandas as pd
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns
from rich import box


_SIGNAL_COLORS = {
    "MUA MANH": "bold green",
    "MUA": "green",
    "GIU": "yellow",
    "TRUNG TINH": "white",
    "TRUNG TINH / GIU": "white",
    "THEO DOI": "cyan",
    "RANG DONG": "cyan",
    "TANG": "green",
    "CHU Y": "bold yellow",
    "BINH THUONG": "white",
    "GIAM": "red",
    "BAN": "red",
    "BAN MANH": "bold red",
}


def _color(signal: str) -> str:
    return _SIGNAL_COLORS.get(signal, "white")


def print_stock_report(
    symbol: str,
    df: pd.DataFrame,
    signals: dict,
    overall: str,
    company_info: Optional[dict] = None,
    console: Optional[Console] = None,
) -> None:
    """Print a full stock analysis report to the terminal."""
    console = console or Console()
    last = df.iloc[-1]
    prev = df.iloc[-2] if len(df) > 1 else last

    pct_change = (last["close"] - prev["close"]) / prev["close"] * 100
    change_color = "green" if pct_change >= 0 else "red"
    arrow = "▲" if pct_change >= 0 else "▼"

    # ── Header ─────────────────────────────────────────────────────────────
    header_lines = [
        f"[bold white]{symbol}[/bold white]",
    ]
    if company_info and company_info.get("company_name"):
        header_lines.append(f"[dim]{company_info['company_name']}[/dim]")
    if company_info and company_info.get("exchange"):
        header_lines.append(f"[dim]Sàn: {company_info['exchange']}[/dim]")

    header_lines += [
        f"\n[bold {change_color}]Giá: {last['close']:,.2f}  {arrow} {pct_change:+.2f}%[/bold {change_color}]",
        f"[dim]Khối lượng: {int(last['volume']):,}  |  Ngày: {last['time'].strftime('%d/%m/%Y')}[/dim]",
    ]
    console.print(Panel("\n".join(header_lines), title="[bold cyan]BÁO CÁO PHÂN TÍCH CỔ PHIẾU[/bold cyan]", expand=False))

    # ── Price Statistics ───────────────────────────────────────────────────
    stat_table = Table(box=box.ROUNDED, show_header=True, header_style="bold cyan")
    stat_table.add_column("Chỉ số", style="dim", width=20)
    stat_table.add_column("Giá trị", justify="right")

    high_52 = df["high"].tail(252).max()
    low_52 = df["low"].tail(252).min()
    avg_vol = int(df["volume"].tail(20).mean())

    stats = [
        ("Mở cửa", f"{last['open']:,.2f}"),
        ("Cao nhất phiên", f"{last['high']:,.2f}"),
        ("Thấp nhất phiên", f"{last['low']:,.2f}"),
        ("Đóng cửa", f"{last['close']:,.2f}"),
        ("Cao 52 tuần", f"{high_52:,.2f}"),
        ("Thấp 52 tuần", f"{low_52:,.2f}"),
        ("KL TB 20 phiên", f"{avg_vol:,}"),
    ]
    for name, val in stats:
        stat_table.add_row(name, val)

    # ── Signals ────────────────────────────────────────────────────────────
    sig_table = Table(box=box.ROUNDED, show_header=True, header_style="bold magenta")
    sig_table.add_column("Chỉ báo", style="dim", width=14)
    sig_table.add_column("Giá trị", justify="right", width=12)
    sig_table.add_column("Tín hiệu", justify="center", width=14)
    sig_table.add_column("Ghi chú", width=38)

    for ind_name, data in signals.items():
        sig = data["signal"]
        val_str = f"{data['value']:,}" if data["value"] is not None else "–"
        sig_table.add_row(
            ind_name,
            val_str,
            f"[{_color(sig)}]{sig}[/{_color(sig)}]",
            data["note"],
        )

    console.print(Columns([stat_table, sig_table]))

    # ── Overall ────────────────────────────────────────────────────────────
    console.print(
        Panel(
            f"[{_color(overall)}]  {overall}  [/{_color(overall)}]",
            title="[bold white]KHUYẾN NGHỊ TỔNG HỢP[/bold white]",
            expand=False,
        )
    )
    console.print()


def build_summary_table(
    results: list[dict],
    console: Optional[Console] = None,
) -> None:
    """Print a multi-stock summary table."""
    console = console or Console()
    table = Table(
        title="Bảng Tóm Tắt Phân Tích",
        box=box.ROUNDED,
        show_header=True,
        header_style="bold cyan",
    )
    cols = [
        ("Mã CK", "left", 8),
        ("Giá", "right", 10),
        ("% Ngày", "right", 8),
        ("RSI", "right", 6),
        ("MACD", "right", 10),
        ("SMA Trend", "center", 10),
        ("Bollinger", "center", 12),
        ("Tổng hợp", "center", 14),
    ]
    for name, justify, width in cols:
        table.add_column(name, justify=justify, width=width)

    for r in results:
        sig = r.get("overall", "–")
        table.add_row(
            r.get("symbol", "–"),
            f"{r.get('close', 0):,.2f}",
            f"{r.get('pct_change', 0):+.2f}%",
            str(r.get("rsi", "–")),
            str(r.get("macd", "–")),
            r.get("sma_trend", "–"),
            r.get("bollinger", "–"),
            f"[{_color(sig)}]{sig}[/{_color(sig)}]",
        )
    console.print(table)
