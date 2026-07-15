#!/usr/bin/env python3
"""
Phân tích cổ phiếu chứng khoán Việt Nam
========================================

Cách dùng:
  python analyze.py VNM
  python analyze.py VNM ACB HPG VHM --start 2024-01-01
  python analyze.py VNM --start 2023-01-01 --end 2024-12-31 --interval 1W --output ./charts
  python analyze.py --list-exchange HSX
  python analyze.py --search ngan hang

Examples:
  python analyze.py VNM ACB HPG              # phân tích 3 mã, 1 năm gần nhất
  python analyze.py VNM --output ./reports   # xuất chart HTML vào thư mục ./reports
  python analyze.py --list-exchange UPCOM    # liệt kê mã UPCOM
  python analyze.py --search "ngan hang"     # tìm kiếm mã theo từ khóa
"""

from __future__ import annotations

import argparse
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

# Silence vnstock promotional output
import os
os.environ.setdefault("VNSTOCK_NO_BANNER", "1")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Phân tích kỹ thuật cổ phiếu Việt Nam",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("symbols", nargs="*", help="Mã cổ phiếu (VD: VNM ACB HPG)")
    parser.add_argument("--start", default=None, help="Ngày bắt đầu YYYY-MM-DD (mặc định: 1 năm trước)")
    parser.add_argument("--end", default=None, help="Ngày kết thúc YYYY-MM-DD (mặc định: hôm nay)")
    parser.add_argument("--interval", default="1D", choices=["1", "5", "15", "1H", "1D", "1W", "1M"],
                        help="Khung thời gian (mặc định: 1D)")
    parser.add_argument("--source", default="VCI", choices=["VCI", "TCBS"],
                        help="Nguồn dữ liệu (mặc định: VCI)")
    parser.add_argument("--output", default=None, metavar="DIR",
                        help="Thư mục xuất chart HTML (nếu không đặt thì không xuất)")
    parser.add_argument("--list-exchange", metavar="EXCHANGE",
                        help="Liệt kê mã cổ phiếu theo sàn (HSX / HNX / UPCOM)")
    parser.add_argument("--search", metavar="KEYWORD",
                        help="Tìm kiếm mã cổ phiếu theo từ khóa")
    parser.add_argument("--no-chart", action="store_true",
                        help="Bỏ qua việc tạo chart (chỉ in báo cáo text)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    from rich.console import Console
    from rich import print as rprint

    console = Console()

    # ── List exchange ──────────────────────────────────────────────────────
    if args.list_exchange:
        from vn_stock_analysis.data_fetcher import get_symbols_by_exchange
        console.print(f"\n[bold cyan]Danh sách cổ phiếu sàn {args.list_exchange.upper()}[/bold cyan]\n")
        df = get_symbols_by_exchange(args.list_exchange, source=args.source)
        from rich.table import Table
        from rich import box
        tbl = Table(box=box.SIMPLE, show_header=True, header_style="bold magenta")
        for col in df.columns:
            tbl.add_column(col)
        for _, row in df.iterrows():
            tbl.add_row(*[str(v) for v in row])
        console.print(tbl)
        return

    # ── Search symbol ──────────────────────────────────────────────────────
    if args.search:
        from vn_stock_analysis.data_fetcher import search_symbol
        console.print(f"\n[bold cyan]Kết quả tìm kiếm: '{args.search}'[/bold cyan]\n")
        df = search_symbol(args.search, source=args.source)
        console.print(df.to_string(index=False))
        return

    # ── Analyse stocks ─────────────────────────────────────────────────────
    if not args.symbols:
        console.print("[red]Vui lòng cung cấp ít nhất một mã cổ phiếu.[/red]")
        console.print("Ví dụ:  python analyze.py VNM ACB HPG")
        sys.exit(1)

    from vn_stock_analysis.data_fetcher import get_price_history, get_company_info
    from vn_stock_analysis.technical_analysis import add_all_indicators, generate_signals, overall_signal
    from vn_stock_analysis.reporter import print_stock_report, build_summary_table
    from vn_stock_analysis.visualizer import build_full_chart, build_comparison_chart

    symbols = [s.upper() for s in args.symbols]
    summary_rows = []
    price_data: dict = {}

    for symbol in symbols:
        console.rule(f"[bold cyan]{symbol}[/bold cyan]")
        console.print(f"[dim]Đang tải dữ liệu {symbol}...[/dim]")

        try:
            df = get_price_history(
                symbol,
                start=args.start,
                end=args.end,
                interval=args.interval,
                source=args.source,
            )
        except Exception as e:
            console.print(f"[red]Lỗi khi tải dữ liệu {symbol}: {e}[/red]")
            continue

        if df.empty:
            console.print(f"[yellow]Không có dữ liệu cho {symbol}[/yellow]")
            continue

        df = add_all_indicators(df)
        signals = generate_signals(df)
        sig_overall = overall_signal(signals)

        company_info: dict = {}
        try:
            company_info = get_company_info(symbol, source=args.source)
        except Exception:
            pass

        print_stock_report(symbol, df, signals, sig_overall, company_info, console=console)

        last = df.iloc[-1]
        prev = df.iloc[-2] if len(df) > 1 else last
        pct_change = (last["close"] - prev["close"]) / prev["close"] * 100

        summary_rows.append({
            "symbol": symbol,
            "close": last["close"],
            "pct_change": pct_change,
            "rsi": round(df["rsi"].iloc[-1], 1) if "rsi" in df.columns else "–",
            "macd": round(df["macd"].iloc[-1], 4) if "macd" in df.columns else "–",
            "sma_trend": signals.get("SMA Trend", {}).get("signal", "–"),
            "bollinger": signals.get("Bollinger", {}).get("signal", "–"),
            "overall": sig_overall,
        })

        price_data[symbol] = df

        # Generate chart
        if args.output and not args.no_chart:
            console.print(f"[dim]Đang tạo chart cho {symbol}...[/dim]")
            try:
                build_full_chart(df, symbol, output_dir=args.output)
                console.print(f"[green]Chart đã lưu: {args.output}/{symbol}_analysis.html[/green]")
            except Exception as e:
                console.print(f"[yellow]Không thể tạo chart: {e}[/yellow]")

    # ── Multi-stock summary ────────────────────────────────────────────────
    if len(summary_rows) > 1:
        console.rule("[bold white]BẢNG TÓM TẮT[/bold white]")
        build_summary_table(summary_rows, console=console)

        # Comparison chart
        if args.output and not args.no_chart and len(price_data) > 1:
            try:
                build_comparison_chart(price_data, output_dir=args.output)
                console.print(f"[green]Chart so sánh: {args.output}/comparison.html[/green]")
            except Exception as e:
                console.print(f"[yellow]Không thể tạo chart so sánh: {e}[/yellow]")

    elif len(summary_rows) == 0:
        console.print("[red]Không có dữ liệu nào được phân tích.[/red]")


if __name__ == "__main__":
    main()
