# Lịch 10 ngày (T2 16/11 → T4 25/11) — điều chỉnh theo hạn nộp thật
| Ngày | Việc | Kết quả |
|---|---|---|
| 1 T2 | khóa SSI; hỏi thầy 2 câu; `probe_api.py`; **sau 15:00 chạy `daily_update`** | api_probe_report |
| 2 T3 | `build_universe` + `backfill`; xem `quality_log`; viết NEO provider nếu có endpoint | DB có lịch sử |
| 3 T4 | `compute_scores`; kiểm tra yếu tố từng nhóm; xử lý trường thiếu | bảng điểm đầu tiên |
| 4 T5 | tinh chỉnh tham số trên **train**; test thêm ca biên | scoring ổn định |
| 5 T6 | `run_validation`; độ nhạy; đối chiếu SSI–NEO | kết quả kiểm chứng thật |
| 6 T7 | API + test | API chạy |
| 7 CN | giao diện, ảnh chụp | UI hoàn chỉnh |
| 8 T2 | README, quét bí mật, báo cáo 1–5 | mã đóng băng |
| 9 T3 | báo cáo 6–10 + phụ lục, video | bản đủ |
| 10 T4 | chạy lại từ môi trường sạch, đặt tên tệp, nộp | nộp |
Mỗi cuối phiên (T2–T6 + tiếp) luôn chạy `daily_update.py` để tích lũy bằng chứng tự thu.
Dự phòng: SSI không cho lịch sử dài → cửa sổ ngắn + nêu hạn chế; trường NN toàn 0 → bỏ nhóm NN/dùng NEO; chạm giới hạn tần suất → hạ rổ xuống VN30.
