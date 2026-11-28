# Kết quả kiểm toán kỹ thuật

- Nhánh: feat/audit-evidence; HEAD mã khi sinh số liệu: `f08a8d03da1786d668f939347edf0748007c8889`.
- Python: 99/99 đạt. Frontend: 23/23 đạt.
- Độ phủ tổng: 90.58%; nhóm lõi: 91.24%; ngưỡng: 80%.
- Giả lập lỗi: 12/12 kịch bản đạt, tách khỏi sự kiện thực.
- Nội bộ SSI: 30 mẫu thật; lệch lớn nhất 0.0 bps.
- NEO: NEO chưa khả dụng / chưa cấu hình.
- Nhất quán: 5 PASS, 0 FAIL, 7 WARN có giải trình.
- Snapshot khóa: 62799 dòng, khớp SHA-256. Bốn dấu kiểm gốc chưa được lưu thì giữ null, không tạo PASS.
- Hash kết quả chính không đổi: `60df1ad9af0b61e8bc8a2338ea0bfa199f309c38d136fc0f528625bb3eb756ce`.

## Chạy lại

```powershell
.\.venv\Scripts\python.exe scripts/run_quality_suite.py
```

Hoặc `make audit`. Suite chạy trên data/audit/market_audit_copy.db; khi kiểm toán dữ liệu mới, tạo lại bản sao bằng SQLite backup chế độ chỉ đọc. Đối chiếu mạng thật chạy riêng scripts/crosscheck_prices.py. Không tự chạy NEO thật.

## Bằng chứng

- reports/numbers.json và reports/consistency_report.json.
- reports/test_results.json, reports/frontend_test_results.json, reports/coverage.json.
- docs/test_plan.md và docs/coverage_exceptions.md.
- reports/audit/invariance.json và frontend/docs/screenshots/audit_*.png.

## Phạm vi chưa thể chứng minh

Không khôi phục được dấu kiểm chưa từng lưu trong báo cáo gốc. Không suy diễn lợi suất so với phần còn lại khi thiếu trọng số/thành viên theo ngày. Không coi giả lập là bằng chứng NEO thật hoạt động. Bảng cổ phiếu snapshot khớp hash; provenance của universe/index và metadata không được giả định là bản gốc vật lý. Chi tiết snapshot và các ngoại lệ được ghi riêng trong manifest/decision_log.
