"""Record an explicit unavailable NEO drill, never a fictitious real failover."""
import json
import _common
from screener.audit.evidence import write,now,ROOT
from screener.providers.neo_provider import ENDPOINTS

def main():
 s=_common.get_settings();configured=bool(s.secret('NEO_ACCESS_TOKEN') and (s.secret('NEO_REST_URL') or s.get('sources.neo.base_url')) and ENDPOINTS.get('daily_prices'))
 # Current user instruction skips real NEO, regardless of credentials being present.
 reason='NEO chưa khả dụng / chưa cấu hình' if not configured else 'Real NEO drill skipped by current user instruction'
 row=dict(run_id='drill-'+now().replace(':',''),scenario_id='NEO-DRILL',description='Controlled read-only failover drill',injected_fault=None,expected='Use real NEO only when configured and authorized',observed=reason,status='SKIP',source_used=None,switched=0,rows_written=0,duration_ms=0.,mode='drill',created_at=now())
 write('fault_test_runs',row);(ROOT/'reports/failover_drill.json').write_text(json.dumps(row,indent=2,ensure_ascii=False),encoding='utf-8');print(reason.encode("ascii",errors="backslashreplace").decode())
if __name__=='__main__':main()
