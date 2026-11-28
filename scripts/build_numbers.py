"""Build auditable numbers from a read-only audit copy and saved evidence."""
from __future__ import annotations
import argparse,ast,hashlib,json,sqlite3,subprocess,statistics
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import yaml
from audit_data_snapshot import digest_rows

ROOT=Path(__file__).resolve().parents[1]

def git(*args):
    p=subprocess.run(['git','-c',f'safe.directory={ROOT.as_posix()}',*args],cwd=ROOT,capture_output=True,text=True)
    return p.stdout.strip() if p.returncode==0 else None

def load(path):
    p=ROOT/path
    return json.loads(p.read_text(encoding='utf-8-sig')) if p.exists() else {}

def build(db_path='data/audit/market_audit_copy.db'):
    lock=load('config/spec_v1_1.lock.json');evaluation=load('reports/spec_v11_evaluation.json');supp=load('reports/spec_v11_supplementary.json')
    cfg=yaml.safe_load((ROOT/'config/spec_v1.yaml').read_text(encoding='utf-8'))
    db=sqlite3.connect((ROOT/db_path).resolve().as_uri()+'?mode=ro',uri=True)
    reasons={};sources={}
    def value(key,actual,source,reason=None):
        sources[key]=source
        if actual is None:reasons[key]=reason or 'Source does not contain this value'
        return actual
    def records(query,args=()):
        cur=db.execute(query,args);return [dict(zip([x[0] for x in cur.description],r)) for r in cur]
    def one(query,args=()):return db.execute(query,args).fetchone()[0]
    code_path='src/screener/scoring/spec_v1.py';code=(ROOT/code_path).read_text(encoding='utf-8')
    defaults={}
    for node in ast.walk(ast.parse(code)):
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=='get' and len(node.args)>1 and isinstance(node.args[0],ast.Constant):
            key=node.args[0].value
            if key in ('winsor','min_history','min_avg_val','max_zero_vol_20','weights'):
                try:defaults[key]=ast.literal_eval(node.args[1])
                except (ValueError,TypeError):pass
    parameters=dict(winsor=cfg['standardize']['winsor'],min_avg_value=cfg['universe']['min_avg_val'],min_history=cfg['universe']['min_history'],weights=cfg['weights'],horizon=cfg['evaluation']['primary']['horizon'])
    spec=dict(spec_version=value('spec.spec_version',cfg['spec_version'],'config/spec_v1.yaml'),tag=lock['tag'],tag_commit=git('rev-parse',lock['tag']+'^{commit}'),lock_commit=lock.get('git_commit'),config_path='config/spec_v1.yaml',config_sha256=hashlib.sha256((ROOT/'config/spec_v1.yaml').read_bytes()).hexdigest(),recorded_config_sha256=lock['sha256'],parameters=parameters,code_defaults=defaults,code_uses_config=True,implementation_source=code_path)
    for k in spec:sources.setdefault('spec.'+k,'config/spec_v1_1.lock.json / git / '+code_path)
    for k in parameters:sources['spec.parameters.'+k]='config/spec_v1.yaml'
    bounds=records("SELECT COUNT(*) rows,MIN(trade_date) first_date,MAX(trade_date) last_date,COUNT(DISTINCT trade_date) sessions,COUNT(DISTINCT symbol) symbols FROM daily_stock WHERE source='ssi'")[0]
    cutoff=lock['data']['asof'];locked_fp=lock['data'];current_fp=digest_rows(db,cutoff)
    mode_rows=records("SELECT collection_mode mode,COUNT(*) rows,COUNT(DISTINCT substr(collected_at,1,10)) collection_days FROM daily_stock WHERE source='ssi' GROUP BY collection_mode")
    data=dict(**bounds,asof=cutoff,rows_to_cutoff=current_fp['rows'],locked_fingerprint=locked_fp,current_fingerprint=current_fp,collection_modes=mode_rows,daily_collection_days=one("SELECT COUNT(DISTINCT substr(collected_at,1,10)) FROM daily_stock WHERE source='ssi' AND collection_mode='daily'"))
    import csv
    diff_path=ROOT/'reports/audit/data_differences.csv'
    differences=list(csv.DictReader(diff_path.open(encoding='utf-8'))) if diff_path.exists() else []
    data['rows_excluding_repair_mode_to_cutoff']=one("SELECT COUNT(*) FROM daily_stock WHERE source='ssi' AND trade_date<=? AND COALESCE(collection_mode,'')<>'repair'",(cutoff,))
    data['added_nonrepair_rows_vs_snapshot']=[r for r in differences if r['change_type']=='added_since_candidate' and r['collection_mode']!='repair']
    for k in data:sources['data.'+k]=db_path+'::daily_stock'+(' / config/spec_v1_1.lock.json' if 'locked' in k else '')
    quality=dict(duplicate_observations=one("SELECT COUNT(*) FROM (SELECT DISTINCT symbol,trade_date FROM quality_log WHERE kind='duplicate')"),foreign_missing_by_exchange=records("SELECT u.exchange,COUNT(*) rows,SUM(d.f_missing=1) missing FROM daily_stock d JOIN (SELECT DISTINCT symbol,exchange FROM universe WHERE index_code='ALL_MARKET' AND status='active') u ON u.symbol=d.symbol WHERE d.source='ssi' GROUP BY u.exchange"),price_event_flags=one('SELECT COUNT(*) FROM historical_factors WHERE row_present=1 AND flag_exrights_suspect=1'),deal_value_rows=one("SELECT COUNT(*) FROM daily_stock WHERE source='ssi' AND deal_val IS NOT NULL"),symbols_without_history=one("SELECT COUNT(DISTINCT u.symbol) FROM universe u WHERE u.index_code='ALL_MARKET' AND u.status='active' AND NOT EXISTS(SELECT 1 FROM daily_stock d WHERE d.symbol=u.symbol AND d.source='ssi')"),incident_days=one('SELECT COUNT(*) FROM foreign_incident_days WHERE incident=1'),incident_sessions=one('SELECT COUNT(*) FROM foreign_incident_days'))
    for k in quality:sources['quality.'+k]=db_path+'::quality_log/daily_stock/universe/historical_factors/foreign_incident_days'
    daily=evaluation.get('daily',[]);p=evaluation.get('primary',{});n=[r['n'] for r in daily];non=supp.get('nonoverlap',{})
    spreads=[r['top20_return']-r['equal_weight_return'] for r in daily if r.get('top20_return') is not None and r.get('equal_weight_return') is not None]
    run=evaluation.get('run',{})
    ev=dict(n_sessions=one('SELECT COUNT(DISTINCT trade_date) FROM index_daily WHERE trade_date BETWEEN ? AND ?',(locked_fp['first_date'],locked_fp['last_date'])),score_days=value('eval.score_days',None,'reports/spec_v11_evaluation.json','Saved evaluation does not record all scored sessions before forward-return filtering'),usable_days=p.get('n_days'),non_overlapping_n=p.get('non_overlapping_n'),first_day=daily[0]['trade_date'] if daily else None,last_day=daily[-1]['trade_date'] if daily else None,valid_observations=sum(n),stocks_per_day={'min':min(n),'median':statistics.median(n),'max':max(n)} if n else None,mean_ic=p.get('mean_ic'),hit_rate=p.get('hit_rate'),t=p.get('non_overlapping_t'),df=non.get('df'),p=p.get('non_overlapping_p'),p_alternative=non.get('alternative'),newey_west_t=p.get('t_newey_west'),top20_spread_vs_all=statistics.mean(spreads) if spreads else None,top20_spread_vs_rest=value('eval.top20_spread_vs_rest',None,'reports/spec_v11_evaluation.json','Per-day Top20 portfolio member counts/weights were not saved; exact 80%-rest return cannot be inferred safely'),attrition=sum(r.get('attrition_count',0) for r in daily),event_excluded=sum(r.get('event_excluded',0) for r in daily),exploratory=value('eval.exploratory',run.get('exploratory'),'reports/spec_v11_evaluation.json::run.exploratory','Original saved report does not contain run metadata; do not infer a passed gate'),recorded_lock_checks=value('eval.recorded_lock_checks',run.get('lock_checks'),'reports/spec_v11_evaluation.json::run.lock_checks','No saved lock checks in the primary report'),primary_report_sha256=hashlib.sha256((ROOT/'reports/spec_v11_evaluation.json').read_bytes()).hexdigest(),nonoverlap_mean=non.get('mean'))
    for k in ev:sources.setdefault('eval.'+k,'reports/spec_v11_evaluation.json / reports/spec_v11_supplementary.json')
    result=load('reports/test_results.json');cov=load('reports/coverage.json')
    tests={k:value('tests.'+k,result.get(k),'reports/test_results.json','Quality suite has not generated this evidence') for k in ('total','passed','failed','skipped')}
    tests['coverage_pct']=value('tests.coverage_pct',cov.get('totals',{}).get('percent_covered'),'reports/coverage.json','Coverage suite has not run')
    tests['core_coverage_pct']=value('tests.core_coverage_pct',load('reports/coverage_summary.json').get('core',{}).get('percent'),'reports/coverage_summary.json')
    tests['coverage_threshold']=value('tests.coverage_threshold',load('reports/coverage_summary.json').get('threshold'),'reports/coverage_summary.json')
    tests['modules']=value('tests.modules',load('reports/coverage_summary.json').get('modules'),'reports/coverage_summary.json','Module coverage not yet built')
    from screener.audit.evidence import read
    fault_rows=read('fault_test_runs');latest={}
    for row in fault_rows:latest[(row.get('mode'),row.get('scenario_id'))]=row
    fi=[r for r in latest.values() if r.get('mode')=='fault_injection']
    cross=load('reports/crosscheck_prices.json');spreads=[r['diff_bps'] for r in cross.get('rows',[])]
    consistency=load('reports/consistency_report.json')
    technical=dict(neo_status=load('reports/failover_drill.json').get('observed'),fault_scenarios=len(fi),fault_passed=sum(r.get('status')=='PASS' for r in fi),crosscheck_samples=len(spreads),crosscheck_max_bps=max(spreads) if spreads else None,consistency=consistency.get('summary'),frontend={k:load('reports/frontend_test_results.json').get(k) for k in ('total','passed','failed','skipped')})
    for key in technical:sources['technical_evidence.'+key]='data/audit/evidence.db / reports/crosscheck_prices.json / reports/consistency_report.json / reports/frontend_test_results.json'
    db.close()
    return dict(generated_at=datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).isoformat(),git_head=git('rev-parse','HEAD'),built_from=sources,missing_reasons=reasons,spec=spec,data=data,quality=quality,eval=ev,tests=tests,technical_evidence=technical)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--db',default='data/audit/market_audit_copy.db');args=parser.parse_args();output=ROOT/'reports/numbers.json';output.write_text(json.dumps(build(args.db),indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8');print('Built reports/numbers.json')
