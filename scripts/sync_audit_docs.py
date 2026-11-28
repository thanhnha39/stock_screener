"""Render current evidence citations from numbers.json without rewriting history."""
import json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 n=json.loads((ROOT/'reports/numbers.json').read_text(encoding='utf-8'));s=n['spec'];e=n['eval'];data=n['data'];p=s['parameters']
 text=f'''<!-- GENERATED FROM reports/numbers.json; do not edit numeric evidence here. -->
## Số liệu kiểm toán hiện hành

- SPEC: {s['spec_version']}; Winsorize: {p['winsor']} (tỷ lệ, tương ứng {p['winsor'][0]*100:g}–{p['winsor'][1]*100:g}%).
- Ngưỡng GTGD: {p['min_avg_value']:,} VNĐ; lịch sử tối thiểu: {p['min_history']} phiên; trọng số: {json.dumps(p['weights'])}.
- Snapshot khóa: {data['locked_fingerprint']['rows']:,} dòng; {data['locked_fingerprint']['first_date']} → {data['locked_fingerprint']['last_date']}.
- Tag commit: `{s['tag_commit']}`; HEAD ghi lúc tạo khóa: `{s['lock_commit']}`. Hai trường có vai trò khác nhau.
- Kiểm chứng gốc: {e['usable_days']} ngày dùng được, kỳ hạn {p['horizon']} phiên, {e['non_overlapping_n']} quan sát không chồng lấn.
- p-value đã lưu là **hai phía**, {e['p']}; giữ nguyên sai khác với khai báo `mean_ic_gt_0` theo quyết định người dùng.
- SHA-256 kết quả chính: `{e['primary_report_sha256']}`.
- Tổng dòng SSI trong bản sao kiểm toán hiện tại: {data['rows']:,}; số dòng đến ngày chốt hiện tại: {data['rows_to_cutoff']:,}. Không đồng nhất hai số này với snapshot khóa.

Nguồn và lý do cho đại lượng chưa có nằm ở `reports/numbers.json`. Các ghi chép cũ trong nhật ký quyết định là lịch sử, không phải số liệu hiện hành.
'''
 (ROOT/'docs/audit_numbers.md').write_text(text,encoding='utf-8')
 readme=ROOT/'README.md';r=readme.read_text(encoding='utf-8-sig');start='<!-- AUDIT_NUMBERS_START -->';end='<!-- AUDIT_NUMBERS_END -->';block=start+'\n'+text+'\n'+end
 r=re.sub(re.escape(start)+r'.*?'+re.escape(end),lambda _:block,r,flags=re.S) if start in r else r+'\n\n'+block+'\n';readme.write_text(r,encoding='utf-8')
 inv=ROOT/'docs/validation_extension_inventory.md'
 if inv.exists():
  old=inv.read_text(encoding='utf-8');lines=old.splitlines();lines=[line if '62.800' not in line else 'Ghi nhận cũ đã được cập nhật bởi đợt kiểm toán: xem [số liệu hiện hành](audit_numbers.md) và reports/audit/data_lock_diagnostic.json. Snapshot bảng cổ phiếu đã khôi phục khớp hash; không dùng số đếm DB hiện tại thay cho bản khóa.' for line in lines];inv.write_text('\n'.join(lines)+'\n',encoding='utf-8')
 print('Synchronized generated numeric citations')
if __name__=='__main__':main()
