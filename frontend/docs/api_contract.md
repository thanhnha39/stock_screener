# Hợp đồng API dùng trong tab Xếp hạng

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
