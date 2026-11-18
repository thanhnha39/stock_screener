# Nhật ký quyết định SPEC v1

## SPEC v1.1 — 2026-11-18 (Asia/Ho_Chi_Minh)

- Chưa chạy đánh giá lợi suất tương lai. Kiểm tra `raw_responses` SSI v3: có `close`, `totalMatchValue`, `totalDealValue`, nhưng không có `close_adj` hoặc `refPrice`. Trong SQLite, cả `close_adj` và `ref_price` đều rỗng ở 62.799 dòng SSI. Không thể dựng lợi suất điều chỉnh từ giá tham chiếu.
- Quét toàn bộ lịch sử theo biên độ sàn danh nghĩa +0,5 điểm phần trăm: 15 phiên HOSE, 3 HNX, 304 UPCOM vượt ngưỡng; 2 dòng thuộc tập đủ điều kiện. Đây là cờ nghi vấn, không khẳng định là sự kiện quyền. Đánh giá phải loại các cửa sổ tương lai có cờ, rồi trình bày độ nhạy với việc loại cửa sổ.
- `fnet_10` cũ nhân tử số với 10: p99 của trị tuyệt đối = 5,28; 96/8.516 dòng đủ điều kiện có trị tuyệt đối >=5. Sửa thành tỷ lệ **tổng** giá trị ròng / **tổng** giá trị giao dịch trong cùng cửa sổ, cộng giá trị thỏa thuận nếu SSI trả; kẹp [-1,1]. Không diễn giải 1,13% cũ là độ phủ dữ liệu ngoại.
- Bổ sung alias `totalDealValue`; phục hồi từ JSON gốc cho 4.593 dòng. Các dòng không có trường này vẫn dùng giá trị khớp lệnh làm mẫu số, được ghi rõ là giới hạn nguồn dữ liệu.
- Khóa v1.1 dùng dấu vân tay bảng SSI đến hết 17/11; các phiên sau ngày đó không đổi mẫu khóa. Tag v1 cũ được giữ nguyên. Mọi điều chỉnh này dựa trên kiểm tra chất lượng và ánh xạ dữ liệu, chưa xem lợi suất tương lai.

- 2026-11-18, giờ Việt Nam: Bổ sung 25 phiên cổ phiếu SSI từ 30/07 đến 07/09; trước đó 225 dòng tháng 8 trong `daily_stock` chỉ là bản sao của chỉ số (`ssi_index`). Chưa chạy đánh giá lợi suất trong quá trình điều chỉnh dữ liệu.
- `close_adj` không có dữ liệu; dùng `close` chưa điều chỉnh. Soát 08/09 theo biên độ sàn thấy PWA UPCOM tăng 20% so với 07/09. PWA khớp 200 cổ phiếu, giá trị 1,19 triệu đồng ngày 08/09, dưới ngưỡng thanh khoản 5 tỷ. Đã tải lại toàn bộ cửa sổ của mã PWA trong một lần gọi.
- `abs(fnet_10) >= 5` là ngưỡng của **tỷ lệ giá trị mua ròng trên giá trị giao dịch**, không phải số ngày dữ liệu ngoại hợp lệ. Điều kiện `foreign.v10_min: 5` trong SPEC là số quan sát hợp lệ; cần đếm riêng từ `f_missing`.
- Khóa dữ liệu được tạo lại sau khi chạy bù EOD 17/11, trước lần đánh giá lợi suất đầu tiên. Việc cập nhật khóa dựa trên chất lượng và độ phủ dữ liệu, không dựa trên lợi suất tương lai.
- HNX và UPCOM chỉ có khoảng 17 và 14 mã đủ điều kiện mỗi ngày. Xếp hạng riêng từng sàn hoặc phân tích phơi nhiễm theo sàn sẽ nhiễu do ô mẫu nhỏ. Q5 có khoảng 33 mã/ngày; kết quả danh mục nhạy với một số mã biến động mạnh.
