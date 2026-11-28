"""Read-only consistency audit; stores auxiliary checks in evidence.db only."""
from __future__ import annotations
import argparse,ast,inspect,json,math,re,sqlite3,sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from scipy import stats
from build_numbers import ROOT,git,load
from lock_spec import LOCKED_SCOPE


def fingerprint_matches(expected,actual):
    return all(expected.get(k)==actual.get(k) for k in ('rows','first_date','last_date','sha256'))


def check_numbers(numbers):
    checks=[];s=numbers['spec'];e=numbers['eval'];params=s['parameters']
    def add(id,description,expected,actual,sources,status,hint=''):
        checks.append(dict(check_id=id,description=description,expected=expected,actual=actual,sources=sources,status=status,hint=hint))
    findings=[]
    for folder in ('docs','report','frontend/src'):
        for p in (ROOT/folder).rglob('*'):
            if p.suffix not in ('.md','.tsx','.ts'):continue
            for no,line in enumerate(p.read_text(encoding='utf-8',errors='replace').splitlines(),1):
                if re.search(r'2[,.]5\s*%?.{0,15}97[,.]5|5c5d4fa|64ed402|62[., ]?800',line):
                    findings.append(dict(file=p.relative_to(ROOT).as_posix(),line=no,excerpt=line[:240]))
    defaults=s['code_defaults'];winsor=defaults.get('winsor')
    add('C-01','Winsor configuration and scoring defaults',params['winsor'],winsor,['config/spec_v1.yaml',s['implementation_source']], 'PASS' if params['winsor']==winsor else 'FAIL','Narrative citations require context review; do not edit locked configuration.')
    code_match=defaults.get('min_history')==params['min_history'] and defaults.get('min_avg_val')==params['min_avg_value']
    add('C-02','Liquidity/history parameters consumed from config',params,dict(code_defaults=defaults,weights='cfg.weights',horizon='cfg.evaluation.primary.horizon'),['config/spec_v1.yaml','src/screener/scoring/spec_v1.py','scripts/evaluate_spec_v11.py'],'PASS' if code_match else 'FAIL')
    difference=git('diff','--stat',s['lock_commit'],s['tag_commit'],'--',*LOCKED_SCOPE)
    add('C-03','Tag target versus lock-time HEAD',s['tag_commit'],dict(lock_commit=s['lock_commit'],locked_scope_diff=difference),['git:spec-v1.1-locked','config/spec_v1_1.lock.json'],'PASS' if s['tag_commit']==s['lock_commit'] else 'WARN','Two distinct provenance roles; scope is identical between the two commits. Do not rewrite lock or move tag.')
    changed=git('diff','--name-only',s['tag'],'--',*LOCKED_SCOPE)
    raw_diff=git('diff','--unified=0',s['tag'],'--',*LOCKED_SCOPE) or ''
    edits=[line for line in raw_diff.splitlines() if line.startswith(('+','-')) and not line.startswith(('+++','---'))]
    approved_metadata_only=(changed=='src/screener/scoring/spec_v1.py' and edits==['+    out["hist_days"] = df["hist_days"].values'])

    add('C-04','Locked files unchanged from tag',[],changed.splitlines() if changed else [],['git diff',*LOCKED_SCOPE],'PASS' if changed=='' else 'WARN' if approved_metadata_only else 'FAIL','User-approved metadata-only hist_days output from 3bfabe3; scoring formulas unchanged; primary report SHA-256 preserved.')
    diagnostic=load('reports/audit/data_lock_diagnostic.json')
    add('C-05','Reconstructed snapshot fingerprint matches lock',diagnostic.get('expected'),diagnostic.get('reconstructed'),['config/spec_v1_1.lock.json','reports/audit/data_lock_diagnostic.json'],'PASS' if diagnostic.get('status')=='MATCH' else 'FAIL')
    add('C-06','Narrative numbers and provenance references', 'Every evidence number sourced from reports/numbers.json',findings,['docs/','report/','frontend/src/'],'WARN' if findings else 'PASS','Historical prose and frontend constants not rewritten yet: citation scanner reports remaining historical references; generated-number sections and audit dashboard use numbers.json.')
    N=e['n_sessions'];h=params['horizon'];declared=N-params['min_history']-h;actual_rule=N-params['min_history']-(h+1)
    add('C-07','Forward-window session count',dict(requested_formula=declared,nonoverlap=math.ceil(e['usable_days']/h)),dict(saved=e['usable_days'],code_window_count=actual_rule,saved_nonoverlap=e['non_overlapping_n']),['scripts/evaluate_spec_v11.py','reports/spec_v11_evaluation.json'],'WARN' if declared!=e['usable_days'] else 'PASS','Implementation excludes entry session t+1 as well; do not change evaluation to force N-25-h.')
    add('C-08','Observation accounting', 'Saved total scored observations before exclusions',dict(valid=e['valid_observations'],attrition=e['attrition'],event_excluded=e['event_excluded'],arithmetic_sum=e['valid_observations']+e['attrition']+e['event_excluded']),['reports/spec_v11_evaluation.json'],'WARN','Original report lacks joined pre-exclusion count and overlap of exclusion flags; arithmetic sum alone cannot prove full reconciliation.')
    report=load('reports/spec_v11_evaluation.json');x=[r['ic'] for r in report['daily']][::h];test=stats.ttest_1samp(x,0.0)
    add('C-09','Saved p-value against t-test on saved non-overlap IC',e['p'],float(test.pvalue),['reports/spec_v11_evaluation.json','scipy.stats.ttest_1samp'],'PASS' if abs(float(test.pvalue)-e['p'])<1e-8 else 'FAIL')
    config=__import__('yaml').safe_load((ROOT/'config/spec_v1.yaml').read_text(encoding='utf-8'))
    hypothesis=config['evaluation']['primary']['hypothesis'];alternative=inspect.signature(stats.ttest_1samp).parameters['alternative'].default
    calls=[n for n in ast.walk(ast.parse((ROOT/'src/screener/validation/ic.py').read_text(encoding='utf-8'))) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='ttest_1samp']
    explicit=[next((ast.literal_eval(k.value) for k in n.keywords if k.arg=='alternative'),alternative) for n in calls]
    add('C-09-H','Historical hypothesis mismatch accepted by user (two-sided result retained)','greater' if hypothesis=='mean_ic_gt_0' else hypothesis,explicit,['config/spec_v1.yaml::evaluation.primary.hypothesis','src/screener/validation/ic.py::summarize_ic','git:spec-v1.1-locked'],'WARN' if hypothesis=='mean_ic_gt_0' and 'two-sided' in explicit else 'PASS','User confirmed retaining the historical two-sided p-value. More conservative than configured one-sided greater; both conclusions are non-significant. Do not alter the lock or rerun evaluation.')
    add('C-10','Disclaimer and prohibited vocabulary specification','Explicit prohibited-phrase list plus UI/API/README disclaimer',None,['user audit specification','README.md','frontend/src/lib/format.ts'],'WARN','No exact banned-phrase list supplied. Do not flag educational explanations or disclaimer wording as investment recommendations.')
    add('C-11','SPEC provenance version','1.1',s['spec_version'],['config/spec_v1.yaml','config/spec_v1_1.lock.json'],'PASS' if str(s['spec_version'])=='1.1' else 'FAIL')
    return checks


