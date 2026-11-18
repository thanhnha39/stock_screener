# Nhật ký quyết định SPEC v1

- 2026-11-18, giờ Việt Nam: Bổ sung 25 phiên cổ phiếu SSI từ 30/07 đến 07/09; trước đó 225 dòng tháng 8 trong `daily_stock` chỉ là bản sao của chỉ số (`ssi_index`). Chưa chạy đánh giá lợi suất trong quá trình điều chỉnh dữ liệu.
- `close_adj` không có dữ liệu; dùng `close` chưa điều chỉnh. Soát 08/09 theo biên độ sàn thấy PWA UPCOM tăng 20% so với 07/09. PWA khớp 200 cổ phiếu, giá trị 1,19 triệu đồng ngày 08/09, dưới ngưỡng thanh khoản 5 tỷ. Đã tải lại toàn bộ cửa sổ của mã PWA trong một lần gọi.
- `abs(fnet_10) >= 5` là ngưỡng của **tỷ lệ giá trị mua ròng trên giá trị giao dịch**, không phải số ngày dữ liệu ngoại hợp lệ. Điều kiện `foreign.v10_min: 5` trong SPEC là số quan sát hợp lệ; cần đếm riêng từ `f_missing`.
- Khóa dữ liệu được tạo lại sau khi chạy bù EOD 17/11, trước lần đánh giá lợi suất đầu tiên. Việc cập nhật khóa dựa trên chất lượng và độ phủ dữ liệu, không dựa trên lợi suất tương lai.
- HNX và UPCOM chỉ có khoảng 17 và 14 mã đủ điều kiện mỗi ngày. Xếp hạng riêng từng sàn hoặc phân tích phơi nhiễm theo sàn sẽ nhiễu do ô mẫu nhỏ. Q5 có khoảng 33 mã/ngày; kết quả danh mục nhạy với một số mã biến động mạnh.
