"""Run quality checks and publish evidence; never rerun the locked evaluation."""
from __future__ import annotations
import json,os,subprocess,sys,uuid,hashlib
from pathlib import Path
import _common
from screener.audit.evidence import ROOT,write,now,connect
CORE=('ingest','providers','quality','factors','scoring','validation','api','gate')

def coverage_summary(run):
 raw=json.loads((ROOT/'reports/coverage.json').read_text());modules=[];core_stats={}
 for file,r in raw['files'].items():
  summary=r['summary'];stmts=summary['num_statements'];miss=summary['missing_lines'];pct=summary['percent_covered'];normalized=file.replace('\\','/')
  modules.append(dict(module=normalized,stmts=stmts,miss=miss,cover_pct=pct))
  write('coverage_modules',dict(run_id=run,module=normalized,stmts=stmts,miss=miss,cover_pct=pct))
  group='gate' if normalized.endswith('scripts/lock_spec.py') else next((g for g in CORE if '/'+g+'/' in '/'+normalized),None)
  if group:
   a,b=core_stats.get(group,(0,0));core_stats[group]=(a+stmts,b+miss)
 total_stmts=sum(v[0] for v in core_stats.values());total_miss=sum(v[1] for v in core_stats.values())
 by_group={g:100*(a-b)/a if a else 100. for g,(a,b) in core_stats.items()};percent=100*(total_stmts-total_miss)/total_stmts
 result=dict(run_id=run,generated_at=now(),total=raw['totals']['percent_covered'],modules=modules,core=dict(percent=percent,by_group=by_group,passed=all(v>=80 for v in by_group.values())),threshold=80)
 (ROOT/'reports/coverage_summary.json').write_text(json.dumps(result,indent=2),encoding='utf-8');return result

def plan():
 data=json.loads((ROOT/'reports/test_results.json').read_text(encoding='utf-8'))
 front=json.loads((ROOT/'reports/frontend_test_results.json').read_text(encoding='utf-8')) if (ROOT/'reports/frontend_test_results.json').exists() else {}
 front_cases=[dict(run_id=front.get('run_id',data['run_id']),created_at=front.get('generated_at',now()),**row) for row in front.get('cases',[])]
 # Some fixtures isolate SCREENER_AUDIT_DB too; reconcile from actual hook results.
 with connect() as c:
  c.execute('DELETE FROM test_cases WHERE run_id=?',(data['run_id'],))
  if front_cases:c.execute("DELETE FROM test_cases WHERE run_id=? AND group_name='Frontend'",(front_cases[0]['run_id'],))
  for row in data['cases']+front_cases:
   cols=list(row);c.execute(f"INSERT INTO test_cases({','.join(cols)}) VALUES({','.join('?' for _ in cols)})",tuple(row[k] for k in cols))
 lines=['# Kế hoạch & kết quả kiểm thử','',f"Lần chạy: `{data['run_id']}`. ID TC-* là ca cũ được đăng ký tự động theo nodeid; FI-* có khai báo tường minh.",'','| ID | Nhóm | Mục tiêu | Đầu vào | Kỳ vọng | Trạng thái | nodeid |','|---|---|---|---|---|---|---|']
 for r in data['cases']+front_cases:
  source={**r,'inputs':'Fixtures and explicit assertions at nodeid; no live account data'}
  lines.append('| '+' | '.join(str(source.get(k,'')).replace('|','/').replace('\n',' ') for k in ('tc_id','group_name','title','inputs','expected','status','nodeid'))+' |')
 (ROOT/'docs/test_plan.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')

def main():
 protected=['reports/spec_v11_evaluation.json','config/spec_v1.yaml','config/spec_v1_1.lock.json'];before={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in protected}
 run='quality-'+uuid.uuid4().hex;env=os.environ.copy();env.update(SCREENER_AUDIT_RUN_ID=run,SCREENER_DB=str(ROOT/'data/audit/market_audit_copy.db'),PYTHONUTF8='1');temp=ROOT/'data/audit'/('pytest-'+run)
 commands=[[sys.executable,'-m','pytest','--basetemp='+str(temp),'--cov=src/screener','--cov=scripts','--cov-config=.coveragerc.audit','--cov-fail-under=80','--cov-report=json:reports/coverage.json','--cov-report=term-missing','-q','-p','no:cacheprovider'],['npm.cmd','test','--','--reporter=json','--outputFile=../reports/frontend_test_results.json'],[sys.executable,'scripts/check_consistency.py'],[sys.executable,'scripts/build_numbers.py']]
 codes=[]
 for i,command in enumerate(commands):
  cwd=ROOT/'frontend' if i==1 else ROOT
  with (ROOT/f'logs/quality_step_{i}.log').open('w',encoding='utf-8') as log:p=subprocess.run(command,cwd=cwd,env=env,stdout=log,stderr=subprocess.STDOUT)
  codes.append(p.returncode)
  if i==0 and (ROOT/'reports/coverage.json').exists():coverage_summary(run);plan()
  if i==1:
   raw=json.loads((ROOT/'reports/frontend_test_results.json').read_text(encoding='utf-8'));cases=[]
   for file in raw.get('testResults',[]):
    for a in file.get('assertionResults',[]):cases.append(dict(tc_id='FE-'+str(len(cases)+1).zfill(3),group_name='Frontend',title=a.get('fullName',a.get('title')),expected='Assertions pass',nodeid=file.get('name'),status=a.get('status','unknown').upper(),duration_s=(a.get('duration') or 0)/1000))
   normalized=dict(run_id=run,generated_at=now(),total=raw.get('numTotalTests'),passed=raw.get('numPassedTests'),failed=raw.get('numFailedTests'),skipped=raw.get('numPendingTests'),cases=cases)
   (ROOT/'reports/frontend_test_results.json').write_text(json.dumps(normalized,indent=2,ensure_ascii=False),encoding='utf-8')
   plan()
 subprocess.run([sys.executable,'scripts/sync_audit_docs.py'],cwd=ROOT,env=env,check=True)
 subprocess.run([sys.executable,'scripts/check_consistency.py'],cwd=ROOT,env=env,check=True)
 cov=json.loads((ROOT/'reports/coverage_summary.json').read_text())
 after={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in protected};unchanged=before==after
 (ROOT/'reports/audit/invariance.json').write_text(json.dumps(dict(files={f:dict(before=before[f],after=after[f],unchanged=before[f]==after[f]) for f in protected},all_unchanged=unchanged,eval_tables={},note='No eval_* tables exist in this project baseline'),indent=2),encoding='utf-8')
 subprocess.run([sys.executable,'scripts/render_audit_summary.py'],cwd=ROOT,env=env,check=True)
 status='PASS' if all(c==0 for c in codes) and cov['core']['passed'] and unchanged else 'FAIL'
 write('quality_runs',dict(run_id=run,created_at=now(),status=status,summary=json.dumps({'exit_codes':codes,'coverage':cov['core']})))
 print(json.dumps({'run_id':run,'status':status,'exit_codes':codes,'core':cov['core']}));return 0 if status=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
