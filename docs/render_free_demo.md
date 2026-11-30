# Render Free — bản demo học thuật

Giữ dịch vụ `stock-screener-api` riêng với các dự án cũ. Dùng dữ liệu demo cố định, không chạy bộ thu và không cần SSI/NEO key trên Render.

1. Tạo gói bằng `python scripts/build_demo_bundle.py`. Script dùng SQLite backup chỉ đọc nguồn, loại raw payload và ẩn chi tiết transport trên bản sao; không đổi DB sống hoặc kết quả khóa. Gói nằm dưới `data/render-demo/`, đã được Git bỏ qua.
2. Đăng gói lên Release của repo riêng tư sau khi chủ dữ liệu xác nhận việc truyền gói. Không thay đổi tag khóa. Ghi asset API URL và SHA-256 vào `config/render_demo.json`.
3. Tạo fine-grained GitHub token giới hạn duy nhất repo `stock_screener`, quyền **Contents: Read-only**, thời hạn ngắn phù hợp buổi demo. Người dùng nhập trực tiếp vào Render Environment dưới tên `DEMO_GITHUB_TOKEN`; không gửi qua chat, không commit token. Thu hồi sau buổi demo.
4. Render Build Command: `pip install -r requirements.txt && pip install -e .`.
5. Render Start Command: `python scripts/render_demo_start.py`.
6. Giữ `PYTHON_VERSION=3.12.10`, `SCREENER_CONFIG=config/settings.yaml`. Script tự đặt SCREENER_DB/SCREENER_AUDIT_DB vào `/tmp/stock-screener-demo`, thay các giá trị `/var/data` trước đây. Không cần disk trả phí.
7. Sau khi download/kiểm tra hash thành công, xem `/health`, `/rank`, `/stock/FPT`, `/market-summary`, `/validation`, `/data-sources`, `/methodology` và `/audit/failover-tests`. Chuyển Health Check Path sang `/health` khi dữ liệu đã phục vụ được.
8. Cấu hình ALLOWED_ORIGINS bằng URL frontend chính xác khi deploy frontend. Dữ liệu thị trường được API đọc công khai trong buổi demo; file DB và token không được phục vụ qua API.

Render Free có thể ngủ. Mỗi lần khởi động, script tải lại gói đã ghim và kiểm tra SHA-256 của ZIP, hai SQLite, cấu trúc archive và tính toàn vẹn SQLite. Token chỉ dùng cho request GitHub và bị bỏ khỏi môi trường tiến trình API sau khi tải xong. Không đặt token trong URL. Free cold start/download có thể khiến frontend timeout ở lần đầu; mở `/health` trước buổi trình diễn.

Gói là dữ liệu demo đến ngày ghi trong manifest, không tự cập nhật khi bộ thu Windows ghi dữ liệu mới. Các thống kê kiểm toán trong reports/ là bằng chứng lịch sử, không được tính lại khi deploy.
