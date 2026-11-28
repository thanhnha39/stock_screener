"""One-off exploratory diagnostics on current historical observations.

Never overwrite the frozen evaluation or label reconstructed results as locked.
"""
import copy
import hashlib
import json
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
import numpy as np
import pandas as pd
import yaml
import _common
from screener.scoring.spec_v1 import score_spec_all
from screener.store.loaders import load_panel
from screener.validation.spec_v11 import forward_windows,clean_forward_windows

def measure(scores,windows,minimum):
    eligible=scores[scores.eligible & scores.composite.notna()]
    joined=eligible.merge(windows,on=['symbol','trade_date','exchange'],how='left')
    daily=[];quant=[]
    for day,g in joined.groupby('trade_date'):
        good=g.dropna(subset=['future_return'])
        if len(good)<minimum:continue
        threshold=g.composite.quantile(.8)
        top=good.loc[good.composite>=threshold,'future_return']
        daily.append({'trade_date':day,'ic':good.composite.corr(good.future_return,method='spearman'),
                      'spread':float(top.mean()-good.future_return.mean()),'n':len(good)})
        q=5 if len(good)>=100 else 3 if len(good)>=60 else 0
        if q:
            bins=pd.qcut(good.composite.rank(method='first'),q,labels=False)+1
            for number,part in good.groupby(bins):quant.append({'n_groups':q,'quantile':int(number),'mean_fwd':float(part.future_return.mean())})
    return pd.DataFrame(daily),pd.DataFrame(quant),eligible

def main():
    report_path=Path('reports/spec_v11_evaluation.json');before=hashlib.sha256(report_path.read_bytes()).hexdigest()
    frozen=json.loads(report_path.read_text());lock=json.loads(Path('config/spec_v1_1.lock.json').read_text())
    output=Path('reports/validation_exploratory_diagnostics.json')
    if output.exists():raise RuntimeError('Diagnostics already exist; preserve this run rather than selecting repeats')
    cfg=yaml.safe_load(Path('config/spec_v1.yaml').read_text());days=[r['trade_date'] for r in frozen['daily']]
    db=_common.get_db(_common.get_settings())
    factors=db.query('SELECT * FROM historical_factors WHERE trade_date BETWEEN ? AND ?',(min(days),max(days)))
    factors=factors[factors.trade_date.isin(days)]
    panel=load_panel(db);panel=panel[panel.trade_date<=lock['data']['asof']]
    calendar=db.query('SELECT DISTINCT trade_date FROM index_daily WHERE trade_date BETWEEN ? AND ? ORDER BY trade_date',(lock['data']['first_date'],lock['data']['asof'])).trade_date.tolist()
    windows=clean_forward_windows(forward_windows(panel,calendar,frozen['primary']['horizon']))
    base=score_spec_all(factors,cfg);daily,q,eligible=measure(base,windows,cfg['evaluation']['min_stocks_ic'])
    labels=['Động lượng','Thanh khoản','Khối ngoại','Cung–Cầu'];cols=['G_momentum','G_liquidity','G_foreign','G_supply_demand']
    matrices=[g[cols].corr(method='spearman').to_numpy() for _,g in eligible.groupby('trade_date')]
    matrix=np.nanmean(matrices,axis=0)
    correlation={a:{b:float(matrix[i,j]) for j,b in enumerate(labels)} for i,a in enumerate(labels)}
    variants={'baseline':cfg}
    for key,value in [('liq_2',2e9),('liq_10',10e9)]:
        v=copy.deepcopy(cfg);v['universe']['min_avg_val']=value;variants[key]=v
    v=copy.deepcopy(cfg);v['standardize']['winsor']=[.05,.95];variants['winsor_5_95']=v
    sensitivity=[]
    for key,settings in variants.items():
        frame=daily if key=='baseline' else measure(score_spec_all(factors,settings),windows,cfg['evaluation']['min_stocks_ic'])[0]
        sensitivity.append({'variant':key,'mean_ic':float(frame.ic.mean()),'spread':float(frame.spread.mean()),'n_days':len(frame)})
    quantiles=q.groupby(['n_groups','quantile']).mean(numeric_only=True).reset_index().to_dict('records')
    mismatch=[]
    for old in frozen['daily']:
        r=daily[daily.trade_date==old['trade_date']]
        if r.empty or int(r.iloc[0]['n'])!=old['n'] or abs(r.iloc[0].ic-old['ic'])>1e-7:mismatch.append(old['trade_date'])
    payload={'exploratory':True,'created_at':datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).isoformat(),
             'primary_report_sha256':before,'sample_first':min(days),'sample_last':max(days),'mismatched_days':mismatch,
             'quantiles':quantiles,'correlation':correlation,'weight_sensitivity':sensitivity,
             'benchmark':float(eligible.merge(windows,on=['symbol','trade_date','exchange']).groupby('trade_date').future_return.mean().mean())}
    assert before==hashlib.sha256(report_path.read_bytes()).hexdigest()
    output.write_text(json.dumps(payload,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf8');db.close()
    print('Saved exploratory diagnostics;',len(quantiles),'quantiles;',len(sensitivity),'variants;',len(mismatch),'days differ from locked primary')
if __name__=='__main__':main()
