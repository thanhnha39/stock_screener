# Data audit M0 — SPEC v1

## Database

- File: `C:\Users\THANH NHA\Documents\stock-screener\stock-screener\data\screener.db`
- Tables: collection_log, daily_stock, factor_values, ic_daily, index_daily, quality_log, raw_responses, scores, sqlite_sequence, symbols, universe, validation_summary

## Universe

- Số mã: **1429**

```
exchange
HNX      269
HOSE     397
UPCOM    763
```
- Có ngành: 1429/1429
- Mã active: 1429/1429

## Daily stock / calendar

- Số dòng cổ phiếu: **41,059**
- Số mã có dòng: **1281**
- Ngày: **2026-09-08 → 2026-11-16** (50 phiên)
- Dòng index_daily: **275**
- Chỉ số:
  - `HNXINDEX`: 75 phiên (2026-07-30 → 2026-11-16)
  - `UPCOMINDEX`: 75 phiên (2026-07-30 → 2026-11-16)
  - `VN30`: 50 phiên (2026-09-08 → 2026-11-16)
  - `VNINDEX`: 75 phiên (2026-07-30 → 2026-11-16)

## Field compatibility

- `close_adj` có dữ liệu: 0/41059
- `ref_price` có dữ liệu: 0/41059
- `close` hợp lệ: 41059/41059
- `value` min/median/max: 1,700 / 157,560,000 / 3,197,678,850,000 VND
- Order-book fields `totalBidQtty`/`totalOfferQtty`: không có trong raw SSI v3 probe; dùng proxy OHLC.

## History coverage

```
bucket  symbols
 20-24       69
 25-29       67
 30-59      735
   <20      410
```

## Four-symbol foreign check

```
symbol  f_missing  days
   FPT          0    50
   HPG          0    50
   MWG          0    50
   VCB          0    50
```

## Decisions required before lock

1. Dùng `close` thay `close_adj` và ghi cờ `price_is_unadjusted=true`.
2. Dùng `ref_price` nếu có; nếu thiếu, CLV/BP fallback `close[t-1]`.
3. Dùng proxy `clv_5`/`bp_5`; không tính `order_imb_5` vì SSI v3 không có order book.
4. `mom_20` chạy ngay; `mom_60` chỉ có dữ liệu khi đủ lịch sử.