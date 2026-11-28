"""Fill missing observations across the stored window without replacing stock rows."""
from __future__ import annotations
import argparse
import hashlib
import json
from datetime import date,timedelta
from pathlib import Path
import _common
from screener.ingest.collector import Collector
from screener.timeutil import now_vn
from ingest_eod_market import configure_logging,export_samples


def coverage(db,start,end):
    return db.query("SELECT d.trade_date,u.exchange,COUNT(DISTINCT d.symbol) AS symbols FROM daily_stock d JOIN universe u ON u.symbol=d.symbol AND u.index_code='ALL_MARKET' AND u.status='active' WHERE d.source='ssi' AND d.trade_date BETWEEN ? AND ? GROUP BY d.trade_date,u.exchange ORDER BY d.trade_date,u.exchange",(start,end))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--from-date',type=date.fromisoformat)
    parser.add_argument('--to-date',type=date.fromisoformat,default=now_vn().date())
    args=parser.parse_args();configure_logging()
    settings=_common.get_settings();db=_common.get_db(settings)
    stamp=now_vn().strftime('%Y%m%d_%H%M%S');out=Path('reports')/f'gap_recovery_{stamp}';out.mkdir(parents=True)
    primary=Path('reports/spec_v11_evaluation.json')
    frozen_hash=hashlib.sha256(primary.read_bytes()).hexdigest() if primary.exists() else None
    try:
        earliest=db.query("SELECT MIN(trade_date) AS first FROM daily_stock WHERE source='ssi'").iloc[0,0]
        start=args.from_date or date.fromisoformat(earliest)
        end=args.to_date
        if end<start:raise ValueError('End date precedes start date')
        # Weekdays are candidate dates, not a claim that holidays are trading sessions.
        days=[];day=start
        while day<=end:
            if day.weekday()<5:days.append(day.isoformat())
            day+=timedelta(days=1)
        symbols=db.query("SELECT DISTINCT symbol FROM universe WHERE index_code='ALL_MARKET' AND status='active' ORDER BY symbol")["symbol"].tolist()
        rows=db.query("SELECT symbol,trade_date FROM daily_stock WHERE source='ssi' AND trade_date BETWEEN ? AND ?",(start.isoformat(),end.isoformat()))
        have={}
        for symbol,day in rows.itertuples(index=False,name=None):have.setdefault(symbol,set()).add(day)
        plan={symbol:[day for day in days if day not in have.get(symbol,set())] for symbol in symbols}
        plan={s:dates for s,dates in plan.items() if dates}
        before=coverage(db,start.isoformat(),end.isoformat());before.to_csv(out/'coverage_before.csv',index=False)
        (out/'plan.json').write_text(json.dumps({'start':str(start),'end':str(end),'candidate_weekdays':days,'symbols':len(symbols),'requests':len(plan),'missing_observations':sum(map(len,plan.values()))},indent=2),encoding='utf-8')
        print(f'REPAIR_START range={start}..{end} symbols={len(symbols)} requests={len(plan)}',flush=True)
        collector=Collector(db,_common.build_chain(settings),settings.get('factors.foreign_zero_means_missing',True))
        inserted=0
        for i,(symbol,dates) in enumerate(plan.items(),1):
            n=collector.fetch_symbol(symbol,date.fromisoformat(dates[0]),date.fromisoformat(dates[-1]),'repair',missing_only=True)
            inserted+=n
            if i%50==0 or i==len(plan):print(f'REPAIR_PROGRESS {i}/{len(plan)} inserted={inserted} last={symbol}',flush=True)
        for index_id in ('VNINDEX','HNXINDEX','UPCOMINDEX'):
            existing=set(db.query('SELECT trade_date FROM index_daily WHERE index_id=? AND trade_date BETWEEN ? AND ?',(index_id,str(start),str(end)))['trade_date'])
            for day in days:
                if day not in existing:collector.fetch_index(index_id,date.fromisoformat(day),date.fromisoformat(day),'repair')
        after=coverage(db,str(start),str(end));after.to_csv(out/'coverage_after.csv',index=False)
        now_have=db.query("SELECT symbol,trade_date FROM daily_stock WHERE source='ssi' AND trade_date BETWEEN ? AND ?",(str(start),str(end)))
        seen=set(now_have.itertuples(index=False,name=None))
        missing=[{'symbol':s,'trade_date':day} for s in symbols for day in days if (s,day) not in seen]
        import pandas as pd
        pd.DataFrame(missing,columns=['symbol','trade_date']).to_csv(out/'unresolved.csv',index=False)
        if frozen_hash and hashlib.sha256(primary.read_bytes()).hexdigest()!=frozen_hash:raise RuntimeError('Frozen evaluation report changed')
        export_samples(db)
        (out/'summary.json').write_text(json.dumps({'started_window':str(start),'end':str(end),'inserted_stock_rows':inserted,'unresolved_candidate_observations':len(missing),'primary_report_unchanged':True,'finished_at':now_vn().isoformat()},indent=2),encoding='utf-8')
        print(f'REPAIR_DATA_DONE inserted={inserted} unresolved_candidates={len(missing)} report={out}',flush=True)
    finally:db.close()
    from compute_spec_scores import main as publish
    publish()
    print('REPAIR_COMPLETE',flush=True)

if __name__=='__main__':main()