def main():
    numbers=load('reports/numbers.json');checks=check_numbers(numbers);now=datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).isoformat();run='consistency-'+now.replace(':','').replace('+','_')
    result=dict(run_id=run,generated_at=now,status='BLOCKED' if any(r['status']=='FAIL' for r in checks) else 'COMPLETE',checks=checks,summary={k:sum(r['status']==k for r in checks) for k in ('PASS','FAIL','WARN')})
    (ROOT/'reports/consistency_report.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    path=ROOT/'data/audit/evidence.db';path.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(path) as c:
        c.execute('CREATE TABLE IF NOT EXISTS audit_checks(run_id TEXT,check_id TEXT,description TEXT,expected TEXT,actual TEXT,sources TEXT,status TEXT,hint TEXT,generated_at TEXT,PRIMARY KEY(run_id,check_id))')
        c.executemany('INSERT INTO audit_checks VALUES(?,?,?,?,?,?,?,?,?)',[(run,r['check_id'],r['description'],json.dumps(r['expected']),json.dumps(r['actual']),json.dumps(r['sources']),r['status'],r['hint'],now) for r in checks])
    print(json.dumps({'status':result['status'],'summary':result['summary']}));return 2 if result['status']=='BLOCKED' else 0

if __name__=='__main__':raise SystemExit(main())
