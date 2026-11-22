# Hợp đồng API dùng trong tab Xếp hạng

## Dữ liệu & nguồn

GET `/data-sources` đọc SQLite, trả health/stats/universe/coverage/foreign_missing/collection/logs/issues/fallback/incidents/cross_source/primary/backup. Không gọi API nhà cung cấp khi mở trang. Một mã-ngày chọn nguồn SSI trước NEO. coverage.present chia cho universe_count của danh mục active hiện tại; không diễn giải là danh mục lịch sử.

collection tổng hợp ngày collected_at của bản ghi hiện tại; logs tổng hợp ngày/nguồn/job/status, không phải một phiên giao dịch. issues trả cả số sự kiện log và số mã-ngày phân biệt. incidents trả nguyên phạm vi đã đánh giá. Không công khai raw payload, endpoint hoặc detail lỗi có thể chứa thông tin nhạy cảm. cross_source hiện null vì chưa có kết quả đối chiếu lưu.

## Khảo sát tab Kiểm chứng theo tài liệu bổ sung

Đã gọi GET `/validation` trên backend local, HTTP 200.

- `ic_summary[0]`: horizon, n_days, mean_ic, std_ic, hit_rate, non_overlapping_n/t/p, non_overlapping_is_primary, t_naive, t_newey_west.
- `ic_daily`: 45 dòng gồm trade_date, horizon, ic, n, attrition_count, event_excluded, top20_return, equal_weight_return.
- `evidence`: locked_at, git_commit, data (rows, first_date, last_date, asof, sha256), evaluation (cấu hình kiểm định đã khóa).
- Metadata cấp đầu: spec_version, lock_tag, data_sha256.
- `quantiles`, `rank_stability`, `weight_sensitivity` là null. Không có run_id, created_at, lock.checks, groups, group_corr, sensitivity, post_lock.

Không coi commit lưu trong khóa là bằng chứng HEAD tại tag, không coi thời điểm khóa là thời điểm chạy đánh giá. Chưa có đủ trường xác nhận bốn cổng khóa theo hợp đồng mục tiêu.

Đã gọi HTTP thật trên backend local. Tất cả request là GET.

| Route | Tham số | Phản hồi | Mục đích |
|---|---|---|---|
| `/health` | không | state, latest_trade_date, latest_scored_date, last_collected_at, sources | Ngày và trạng thái dữ liệu |
| `/market` | days=1 | danh sách index_id, trade_date, index_value, ratio_change | Chip chỉ số |
| `/rank` | date, top=2000, include_excluded=true, min_value, w_momentum, w_liquidity, w_foreign, w_supply_demand | date, n, weights, data | Điểm, nhóm, phân vị, cờ và lý do loại |
| `/quotes` | date tùy chọn | dates, data gồm symbol, close, previous_close | Giá đúng ngày chấm điểm |
| `/stock/{symbol}` | days=100 | symbol, prices, scores, latest_factors | Chuỗi giá; frontend chỉ dùng prices, giới hạn tới ngày xem |

Ngày theo YYYY-MM-DD; giá lưu bằng VNĐ. Zod kiểm tra phản hồi. Null được hiển thị bằng dấu gạch, không chuyển thành 0.
Các route sẵn có khác: GET `/universe`, `/factors`, `/validation`, `/quality`, `/methodology`; chưa tích hợp vào năm tab còn lại.
