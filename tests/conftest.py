"""Case registry and evidence hooks; enabled only by SCREENER_AUDIT_RUN_ID."""
import json,os,hashlib
from pathlib import Path
import pytest

def pytest_configure(config):config.addinivalue_line('markers','tc(id, group, title, expected): auditable test case')

def pytest_collection_modifyitems(items):
 for item in items:
  if item.get_closest_marker('tc'):continue
  name=item.nodeid.lower()
  group=next((g for key,g in [('audit','Nhất quán'),('lock','Khóa'),('gate','Khóa'),('validation','Đánh giá'),('lookahead','Không nhìn trước'),('look_ahead','Không nhìn trước'),('factor','Yếu tố'),('scor','Chấm điểm'),('api','API'),('provider','Dữ liệu')] if key in name),'Dữ liệu')
  if 'test_audit_api.py' in item.nodeid or item.name.startswith('test_api_') or 'endpoint_' in item.name:group='API'
  elif any(key in item.name for key in ('no_lookahead','future_event_excluded')):group='Không nhìn trước'
  elif any(key in item.name for key in ('winsorize_zscore','ranking_weights','missing_groups_reweighted','excluded_names_do_not_distort','explanation_mentions_rank')):group='Chấm điểm'
  item.add_marker(pytest.mark.tc(id='TC-'+hashlib.sha256(item.nodeid.encode()).hexdigest()[:10].upper(),group=group,title=item.name.replace('_',' '),expected='All assertions in '+item.nodeid+' pass (auto-registered existing test)'))

_RESULTS=[]
@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item,call):
 outcome=yield;report=outcome.get_result();run=os.getenv('SCREENER_AUDIT_RUN_ID')
 if not run or not (report.when=='call' or report.when=='setup' and report.outcome!='passed'):return
 from screener.audit.evidence import write,now
 m=item.get_closest_marker('tc').kwargs
 row=dict(run_id=run,tc_id=m['id'],group_name=m['group'],title=m['title'],expected=m['expected'],nodeid=item.nodeid,status=report.outcome.upper(),duration_s=report.duration,created_at=now())
 _RESULTS.append(row);write('test_cases',row)
 fault=getattr(item,'fault_evidence',None)
 if fault:write('fault_test_runs',dict(run_id=run,**fault))
 elif m['id'].startswith('FI-'):write('fault_test_runs',dict(run_id=run,scenario_id=m['id'],description=m['title'],injected_fault='See case',expected=m['expected'],observed=str(report.longrepr)[:400],status='FAIL',mode='fault_injection',created_at=now()))

def pytest_sessionfinish(session,exitstatus):
 if not os.getenv('SCREENER_AUDIT_RUN_ID'):return
 from screener.audit.evidence import now
 data=dict(run_id=os.environ['SCREENER_AUDIT_RUN_ID'],generated_at=now(),total=len(_RESULTS),passed=sum(r['status']=='PASSED' for r in _RESULTS),failed=sum(r['status']=='FAILED' for r in _RESULTS),skipped=sum(r['status']=='SKIPPED' for r in _RESULTS),cases=_RESULTS,exit_code=int(exitstatus))
 Path('reports/test_results.json').write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')
