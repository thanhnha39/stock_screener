# Kiểm kê phần kiểm chứng bổ sung

Kiểm tra trực tiếp SQLite: `validation_summary` có 0 dòng, `ic_daily` có 0 dòng. `reports/spec_v11_evaluation.json` là kết quả khóa duy nhất, gồm primary và daily. `runs` hiện chỉ có các lần DQ/features/score, không có lần đánh giá kèm bốn dấu cổng.

| Khối | Đã tính và lưu? | Vị trí/định nghĩa | Công sức mở API khi có kết quả |
|---|---|---|---|
| Phân vị lợi suất | Chưa có kết quả | Hàm legacy `quantile_returns` tồn tại nhưng dùng quy ước khác; khóa có quantile_rules | 1–2 giờ ánh xạ/test; tính bổ sung khoảng 0,5 ngày khi có snapshot đúng |
| Đóng góp nhóm | Chưa có kết quả | Không có ablation trong JSON; chưa tìm thấy SPEC_FOR_AGENT §7.2–7.3 trong repo | 1–2 giờ ánh xạ; tính cần đặc tả gốc và snapshot, khoảng 0,5–1 ngày |
| Ổn định hạng | Chưa có kết quả | Khóa có stability_lags [1,5]; hàm legacy không phải đầu ra khóa | 1–2 giờ ánh xạ; tính khoảng 0,5 ngày khi snapshot hợp lệ |
| Độ nhạy | Chưa có kết quả | `weight_sensitivity` legacy chưa chạy; không đủ danh sách biến thể khóa | 2–3 giờ ánh xạ; tính khoảng 1–2 ngày khi có đặc tả và snapshot |
| Phơi nhiễm mẫu khóa | Chưa có kết quả | Tab thị trường chỉ mô tả phiên hiện tại | Bỏ qua theo yêu cầu |
| Theo dõi sau khóa | Chưa có kết quả | Không có file/bảng riêng | Bỏ qua theo yêu cầu |

Ước lượng là thời gian triển khai và kiểm tra, không phải kết quả đo thực tế.

Không tính lại kết quả chính. Dữ liệu khóa hiện có 62.800 dòng so với 62.799 dòng trong khóa, SHA-256 không khớp. Không có snapshot DB cũ trong data/. Phạm vi mã khóa cũng không hoàn toàn khớp tag (`hist_days` được thêm vào đầu ra scoring sau khóa). Không tự bỏ dòng hoặc điều chỉnh mã để làm cổng đạt.

Các khối có sẵn được giữ trên UI. Khối bổ sung chưa đủ provenance được ẩn. Hash trước/sau của báo cáo chính và hai bảng kết quả nằm trong `reports/validation_extension_audit.json`.
