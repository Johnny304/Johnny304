# Phân Tích Cổ Phiếu Chứng Khoán Việt Nam

Công cụ phân tích kỹ thuật cổ phiếu niêm yết trên **HOSE (HSX)**, **HNX**, và **UPCOM** — dữ liệu thực từ thị trường, chỉ báo kỹ thuật toàn diện, biểu đồ tương tác.

---

## Tính năng

| Tính năng | Chi tiết |
|---|---|
| Dữ liệu thực | Giá lịch sử OHLCV từ thư viện `vnstock` (nguồn VCI / TCBS) |
| Chỉ báo kỹ thuật | SMA (20/50/200), EMA (12/26), RSI, MACD, Bollinger Bands, Stochastic, ATR, OBV, Volume MA |
| Tín hiệu giao dịch | MUA MẠNH / MUA / TRUNG TÍNH / BÁN / BÁN MẠNH |
| Biểu đồ tương tác | Candlestick + tất cả chỉ báo, xuất file HTML (Plotly) |
| So sánh nhiều mã | Biểu đồ hiệu suất chuẩn hóa |
| Báo cáo terminal | Bảng màu rich text với thống kê giá, tín hiệu, khuyến nghị |
| Tìm kiếm & liệt kê | Tìm mã theo từ khóa, lọc theo sàn |

---

## Cài đặt

```bash
pip install -r requirements.txt
```

---

## Cách dùng

### Phân tích một mã

```bash
python3 analyze.py VNM
```

### Phân tích nhiều mã

```bash
python3 analyze.py VNM ACB HPG VHM
```

### Tuỳ chỉnh khoảng thời gian và xuất chart

```bash
python3 analyze.py VNM ACB --start 2023-01-01 --end 2024-12-31 --output ./charts
```

### Phân tích theo tuần (khung 1W)

```bash
python3 analyze.py HPG --interval 1W --start 2022-01-01 --output ./charts
```

### Liệt kê mã theo sàn

```bash
python3 analyze.py --list-exchange HSX      # HOSE
python3 analyze.py --list-exchange HNX
python3 analyze.py --list-exchange UPCOM
```

### Tìm kiếm mã cổ phiếu

```bash
python3 analyze.py --search "ngan hang"
python3 analyze.py --search vingroup
```

---

## Tham số

| Tham số | Mặc định | Mô tả |
|---|---|---|
| `symbols` | – | Một hoặc nhiều mã cổ phiếu (VD: `VNM ACB HPG`) |
| `--start` | 1 năm trước | Ngày bắt đầu `YYYY-MM-DD` |
| `--end` | Hôm nay | Ngày kết thúc `YYYY-MM-DD` |
| `--interval` | `1D` | Khung TG: `1`, `5`, `15`, `1H`, `1D`, `1W`, `1M` |
| `--source` | `VCI` | Nguồn dữ liệu: `VCI` hoặc `TCBS` |
| `--output DIR` | – | Thư mục lưu chart HTML |
| `--no-chart` | – | Chỉ in báo cáo text, không tạo chart |
| `--list-exchange` | – | Liệt kê mã theo sàn |
| `--search KEYWORD` | – | Tìm kiếm mã theo từ khoá |

---

## Cấu trúc dự án

```
vn_stock_analysis/
├── __init__.py          # Public API
├── data_fetcher.py      # Lấy dữ liệu từ vnstock (OHLCV, listing, company info)
├── technical_analysis.py# Tính toán chỉ báo kỹ thuật và tín hiệu
├── visualizer.py        # Tạo biểu đồ Plotly HTML
└── reporter.py          # Báo cáo rich text trên terminal

analyze.py               # CLI chính
requirements.txt         # Các thư viện cần thiết
reports/                 # Chart HTML được xuất ra đây (nếu dùng --output)
```

---

## Chỉ báo kỹ thuật

| Chỉ báo | Tham số | Tín hiệu |
|---|---|---|
| RSI | 14 kỳ | < 30: Quá bán (MUA) / > 70: Quá mua (BÁN) |
| MACD | 12/26/9 | Cắt lên Signal: MUA / Cắt xuống: BÁN |
| SMA Trend | 20/50 | Giá > SMA20 > SMA50: TĂNG |
| Bollinger Bands | 20 kỳ, 2σ | Chạm dải dưới: MUA / Chạm dải trên: BÁN |
| Stochastic | 14/3 | %K < 20: MUA / %K > 80: BÁN |
| Volume | MA 20 | Khối lượng > 2x MA20: CHÚ Ý |

---

## Dùng như thư viện Python

```python
from vn_stock_analysis import (
    get_price_history,
    add_all_indicators,
    generate_signals,
    overall_signal,
    build_full_chart,
)

# Lấy dữ liệu
df = get_price_history("VNM", start="2024-01-01")

# Tính chỉ báo
df = add_all_indicators(df)

# Sinh tín hiệu
signals = generate_signals(df)
recommendation = overall_signal(signals)
print(recommendation)  # ví dụ: "TRUNG TINH / GIU"

# Tạo biểu đồ
html = build_full_chart(df, symbol="VNM", output_dir="./reports")
```

---

## Lưu ý

- Dữ liệu được cung cấp bởi thư viện [`vnstock`](https://github.com/vnstock-hq/vnstock) và có thể bị giới hạn tốc độ khi gọi nhiều mã.
- Công cụ này chỉ mang tính tham khảo, **không phải lời khuyên đầu tư**.
- Khung thời gian intraday (`1`, `5`, `15`, `1H`) chỉ có dữ liệu trong vài tuần gần nhất.
