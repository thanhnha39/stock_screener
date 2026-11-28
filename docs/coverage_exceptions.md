# Phạm vi và giới hạn độ phủ

Nguồn: reports/coverage_summary.json và reports/coverage.json (sinh tự động).

Ngưỡng 80% không được hạ. Áp dụng riêng cho các nhóm ingest, providers, quality, factors, scoring, validation, api và gate (scripts/lock_spec.py). Mô-đun phụ chỉ báo cáo; pytest cũng chạy --cov-fail-under=80 cho tổng được đo.

Kết nối NEO dùng transport/WebSocket giả, không có bằng chứng NEO thật hoạt động. Kịch bản giả lập tách biệt mode=fault_injection; diễn tập thật mang trạng thái bỏ qua khi chưa cấu hình.

Báo cáo đánh giá gốc không chứa đủ bốn dấu kiểm: giao diện hiển thị thiếu bằng chứng, không tạo dấu PASS. Không gây lỗi mạng trên tài khoản thật trong quality suite.

Ca FI/TC khai báo tường minh được phân biệt với ca cũ tự đăng ký ID theo nodeid; mục tiêu và assertion gốc vẫn được giữ nguyên. Chi tiết ca chưa phủ nằm trong báo cáo coverage, không âm thầm loại khỏi mẫu số.
