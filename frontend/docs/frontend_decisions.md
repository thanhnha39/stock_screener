# Quyết định frontend

## Phương pháp & hạn chế

GET /methodology/details công khai cấu hình và danh sách yếu tố từ backend; không chứa khóa dịch vụ. Nội dung theo thuật toán đang chạy: nhóm là trung bình z-score, rel_mom_20 vẫn hoạt động, khoảng nhãn theo pd.cut là ≤70, (70,90], >90. Không sao chép số tương quan 0,97 hoặc kết luận đã loại yếu tố từ ảnh.

Quy tắc incident được cấu hình/ghi kết quả riêng nhưng operational compute_spec_factors chưa áp dụng mask incident. Giao diện ghi rõ khác biệt này; không tự sửa công thức. Mục lục chín liên kết có scroll spy; không dùng thanh sub-tab hoặc khoảng trống đầu trang.

- Dùng ảnh và HTML người dùng cung cấp làm bố cục, không lấy dữ liệu mẫu hoặc ảnh nền bên ngoài.
- Giữ màu nhóm theo đặc tả: xanh dương, xanh ngọc, xanh lá, cam. Màu tăng/giảm chỉ ở cột thay đổi giá.
- Thêm GET `/quotes` đọc giá SSI ở ngày chấm điểm và close phiên trước. Không sửa yếu tố, trọng số mặc định, file khóa hoặc tag.
- Chuẩn hóa trường `c_*` tại lớp API theo tổng trọng số các nhóm thực sự có dữ liệu, khớp công thức composite hiện hữu. Biểu đồ dùng đóng góp có dấu, không biến z-score âm thành tỷ lệ dương.
- KPI tổng hợp trực tiếp tập dữ liệu `/rank`, Top 20% là pct >= 80. Thống kê phụ thuộc cấu hình đang áp dụng.
- Giữ nguyên Streamlit cũ. Frontend React thay thế từng tab; việc gỡ Streamlit để người dùng quyết định.
- Không trình bày số liệu kiểm chứng hoặc luật chưa có trong API. Tab khác hiển thị đang xây dựng.
