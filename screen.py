#!/usr/bin/env python3
"""
Crypto Screener – Tìm cặp USDT trên khung tuần nằm trên EMA20
==============================================================

Cách dùng:
  python3 screen.py                          # top 200 cặp thanh khoản cao, lọc EMA20
  python3 screen.py --top 500 --min-vol 1M   # mở rộng
  python3 screen.py --above-only             # chỉ hiện cặp TRÊN EMA20
  python3 screen.py --output results.csv     # xuất CSV
  python3 screen.py --min-vol 10M --rsi-max 60  # lọc thêm RSI

Nguồn dữ liệu: OKX public API (không cần API key)
"""

from __future__ import annotations

import argparse
import sys
import warnings
from datetime import datetime

import pandas as pd

warnings.filterwarnings("ignore")


def parse_vol(s: str) -> float:
    s = s.upper().replace(",", "")
    if s.endswith("B"):
        return float(s[:-1]) * 1_000_000_000
    if s.endswith("M"):
        return float(s[:-1]) * 1_000_000
    if s.endswith("K"):
        return float(s[:-1]) * 1_000
    return float(s)


def parse_args():
    p = argparse.ArgumentParser(
        description="Tìm cặp crypto/USDT khung tuần trên EMA20",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("--top", type=int, default=200,
                   help="Số cặp thanh khoản cao nhất cần scan (mặc định: 200)")
    p.add_argument("--min-vol", default="5M",
                   help="Khối lượng 24h tối thiểu (VD: 5M, 10M, 1B) – mặc định: 5M")
    p.add_argument("--tf", "--bar", default="1W", dest="tf",
                   choices=["1D", "2D", "3D", "1W", "1M", "4H", "12H"],
                   help="Khung thời gian (mặc định: 1W). VD: --tf 3D")
    p.add_argument("--above-only", action="store_true",
                   help="Chỉ hiện cặp đang TRÊN EMA20")
    p.add_argument("--ema-up", action="store_true",
                   help="Chỉ hiện cặp có EMA20 đang hướng lên")
    p.add_argument("--rsi-min", type=float, default=None,
                   help="RSI tối thiểu (VD: 40)")
    p.add_argument("--rsi-max", type=float, default=None,
                   help="RSI tối đa (VD: 70)")
    p.add_argument("--above-ema50", action="store_true",
                   help="Lọc thêm: giá cũng trên EMA50")
    p.add_argument("--workers", type=int, default=10,
                   help="Số luồng xử lý song song (mặc định: 10)")
    p.add_argument("--output", default=None, metavar="FILE.csv",
                   help="Xuất kết quả ra file CSV")
    p.add_argument("--limit", type=int, default=None,
                   help="Chỉ hiển thị N cặp đầu tiên trong bảng kết quả")
    return p.parse_args()


def fmt_price(v: float) -> str:
    if v >= 1_000:
        return f"{v:,.2f}"
    if v >= 1:
        return f"{v:.4f}"
    if v >= 0.01:
        return f"{v:.6f}"
    return f"{v:.8f}"


def fmt_vol(v: float) -> str:
    if v >= 1e9:
        return f"${v/1e9:.2f}B"
    if v >= 1e6:
        return f"${v/1e6:.1f}M"
    if v >= 1e3:
        return f"${v/1e3:.0f}K"
    return f"${v:.0f}"


def main():
    args = parse_args()
    min_vol = parse_vol(args.min_vol)

    from rich.console import Console
    from rich.table import Table
    from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn
    from rich import box
    from rich.panel import Panel

    console = Console()

    tf = args.tf
    console.print(Panel(
        f"[bold cyan]Crypto Screener – EMA20 khung {tf}[/bold cyan]\n"
        f"[dim]Scan: top {args.top} cặp USDT | Min vol 24h: {args.min_vol} | "
        f"TF: {tf} | Nguồn: OKX[/dim]\n"
        f"[dim]Thời gian: {datetime.now().strftime('%d/%m/%Y %H:%M')}[/dim]",
        expand=False,
    ))

    from vn_stock_analysis.screener import run_screener

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TextColumn("({task.completed}/{task.total})"),
        TimeElapsedColumn(),
        console=console,
        transient=True,
    ) as progress:
        task = progress.add_task(f"Đang quét dữ liệu khung {tf}...", total=args.top)

        def on_progress(done, total):
            progress.update(task, completed=done, total=total)

        df = run_screener(
            min_vol_usdt=min_vol,
            top_n=args.top,
            workers=args.workers,
            progress_cb=on_progress,
            bar=tf,
        )

    if df.empty:
        console.print("[red]Không tìm thấy dữ liệu. Thử giảm --min-vol.[/red]")
        sys.exit(1)

    # ── Apply filters ────────────────────────────────────────────────────────
    df_filtered = df.copy()

    if args.above_only:
        df_filtered = df_filtered[df_filtered["above_ema20"] == True]
    if args.ema_up:
        df_filtered = df_filtered[df_filtered["ema20_up"] == True]
    if args.above_ema50:
        df_filtered = df_filtered[df_filtered["above_ema50"] == True]
    if args.rsi_min is not None:
        df_filtered = df_filtered[df_filtered["rsi_weekly"] >= args.rsi_min]
    if args.rsi_max is not None:
        df_filtered = df_filtered[df_filtered["rsi_weekly"] <= args.rsi_max]

    above_df = df_filtered[df_filtered["above_ema20"] == True]
    below_df = df_filtered[df_filtered["above_ema20"] == False]

    total_scanned = len(df)
    total_above = len(df[df["above_ema20"] == True])
    total_below = len(df[df["above_ema20"] == False])

    console.print(
        f"\n[bold]Kết quả scan:[/bold] {total_scanned} cặp  |  "
        f"[green]Trên EMA20: {total_above}[/green]  |  "
        f"[red]Dưới EMA20: {total_below}[/red]"
    )
    pct_above = total_above / total_scanned * 100 if total_scanned else 0
    bar_len = 40
    filled = int(bar_len * pct_above / 100)
    bar = "[green]" + "█" * filled + "[/green]" + "[red]" + "░" * (bar_len - filled) + "[/red]"
    console.print(f"Sức mạnh thị trường: {bar}  [bold]{pct_above:.1f}%[/bold] trên EMA20 ({tf})")

    display_limit = args.limit
    # Perf column labels depend on timeframe
    short_label, mid_label = {
        "1W": ("4W %", "12W %"),
        "3D": ("30D %", "90D %"),
        "2D": ("30D %", "90D %"),
        "1D": ("30D %", "90D %"),
    }.get(tf, ("Short %", "Mid %"))

    def build_table(data: pd.DataFrame, title: str, color: str) -> Table:
        tbl = Table(
            title=title,
            box=box.ROUNDED,
            show_header=True,
            header_style=f"bold {color}",
        )
        tbl.add_column("#", justify="right", width=4, style="dim")
        tbl.add_column("Token", style=f"bold {color}", width=10)
        tbl.add_column("Giá (USDT)", justify="right", width=14)
        tbl.add_column("EMA20", justify="right", width=14)
        tbl.add_column("% vs EMA20", justify="right", width=10)
        tbl.add_column("EMA20↑", justify="center", width=7)
        tbl.add_column(f"RSI ({tf})", justify="right", width=8)
        tbl.add_column(short_label, justify="right", width=8)
        tbl.add_column(mid_label, justify="right", width=9)
        tbl.add_column("Vol 24h", justify="right", width=10)
        tbl.add_column("% 24h", justify="right", width=8)

        rows = data if display_limit is None else data.head(display_limit)
        for i, (_, r) in enumerate(rows.iterrows(), 1):
            dist = r["dist_ema20_pct"]
            dist_color = "green" if dist >= 0 else "red"
            dist_str = f"[{dist_color}]{dist:+.2f}%[/{dist_color}]"

            slope_str = "[green]↑[/green]" if r["ema20_up"] else "[red]↓[/red]"

            rsi = r["rsi_weekly"]
            if pd.isna(rsi):
                rsi_str = "–"
            elif rsi >= 70:
                rsi_str = f"[red]{rsi:.1f}[/red]"
            elif rsi <= 30:
                rsi_str = f"[cyan]{rsi:.1f}[/cyan]"
            else:
                rsi_str = f"{rsi:.1f}"

            def pct_str(v):
                if v is None or (isinstance(v, float) and pd.isna(v)):
                    return "–"
                c = "green" if v >= 0 else "red"
                return f"[{c}]{v:+.1f}%[/{c}]"

            chg24 = r["change_24h_pct"]
            chg_color = "green" if chg24 >= 0 else "red"

            tbl.add_row(
                str(i),
                r["symbol"],
                fmt_price(r["close"]),
                fmt_price(r["ema20"]),
                dist_str,
                slope_str,
                rsi_str,
                pct_str(r["perf_4w_pct"]),
                pct_str(r["perf_12w_pct"]),
                fmt_vol(r["vol_usdt_24h"]),
                f"[{chg_color}]{chg24:+.2f}%[/{chg_color}]",
            )
        return tbl

    # ── Print ABOVE EMA20 ────────────────────────────────────────────────────
    if not above_df.empty:
        console.print()
        above_sorted = above_df.sort_values("dist_ema20_pct", ascending=False)
        console.print(build_table(
            above_sorted,
            f"Trên EMA20 khung {tf} ({len(above_df)} cặp) – sắp xếp theo khoảng cách",
            "green",
        ))

    # ── Print BELOW EMA20 (if not above-only) ───────────────────────────────
    if not args.above_only and not below_df.empty:
        console.print()
        below_sorted = below_df.sort_values("dist_ema20_pct", ascending=True)
        console.print(build_table(
            below_sorted,
            f"Dưới EMA20 khung {tf} ({len(below_df)} cặp)",
            "red",
        ))

    # ── Export CSV ──────────────────────────────────────────────────────────
    if args.output:
        df_filtered.to_csv(args.output, index=False)
        console.print(f"\n[green]Đã xuất {len(df_filtered)} dòng → {args.output}[/green]")

    console.print()


if __name__ == "__main__":
    main()
