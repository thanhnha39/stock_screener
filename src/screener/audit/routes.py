"""Read-only evidence routes; no lock checks are recomputed on page load."""
from __future__ import annotations
import json,sqlite3,statistics
from typing import Any
from fastapi import APIRouter,HTTPException
from pydantic import BaseModel
from .evidence import ROOT,load,read,envelope

class AuditResponse(BaseModel):
 run_id:str
 generated_at:str
 data:dict[str,Any]
router=APIRouter(prefix='/audit',tags=['audit'])
def response(data,run_id=None):return envelope(data,run_id)
@router.get('/numbers',response_model=AuditResponse)
def numbers():
 data=load('numbers.json')
 if data is None:raise HTTPException(404,'Audit numbers have not been generated')
 return response(data)
@router.get('/consistency',response_model=AuditResponse)
def consistency():
 data=load('consistency_report.json')
 return response(data or {'checks':[],'summary':{},'status':'not_available'},data.get('run_id') if data else None)
@router.get('/failover-tests',response_model=AuditResponse)
def failover_tests():
 rows=read('fault_test_runs');latest={}
 for r in rows:latest[(r['mode'],r['scenario_id'])]=r
 return response({'rows':list(latest.values()),'summary':{s:sum(r['status']==s for r in latest.values()) for s in ('PASS','FAIL','SKIP')}})
@router.get('/failover-events',response_model=AuditResponse)
def failover_events():
 p=ROOT/'data/audit/market_audit_copy.db';rows=[]
 if p.exists():
  with sqlite3.connect(p.as_uri()+'?mode=ro',uri=True) as c:
   c.row_factory=sqlite3.Row
   rows=[dict(r) for r in c.execute("SELECT ts,job,symbol,source,status,detail FROM collection_log WHERE status='fallback_used' ORDER BY ts DESC LIMIT 100")]
 return response({'rows':rows,'mode':'production','source':'Read-only copy of production collection_log; fault injection uses another DB'})
@router.get('/crosscheck',response_model=AuditResponse)
def crosscheck():
 record=load('crosscheck_prices.json') or {};rows=record.get('rows',[]);spreads=[r['diff_bps'] for r in rows]
 summary={'n':len(rows),'median_bps':statistics.median(spreads) if spreads else None,'max_bps':max(spreads) if spreads else None,'within_threshold_rate':sum(bool(r['within_threshold']) for r in rows)/len(rows) if rows else None}
 return response({'rows':rows,'summary':summary,'neo_status':record.get('neo_status','NEO chưa khả dụng / chưa cấu hình; chưa thực hiện SSI–NEO'),'scope':'ssi_internal'},record.get('run_id'))
@router.get('/test-plan',response_model=AuditResponse)
def test_plan():
 record=load('test_results.json') or {}
 front=load('frontend_test_results.json') or {}
 summary={k:(record.get(k) or 0)+(front.get(k) or 0) for k in ('total','passed','failed','skipped')};summary.update(python_total=record.get('total'),frontend_total=front.get('total'))
 return response({'cases':record.get('cases',[])+front.get('cases',[]),'summary':summary,'frontend':front},record.get('run_id'))
@router.get('/coverage',response_model=AuditResponse)
def coverage():
 record=load('coverage_summary.json') or {};return response({'total':record.get('total'),'modules':record.get('modules',[]),'core':record.get('core',{}),'threshold':record.get('threshold')},record.get('run_id'))
@router.get('/data-lock',response_model=AuditResponse)
def data_lock():
 n=load('numbers.json') or {};diag=load('audit/data_lock_diagnostic.json') or {};report=load('spec_v11_evaluation.json') or {};run=report.get('run',{})
 return response({'recorded_fingerprint':n.get('data',{}).get('locked_fingerprint'),'recorded_checks':run.get('lock_checks'),'recorded_run':run or None,'current_fingerprint':n.get('data',{}).get('current_fingerprint'),'drift':{'added':diag.get('changes',{}).get('added_since_candidate'),'changed':diag.get('changes',{}).get('value_changed')},'snapshot_status':diag.get('status'),'checks_note':'Dấu kiểm là kết quả tại thời điểm chạy đánh giá. Không tự tính lại khi mở trang. Không có dấu kiểm đã lưu thì hiển thị chưa có bằng chứng.','invariance':load('audit/invariance.json')})
