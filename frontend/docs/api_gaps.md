# Phần API còn thiếu cho tab Xếp hạng

- Bộ lọc xu hướng chưa được `/rank` công khai: điều khiển được vô hiệu hóa, không tự đổi luật.
- Chưa có lịch sử hạng tương thích: Δ hạng hiển thị dấu gạch; không dùng fallback rank=1 từ `/stock`.
- Chưa có KPI chênh số mã so với phiên trước: không dựng số giả.
- Ngày điểm và ngày dữ liệu có thể lệch; UI hiển thị ngày điểm và cảnh báo riêng.
- Giá thiếu tại ngày chấm điểm giữ null, không lấy giá phiên khác thay thế.
- Năm tab còn lại chưa triển khai; các khoảng trống API đã phát hiện ở bước khám phá còn cần xử lý riêng.
