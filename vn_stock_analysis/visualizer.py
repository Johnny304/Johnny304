"""
Chart generation for Vietnamese stock analysis.
Produces interactive Plotly HTML charts and static PNG files.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


_DEFAULT_COLORS = {
    "up": "#26a69a",
    "down": "#ef5350",
    "sma_20": "#f39c12",
    "sma_50": "#9b59b6",
    "sma_200": "#2980b9",
    "ema_12": "#e74c3c",
    "ema_26": "#3498db",
    "bb": "rgba(100,149,237,0.3)",
    "bb_mid": "#63b3ed",
    "macd": "#2196F3",
    "signal": "#FF9800",
    "hist_pos": "#26a69a",
    "hist_neg": "#ef5350",
    "rsi": "#7c3aed",
    "volume": "#546E7A",
    "vol_ma": "#FF5722",
}


def build_full_chart(
    df: pd.DataFrame,
    symbol: str,
    title: Optional[str] = None,
    output_dir: Optional[str] = None,
) -> str:
    """
    Build a comprehensive interactive chart with:
      - Row 1: Candlestick + SMA/EMA/Bollinger
      - Row 2: Volume + MA
      - Row 3: MACD
      - Row 4: RSI + Stochastic

    Returns the HTML string; also writes to *output_dir* if provided.
    """
    title = title or f"{symbol} – Phân Tích Kỹ Thuật"

    row_heights = [0.50, 0.15, 0.18, 0.17]
    fig = make_subplots(
        rows=4,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.02,
        row_heights=row_heights,
        subplot_titles=("Giá & Chỉ báo MA/BB", "Khối Lượng", "MACD", "RSI / Stochastic"),
    )

    # ── Row 1: Candlestick ────────────────────────────────────────────────
    fig.add_trace(
        go.Candlestick(
            x=df["time"],
            open=df["open"],
            high=df["high"],
            low=df["low"],
            close=df["close"],
            name="Giá",
            increasing_line_color=_DEFAULT_COLORS["up"],
            decreasing_line_color=_DEFAULT_COLORS["down"],
        ),
        row=1,
        col=1,
    )

    for col, color, name in [
        ("sma_20", _DEFAULT_COLORS["sma_20"], "SMA 20"),
        ("sma_50", _DEFAULT_COLORS["sma_50"], "SMA 50"),
        ("sma_200", _DEFAULT_COLORS["sma_200"], "SMA 200"),
        ("ema_12", _DEFAULT_COLORS["ema_12"], "EMA 12"),
        ("ema_26", _DEFAULT_COLORS["ema_26"], "EMA 26"),
    ]:
        if col in df.columns:
            fig.add_trace(
                go.Scatter(x=df["time"], y=df[col], name=name, line=dict(color=color, width=1)),
                row=1,
                col=1,
            )

    if "bb_upper" in df.columns:
        fig.add_trace(
            go.Scatter(
                x=df["time"],
                y=df["bb_upper"],
                name="BB Upper",
                line=dict(color="#63b3ed", width=1, dash="dash"),
            ),
            row=1,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=df["time"],
                y=df["bb_lower"],
                name="BB Lower",
                fill="tonexty",
                fillcolor=_DEFAULT_COLORS["bb"],
                line=dict(color="#63b3ed", width=1, dash="dash"),
            ),
            row=1,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=df["time"],
                y=df["bb_mid"],
                name="BB Mid",
                line=dict(color=_DEFAULT_COLORS["bb_mid"], width=1),
            ),
            row=1,
            col=1,
        )

    # ── Row 2: Volume ─────────────────────────────────────────────────────
    colors = [
        _DEFAULT_COLORS["up"] if c >= o else _DEFAULT_COLORS["down"]
        for c, o in zip(df["close"], df["open"])
    ]
    fig.add_trace(
        go.Bar(x=df["time"], y=df["volume"], name="KL", marker_color=colors, showlegend=False),
        row=2,
        col=1,
    )
    if "vol_ma_20" in df.columns:
        fig.add_trace(
            go.Scatter(
                x=df["time"],
                y=df["vol_ma_20"],
                name="Vol MA20",
                line=dict(color=_DEFAULT_COLORS["vol_ma"], width=1),
            ),
            row=2,
            col=1,
        )

    # ── Row 3: MACD ───────────────────────────────────────────────────────
    if "macd" in df.columns:
        hist_colors = [
            _DEFAULT_COLORS["hist_pos"] if v >= 0 else _DEFAULT_COLORS["hist_neg"]
            for v in df["macd_hist"]
        ]
        fig.add_trace(
            go.Bar(
                x=df["time"],
                y=df["macd_hist"],
                name="MACD Hist",
                marker_color=hist_colors,
                showlegend=False,
            ),
            row=3,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=df["time"],
                y=df["macd"],
                name="MACD",
                line=dict(color=_DEFAULT_COLORS["macd"], width=1.5),
            ),
            row=3,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=df["time"],
                y=df["macd_signal"],
                name="Signal",
                line=dict(color=_DEFAULT_COLORS["signal"], width=1.5),
            ),
            row=3,
            col=1,
        )

    # ── Row 4: RSI + Stochastic ───────────────────────────────────────────
    if "rsi" in df.columns:
        fig.add_trace(
            go.Scatter(
                x=df["time"],
                y=df["rsi"],
                name="RSI (14)",
                line=dict(color=_DEFAULT_COLORS["rsi"], width=1.5),
            ),
            row=4,
            col=1,
        )
        for level, color, dash in [(70, "red", "dash"), (30, "green", "dash"), (50, "gray", "dot")]:
            fig.add_hline(y=level, line_dash=dash, line_color=color, opacity=0.5, row=4, col=1)

    if "stoch_k" in df.columns:
        fig.add_trace(
            go.Scatter(
                x=df["time"],
                y=df["stoch_k"],
                name="%K Stoch",
                line=dict(color="#f06292", width=1, dash="dot"),
            ),
            row=4,
            col=1,
        )
        if "stoch_d" in df.columns:
            fig.add_trace(
                go.Scatter(
                    x=df["time"],
                    y=df["stoch_d"],
                    name="%D Stoch",
                    line=dict(color="#ff8a65", width=1, dash="dot"),
                ),
                row=4,
                col=1,
            )

    # ── Layout ─────────────────────────────────────────────────────────────
    fig.update_layout(
        title=dict(text=title, font=dict(size=18)),
        height=900,
        template="plotly_dark",
        xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", y=1.02, x=0),
        margin=dict(l=50, r=50, t=80, b=40),
        font=dict(family="Arial, sans-serif"),
    )
    fig.update_yaxes(title_text="Giá (VNĐ x1000)", row=1, col=1)
    fig.update_yaxes(title_text="KL", row=2, col=1)
    fig.update_yaxes(title_text="MACD", row=3, col=1)
    fig.update_yaxes(title_text="RSI / %K", row=4, col=1, range=[0, 100])

    html = fig.to_html(include_plotlyjs="cdn", full_html=True)

    if output_dir:
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        out_path = Path(output_dir) / f"{symbol}_analysis.html"
        out_path.write_text(html, encoding="utf-8")

    return html


def build_comparison_chart(
    data: dict[str, pd.DataFrame],
    output_dir: Optional[str] = None,
) -> str:
    """Normalised price comparison for multiple tickers."""
    fig = go.Figure()
    for symbol, df in data.items():
        base = df["close"].iloc[0]
        norm = (df["close"] / base - 1) * 100
        fig.add_trace(
            go.Scatter(x=df["time"], y=norm, name=symbol, mode="lines")
        )

    fig.update_layout(
        title="So Sánh Hiệu Suất Cổ Phiếu (%)",
        xaxis_title="Ngày",
        yaxis_title="Lợi nhuận (%)",
        template="plotly_dark",
        height=500,
        legend=dict(orientation="h"),
    )
    html = fig.to_html(include_plotlyjs="cdn", full_html=True)

    if output_dir:
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        out_path = Path(output_dir) / "comparison.html"
        out_path.write_text(html, encoding="utf-8")

    return html
