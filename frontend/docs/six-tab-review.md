# Rà soát sáu tab — 29/11/2026

Kiểm tra trên API local và frontend cổng 5173, viewport 1600×1000 và 390×844.

| Tab | Kết quả kiểm tra |
|---|---|
| Xếp hạng | Có dữ liệu, phân trang 10 mã; tìm mã không tồn tại hiển thị trạng thái rỗng. Sửa bộ lọc nhãn khớp backend: ≤70, (70,90], >90. |
| Chi tiết mã | Đủ 11 dòng yếu tố; không có nút mở công thức. Sửa liên kết từ Xếp hạng để giữ mã, phiên, thanh khoản tối thiểu và trọng số; sidebar giữa hai tab giữ cùng ngữ cảnh. |
| Thị trường & cơ cấu | Có thống kê, biểu đồ và danh sách từ API; không tràn ngang toàn trang trên mobile. |
| Kiểm chứng | Báo cáo khóa và phần bổ sung thăm dò hiển thị riêng; cột lợi suất âm tô đỏ. Bằng chứng thiếu bốn dấu kiểm lịch sử được nêu rõ. |
| Dữ liệu & nguồn | Có bảng độ phủ, nhật ký và kiểm toán. Chưa có bằng chứng đối chiếu SSI–NEO thật được ghi nhận, giao diện thông báo đúng tình trạng. |
| Phương pháp & hạn chế | Có mục lục và 11 nút công thức; mở công thức render KaTeX thành công. |

Sáu tab đều không phát sinh lỗi JavaScript, HTTP API lỗi hay tràn ngang toàn trang trong lượt chạy với dữ liệu thật. Giả lập HTTP 503 cho từng tab: đều xử lý lỗi, không crash. Không chứng minh dữ liệu mọi mã/ngày đã đầy đủ chỉ bằng các kiểm tra giao diện này.

Luồng lịch sử: VIC ngày 10/11/2026, min_value=2 tỷ, trọng số 40/20/20/20; đường dẫn chi tiết và request /rank giữ nguyên các tham số. Dữ liệu và điểm mới nhất từ /health: 27/11/2026.

Kiểm thử: 29/29 Vitest đạt; production build đạt. Còn cảnh báo bundle JavaScript lớn (>500 kB), là hạng mục tối ưu tải trang. Không chạy lại đánh giá tài chính, không sửa cấu hình khóa.

SHA-256 reports/spec_v11_evaluation.json trước/sau không đổi:
`60df1ad9af0b61e8bc8a2338ea0bfa199f309c38d136fc0f528625bb3eb756ce`.

Chi tiết tự động: six-tab-review-results.json; ảnh desktop/mobile trong screenshots/six-tab-review/. Script tái kiểm tra: scripts/check-six-tabs.mjs và scripts/check-six-tab-errors.mjs (chạy từ frontend/).
