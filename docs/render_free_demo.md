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

Gói phục vụ dữ liệu EOD đến ngày ghi trong manifest. Các thống kê kiểm toán trong reports/ là bằng chứng lịch sử, không được tính lại khi deploy.

## Tự đồng bộ sau bộ thu EOD

`ingest_eod_market.py` và `retry_eod_missing.py` gọi `publish_demo_update.after_eod` sau khi đã ghi dữ liệu và tính điểm thành công. Tác vụ Windows hiện có tiếp tục chạy các script này; máy thu phải bật, có mạng và chạy dưới tài khoản đã đăng nhập GitHub trong Git Credential Manager.

Luồng công bố: sao chép SQLite chỉ đọc → loại raw payload/chi tiết transport và quét bí mật → kiểm tra ZIP/SHA-256/SQLite → upload Release riêng tư mới → xác nhận digest GitHub → commit riêng `config/render_demo.json` trên remote `main`. Commit này kích hoạt Render Auto-Deploy (On Commit). Render tải gói mới khi khởi động; frontend kiểm tra `/health` mỗi 60 giây khi trang đang hiển thị, xóa cache và tải lại dữ liệu nếu phiên bản thay đổi. Đây là cập nhật cuối phiên, không phải dữ liệu realtime. Những ngày lịch sử người dùng đã chọn vẫn được giữ.

Cổng công bố yêu cầu đúng ngày dữ liệu và ngày điểm số, có mã đủ điều kiện, SQLite hợp lệ; phiên mới có ít nhất 500 dòng, ít nhất 50% danh mục active và ít nhất 90% trung vị số dòng của 5 phiên trước có từ 500 dòng. Đây là ngưỡng vận hành đồng bộ, **không phải** tham số chấm điểm hoặc bằng chứng đã đủ toàn thị trường. `/health` và giao diện hiển thị số mã/tổng danh mục và tỷ lệ phủ thực tế; vẫn phải theo dõi các mã thiếu. Dấu vân tay nội dung bỏ qua timestamp/log giúp tránh upload lặp khi dữ liệu tài chính không đổi.

Kiểm tra và công bố thủ công từ thư mục dự án:

```powershell
.\.venv\Scripts\python.exe scripts/publish_demo_update.py --dry-run
.\.venv\Scripts\python.exe scripts/publish_demo_update.py --expected-date 2026-11-30
```

Mặc định script sử dụng tài khoản GitHub trong Git Credential Manager, không mở hộp thoại đăng nhập trong tác vụ. Nếu không có credential phù hợp, có thể đặt `DEMO_PUBLISH_TOKEN` trong `.env` cục bộ, chỉ quyền Contents đọc/ghi cho repo riêng tư này. Không đưa token công bố lên Render/frontend. Render vẫn chỉ cần token đọc gói. Đặt `SCREENER_AUTO_PUBLISH_DEMO=0` để tắt tự công bố mà vẫn thu thập cục bộ.

Lỗi upload hoặc kiểm tra digest không cập nhật con trỏ đang phục vụ; lỗi công bố không làm mất dữ liệu đã thu cục bộ. Khi Render deploy lỗi, kiểm tra log dịch vụ trước khi thử lại. Không có cam kết cập nhật tức thì: cần thời gian upload/build/deploy và Render Free có cold start. Gói đã ghim được tải lại sau mỗi lần Render khởi động. Giữ token đọc còn hạn.

Script chỉ cập nhật một tệp cấu hình qua GitHub API, không stage/commit các thay đổi cục bộ. Sau một lần công bố thành công, chạy `git pull --ff-only` trước khi tiếp tục push mã từ máy thu. Không thay đổi các tag, công thức, cấu hình hay báo cáo kiểm chứng đã khóa.
