# Workflow & cổng kiểm soát
```
SSI FastConnect API v3 → [1 Thăm dò] → [2 Toàn bộ HOSE/HNX/UPCOM] → [3 Thu: backfill + daily] → [4 Làm sạch] → [5 Yếu tố] → [6 Điểm+Xếp hạng+Giải thích]
        → [7 Kiểm chứng] → [8 API+UI] → [9 Báo cáo/Video/Nộp]        (NEO chỉ chen vào ở bước 3 khi SSI lỗi)
```
| Bước | Mã | Mục đích | Cổng (qua mới sang bước sau) |
|---|---|---|---|
| 0 | `.env`, hỏi thầy | có khóa; xác nhận SSI thay NEO + lịch sử có tính "tự thu" | lấy được token |
| 1 | `scripts/probe_api.py` | biết dữ liệu thật (lịch sử, trường NN, tốc độ, v2/v3) | `docs/api_probe_report.md` có số liệu |
| 2 | `ingest/collector.build_universe` | rổ cố định, tái lập | bảng `universe` đủ mã + ListedShare |
| 3 | `collector.backfill/daily_update` | kho dữ liệu + bằng chứng tự thu (`collection_mode`, `collected_at`) | số dòng ≈ mã × phiên; log không có `failed` bất thường |
| 4 | `quality/checks.py` (chạy khi thu) | yếu tố không bị méo | `quality_log` đọc được, mọi bản ghi loại có lý do |
| 5 | `factors/factors.py` | đặc trưng có ý nghĩa tài chính, **không nhìn trước** | test tính tay + `test_no_lookahead` đạt |
| 6 | `scoring/scoring.py` | gộp nhiều yếu tố thành điểm so sánh được + giải thích | đổi trọng số → hạng đổi hợp lý; thiếu nhóm vẫn xử lý |
| 7 | `validation/ic.py` | chứng minh điểm có thông tin | chạy lại tái lập bằng 1 lệnh; báo cáo cả IC ≈ 0 nếu có |
| 8 | `api/`, `app/` | sản phẩm dùng được | chạy từ máy sạch theo README |
| 9 | `report/` | tài liệu + video + quét bí mật | checklist nộp |

## Chuyển nguồn (ProviderChain)
SSI trước. Sang NEO khi: (a) SSI ném `ProviderError` sau hết số lần thử, (b) SSI trả **rỗng** trong khi kỳ vọng có dữ liệu (backfill), (c) cầu dao mở (≥3 lỗi liên tiếp → bỏ qua SSI 5 phút). Ngày nghỉ lễ: cả hai nguồn rỗng → coi là hợp lệ, không phải lỗi.
Mỗi dòng dữ liệu mang cột `source`; `load_panel` ưu tiên SSI, thiếu mới dùng NEO; sự kiện `fallback_used/error/failed` ghi ở `collection_log` và hiện trên tab "Dữ liệu & nguồn".

## Nhật ký quyết định
Ghi 1 dòng mỗi khi đổi phạm vi/tham số (ví dụ: "bỏ yếu tố NN vì trường toàn 0", "đổi min_value 5→2 tỷ"). Phần này gần như là mục Hạn chế của báo cáo.
