"""Render the short deliverable strictly from canonical generated evidence."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 n=json.loads((ROOT/'reports/numbers.json').read_text(encoding='utf-8'));t=n['tests'];e=n['technical_evidence'];d=n['data'];ev=n['eval'];c=e['consistency']
 text=f'''# Kết quả kiểm toán kỹ thuật

- Nhánh: feat/audit-evidence; HEAD mã khi sinh số liệu: `{n['git_head']}`.
- Python: {t['passed']}/{t['total']} đạt. Frontend: {e['frontend']['passed']}/{e['frontend']['total']} đạt.
- Độ phủ tổng: {t['coverage_pct']:.2f}%; nhóm lõi: {t['core_coverage_pct']:.2f}%; ngưỡng: {t['coverage_threshold']}%.
- Giả lập lỗi: {e['fault_passed']}/{e['fault_scenarios']} kịch bản đạt, tách khỏi sự kiện thực.
- Nội bộ SSI: {e['crosscheck_samples']} mẫu thật; lệch lớn nhất {e['crosscheck_max_bps']} bps.
- NEO: {e['neo_status']}.
- Nhất quán: {c['PASS']} PASS, {c['FAIL']} FAIL, {c['WARN']} WARN có giải trình.
- Snapshot khóa: {d['locked_fingerprint']['rows']} dòng, khớp SHA-256. Bốn dấu kiểm gốc chưa được lưu thì giữ null, không tạo PASS.
- Hash kết quả chính không đổi: `{ev['primary_report_sha256']}`.

## Chạy lại

```powershell
.\\.venv\\Scripts\\python.exe scripts/run_quality_suite.py
```

Hoặc `make audit`. Suite chạy trên data/audit/market_audit_copy.db; khi kiểm toán dữ liệu mới, tạo lại bản sao bằng SQLite backup chế độ chỉ đọc. Đối chiếu mạng thật chạy riêng scripts/crosscheck_prices.py. Không tự chạy NEO thật.

## Bằng chứng

- reports/numbers.json và reports/consistency_report.json.
- reports/test_results.json, reports/frontend_test_results.json, reports/coverage.json.
- docs/test_plan.md và docs/coverage_exceptions.md.
- reports/audit/invariance.json và frontend/docs/screenshots/audit_*.png.

## Phạm vi chưa thể chứng minh

Không khôi phục được dấu kiểm chưa từng lưu trong báo cáo gốc. Không suy diễn lợi suất so với phần còn lại khi thiếu trọng số/thành viên theo ngày. Không coi giả lập là bằng chứng NEO thật hoạt động. Bảng cổ phiếu snapshot khớp hash; provenance của universe/index và metadata không được giả định là bản gốc vật lý. Chi tiết snapshot và các ngoại lệ được ghi riêng trong manifest/decision_log.
'''
 (ROOT/'reports/audit/completion_summary.md').write_text(text,encoding='utf-8');print('Rendered audit summary from numbers.json')
if __name__=='__main__':main()
