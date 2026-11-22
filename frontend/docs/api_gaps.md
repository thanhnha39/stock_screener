# Phần API còn thiếu cho tab Xếp hạng

## Tab Kiểm chứng

- `/validation` bổ sung metadata đọc từ `config/spec_v1_1.lock.json`: ngày khóa, commit ghi trong khóa, dấu vân tay và phạm vi dữ liệu. Không xác nhận Git sạch hoặc thời điểm đánh giá khi không có bằng chứng lưu.
- Sử dụng báo cáo `spec_v11_evaluation.json` đã có, không chạy lại đánh giá.
- Chưa có: KTC, IC TB mẫu không chồng lấn, offset lấy mẫu, phân vị lợi suất, IC bỏ nhóm, ma trận trung bình mẫu khóa, ổn định hạng, độ nhạy và theo dõi sau khóa. UI giữ trạng thái thiếu.
- Tổng n/attrition/event_excluded là tổng các dòng báo cáo; chưa suy ra attrition_rate khi mẫu số trước lọc không được lưu.
- Chênh lệch Top 20% so benchmark là phép trừ hai chuỗi đã lưu; trung bình và tỷ lệ dương chỉ là mô tả, không có KTC tự dựng.

## Tab Thị trường & cơ cấu

- `/market` trả chuỗi chỉ số mới nhất, bổ sung ceilings/floors vốn có trong index_daily. Nguồn đang trả null độ rộng (tăng/giảm/đứng/trần/sàn): UI giữ dấu gạch.
- Chưa có lịch sử tập đủ điều kiện: thay biểu đồ đường bằng số mã từng sàn ở phiên điểm hiện tại; ghi rõ phạm vi.
- Histogram dùng phân vị, ghi đúng nhãn; không gán thang 0–100 cho composite z-score.
- Cơ cấu, Pearson nhóm và chẩn đoán là thống kê mô tả phía frontend từ `/rank` mặc định; không thay luật điểm hoặc đánh giá khóa.
- Không đưa số mẫu trong thiết kế vào sản phẩm. Cơ cấu so sánh tỷ trọng Top 20% và toàn tập bằng hai thanh riêng, mỗi tập có mẫu số riêng.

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
