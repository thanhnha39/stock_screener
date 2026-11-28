"""Check whether stored operational factors reproduce the frozen daily results."""
import json
from pathlib import Path
import pandas as pd
import yaml
import _common
from screener.scoring.spec_v1 import score_spec_all
from screener.store.loaders import load_panel
from screener.validation.spec_v11 import forward_windows,clean_forward_windows

def main():
    report=json.loads(Path('reports/spec_v11_evaluation.json').read_text())
    lock=json.loads(Path('config/spec_v1_1.lock.json').read_text())
    d=_common.get_db(_common.get_settings())
    dates=[r['trade_date'] for r in report['daily']]
    factors=d.query('SELECT * FROM historical_factors WHERE trade_date BETWEEN ? AND ?', (min(dates),max(dates)))
    cfg=yaml.safe_load(Path('config/spec_v1.yaml').read_text())
    scores=score_spec_all(factors,cfg)
    panel=load_panel(d);panel=panel[panel.trade_date<=lock['data']['asof']]
    calendar=d.query('SELECT DISTINCT trade_date FROM index_daily WHERE trade_date BETWEEN ? AND ? ORDER BY trade_date',(lock['data']['first_date'],lock['data']['asof'])).trade_date.tolist()
    windows=clean_forward_windows(forward_windows(panel,calendar,report['primary']['horizon']))
    joined=scores[scores.eligible & scores.composite.notna()].merge(windows,on=['symbol','trade_date','exchange'],how='left')
    mismatches=[]
    for row in report['daily']:
        group=joined[joined.trade_date==row['trade_date']];good=group.dropna(subset=['future_return'])
        ic=good.composite.corr(good.future_return,method='spearman')
        if len(good)!=row['n'] or abs(ic-row['ic'])>1e-7:mismatches.append({'date':row['trade_date'],'old_n':row['n'],'new_n':len(good),'old_ic':row['ic'],'new_ic':ic})
    Path('reports/validation_replay_audit.json').write_text(json.dumps({'matched':not mismatches,'mismatches':mismatches},indent=2),encoding='utf8')
    print('matched',not mismatches,'mismatch_days',len(mismatches))
    d.close()
if __name__=='__main__':main()
