# Quyết định frontend

- Dùng ảnh và HTML người dùng cung cấp làm bố cục, không lấy dữ liệu mẫu hoặc ảnh nền bên ngoài.
- Giữ màu nhóm theo đặc tả: xanh dương, xanh ngọc, xanh lá, cam. Màu tăng/giảm chỉ ở cột thay đổi giá.
- Thêm GET `/quotes` đọc giá SSI ở ngày chấm điểm và close phiên trước. Không sửa yếu tố, trọng số mặc định, file khóa hoặc tag.
- Chuẩn hóa trường `c_*` tại lớp API theo tổng trọng số các nhóm thực sự có dữ liệu, khớp công thức composite hiện hữu. Biểu đồ dùng đóng góp có dấu, không biến z-score âm thành tỷ lệ dương.
- KPI tổng hợp trực tiếp tập dữ liệu `/rank`, Top 20% là pct >= 80. Thống kê phụ thuộc cấu hình đang áp dụng.
- Giữ nguyên Streamlit cũ. Frontend React thay thế từng tab; việc gỡ Streamlit để người dùng quyết định.
- Không trình bày số liệu kiểm chứng hoặc luật chưa có trong API. Tab khác hiển thị đang xây dựng.
