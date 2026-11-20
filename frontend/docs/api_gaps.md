# Phần API còn thiếu cho tab Xếp hạng

## Tab Chi tiết mã

- GET `/stock/{symbol}` bổ sung OHLC và ref_price từ daily_stock, chọn một nguồn cho mỗi ngày theo ưu tiên SSI; không đổi yếu tố.
- Hạng, điểm nhóm và z-score đọc từ `/rank` mặc định. Không sử dụng hạng fallback 1 trong `/stock`.
- Chưa có chuỗi hạng lịch sử tương thích hoặc phân vị từng yếu tố: hiển thị trạng thái thiếu rõ ràng.
- CLV/BP từng phiên chưa được công khai; bảng OHLC chỉ hiển thị dữ liệu có sẵn, chỉ số tổng hợp 5 phiên ở bảng yếu tố.
- Các phiên ngoại thiếu được giữ null; ghi chú sọc xám theo ngày.

- Bộ lọc xu hướng chưa được `/rank` công khai: điều khiển được vô hiệu hóa, không tự đổi luật.
- Chưa có lịch sử hạng tương thích: Δ hạng hiển thị dấu gạch; không dùng fallback rank=1 từ `/stock`.
- Chưa có KPI chênh số mã so với phiên trước: không dựng số giả.
- Ngày điểm và ngày dữ liệu có thể lệch; UI hiển thị ngày điểm và cảnh báo riêng.
- Giá thiếu tại ngày chấm điểm giữ null, không lấy giá phiên khác thay thế.
- Năm tab còn lại chưa triển khai; các khoảng trống API đã phát hiện ở bước khám phá còn cần xử lý riêng.
