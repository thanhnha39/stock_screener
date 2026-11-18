# Đối chiếu yêu cầu đề ↔ dự án   (✅ có & đã test · 🔧 cần dữ liệu/khóa thật · ✍ bạn viết/thu thập)
| Yêu cầu đề | Đáp ứng | TT |
|---|---|---|
| SSI FastConnect API v3 là nguồn cốt lõi | `providers/ssi_provider.py` là nguồn chính; NEO backup + đối chiếu | ✅ |
| ≥2 nhóm API liên quan | `securitiesByBoard`, `securitiesSummary`, `ohlc`, `indexSummary` | ✅ |
| ≥3 trường tài chính | giá, KL, GTGD, mua/bán NN, trần/sàn, KL mua/bán | ✅ |
| Dữ liệu tự thu ≥5 phiên (ưu tiên 10) | `daily_update.py` ghi `collection_mode='daily'` + `collected_at`; backfill ghi `'backfill'` | ✍ chạy mỗi cuối phiên; hỏi thầy về backfill |
| UTC+7 | `timeutil.py`, `collected_at` +07:00 | ✅ |
| Làm sạch: thiếu/lặp/sai kiểu/lỗi | `normalize.py`, `quality/checks.py`, `UNIQUE`+upsert idempotent, retry | ✅ |
| Giới hạn tần suất | `RateLimiter` (SSI 2 rps; NEO ≤4 rps < 5) | ✅ |
| Xác thực/bí mật | token Bearer; `.env`, `.gitignore`, `Settings.secret` | ✅ |
| Tái lập | `raw_responses` (JSON gốc) → `daily_stock` → `factor_values` → `scores`; scripts đánh số | ✅ |
| Dữ liệu ngoài ghi nguồn | không dùng nguồn ngoài; mô phỏng gắn `is_simulated` | ✅ |
| Kiến trúc 7 lớp + sơ đồ | docs/01_WORKFLOW.md (vẽ lại hình cho báo cáo) | ✍ |
| UI: tên/mục tiêu/người dùng; cập nhật+trạng thái; ≥3 chỉ số; ≥2 biểu đồ; bộ lọc; phân tích/giải thích; phương pháp+giới hạn; xử lý lỗi/không dữ liệu | `app/dashboard.py` | ✅ |
| Yếu tố có cơ sở; ngưỡng có cơ sở | docs/02 + tham số trong YAML + phân tích độ nhạy | ✅ / 🔧 chạy trên dữ liệu thật |
| Tách thời gian, không nhìn trước, ngoài mẫu | `test_no_lookahead`; IC dùng lợi suất tương lai chỉ để đánh giá | ✅ |
| Không lệnh thật; không khuyến nghị | không có code đặt lệnh (test khẳng định `NEOProvider` không có hàm lệnh); disclaimer | ✅ |
| Mã nguồn: cấu trúc, log, test, README, `.env.example` | có đủ; 36 test | ✅ |
| Báo cáo 8–12 trang; video; đặt tên tệp | `report/BAO_CAO_OUTLINE.md` | ✍ |
| `neo_provider.py` | khung, endpoint trống | 🔧 điền theo tài liệu NEO |
