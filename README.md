# Bộ lọc cổ phiếu thông minh (Đề tài 2)
Xếp hạng cổ phiếu theo 4 nhóm yếu tố — **động lượng, thanh khoản, dòng tiền nước ngoài, cung–cầu** — dữ liệu cuối phiên.
Nguồn: **SSI FastConnect Data API v3 (chính)** · **NEO API (backup)**. Universe mặc định quét toàn bộ mã trên **HOSE, HNX và UPCOM**. Công cụ phân tích học thuật, **không phải khuyến nghị đầu tư**.
Dự án **chỉ đọc dữ liệu**; không có chức năng đặt/sửa/hủy lệnh.

## Dashboard
Dashboard có 5 tab: **Xếp hạng**, **Chi tiết các mã**, **Thị trường và cơ cấu**, **Dữ liệu và nguồn**, **Phương pháp và giới hạn**. Bộ lọc xếp hạng gồm sàn, ngành, GTGD trung bình 20 phiên, lịch sử tối thiểu, mã tìm kiếm và trọng số 4 nhóm yếu tố. Số liệu được lấy từ backend EOD; không dùng dữ liệu minh họa nếu backend đang chạy dữ liệu thật. Tab thị trường đọc chuỗi chỉ số từ API `/market`.

## Cài đặt
```bash
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt && pip install -e .
cp .env.example .env          # điền SSI_API_KEY/SSI_API_SECRET (+ NEO_*); KHÔNG commit .env
pytest -q                     # 36 test, ~1.5 phút
```

## Chạy thử không cần khóa API (dữ liệu MÔ PHỎNG)
```bash
python scripts/make_demo_db.py
SCREENER_DB=data/demo.db uvicorn screener.api.main:app --port 8000      # Windows PowerShell: $env:SCREENER_DB="data/demo.db"
streamlit run app/dashboard.py
```

## Chạy thật — thứ tự các bước (xem docs/01_WORKFLOW.md)
| # | Lệnh | Việc |
|---|---|---|
| 1 | `python scripts/probe_api.py` | thăm dò API: lịch sử xa bao nhiêu, trường nước ngoài có dữ liệu không, v2/v3 |
| 2 | `python scripts/build_universe.py` | lấy toàn bộ mã niêm yết HOSE/HNX/UPCOM + thông tin mã |
| 3 | `python scripts/backfill.py` | lấy lịch sử một lần |
| 3b | `python scripts/daily_update.py` | **mỗi cuối phiên sau 15:00** (Task Scheduler/cron) |
| 4 | `python scripts/compute_scores.py` | làm sạch đã chạy khi thu; tính yếu tố → điểm → xếp hạng |
| 5 | `python scripts/run_validation.py` | IC, nhóm phân vị, độ ổn định, độ nhạy |
| 6 | `uvicorn screener.api.main:app --port 8000` | backend |
| 7 | `streamlit run app/dashboard.py` | giao diện |

## Cấu trúc
```
config/settings.yaml      mọi tham số (rổ, ngưỡng, trọng số, nguồn)
src/screener/
  providers/   ssi_provider.py (chính) · neo_provider.py (backup, KHUNG cần điền) · chain.py (chuyển nguồn + cầu dao)
  ingest/      normalize.py (ánh xạ trường) · collector.py (backfill / daily)
  quality/     checks.py        store/  schema.sql, db.py, loaders.py
  factors/     factors.py (12 yếu tố)   scoring/  scoring.py (z cắt ngang, trọng số, giải thích)
  validation/  ic.py (IC, Newey–West, phân vị, độ nhạy)   pipeline.py   simdata.py
  api/main.py  FastAPI        app/dashboard.py  Streamlit
scripts/  tests/  docs/  report/
```
## Giới hạn đã biết
- `neo_provider.py` là khung: phải điền endpoint/trường theo tài liệu NEO và test trên mẫu phản hồi thật.
- `api_version` mặc định là `v3` trong `config/settings.yaml`; `probe_api.py` vẫn nên được chạy để ghi nhận trường dữ liệu thực tế của tài khoản.
- Nghĩa trường `TotalBuyTrade*/TotalSellTrade*` (lệnh đặt hay lệnh khớp) chưa xác minh → yếu tố `order_imb_5` cần kiểm tra.
- Rổ lấy tại một thời điểm → sai lệch người sống sót khi kiểm chứng trên quá khứ.
- Kết quả trên dữ liệu mô phỏng chỉ để kiểm tra pipeline, **không** đưa vào báo cáo.

## Chạy frontend

Frontend React trong `frontend/` gọi backend qua HTTP API. Xem [hướng dẫn chạy và build](frontend/README.md). Tab Xếp hạng được triển khai trước; Streamlit cũ vẫn được giữ nguyên.
