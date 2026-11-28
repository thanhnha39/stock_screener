"""Summarize stored IC observations without rerunning scores or future returns."""
import hashlib
import json
from pathlib import Path
import numpy as np
import yaml
from scipy import stats

def main():
    path=Path('reports/spec_v11_evaluation.json')
    before=hashlib.sha256(path.read_bytes()).hexdigest()
    report=json.loads(path.read_text(encoding='utf-8'))
    cfg=yaml.safe_load(Path('config/spec_v1.yaml').read_text(encoding='utf-8'))
    lock=json.loads(Path('config/spec_v1_1.lock.json').read_text(encoding='utf-8'))
    assert hashlib.sha256(Path('config/spec_v1.yaml').read_bytes()).hexdigest()==lock['sha256']
    horizon=report['primary']['horizon']
    x=np.array([r['ic'] for r in report['daily'] if r['ic'] is not None])
    sample=x[::horizon]
    result=stats.ttest_1samp(sample,0)
    assert abs(result.statistic-report['primary']['non_overlapping_t'])<1e-7
    assert abs(result.pvalue-report['primary']['non_overlapping_p'])<1e-7
    se=stats.sem(sample)
    ci=stats.t.interval(.95,len(sample)-1,loc=sample.mean(),scale=se)
    rng=np.random.default_rng(cfg['seed'])
    reps=cfg['evaluation']['bootstrap']['n']
    means=[]
    for _ in range(reps):
        starts=rng.integers(0,len(x)-horizon+1,size=int(np.ceil(len(x)/horizon)))
        draw=np.concatenate([x[start:start+horizon] for start in starts])[:len(x)]
        means.append(float(draw.mean()))
    output={'primary_report_sha256':before,'provenance':'derived_from_saved_daily_ic',
            'bootstrap':{'ci':np.quantile(means,[.025,.975]).tolist(),'n':reps,'block':horizon,'method':'moving_block_percentile'},
            'nonoverlap':{'mean':float(sample.mean()),'n':len(sample),'df':len(sample)-1,'t':float(result.statistic),'p_value':float(result.pvalue),'alternative':'two-sided','ci95':[float(v) for v in ci],'start_offset':0},
            'quantiles':None,'groups':None,'stability':None,'sensitivity':None,'correlation':None}
    assert before==hashlib.sha256(path.read_bytes()).hexdigest()
    Path('reports/spec_v11_supplementary.json').write_text(json.dumps(output,indent=2,allow_nan=False),encoding='utf-8')
    print(json.dumps(output,indent=2))
if __name__=='__main__':main()
