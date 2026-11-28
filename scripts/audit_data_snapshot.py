"""Reconstruct a lock candidate from pre-lock raw data; never alter the live DB."""
from __future__ import annotations
import argparse,csv,hashlib,json,sqlite3
from datetime import datetime
from pathlib import Path
import _common
from screener.ingest.normalize import normalize_stock_row
from lock_spec import DATA_FIELDS


def digest_rows(conn,asof):
    h=hashlib.sha256();count=0;first=last=None
    for row in conn.execute(f"SELECT {DATA_FIELDS} FROM daily_stock WHERE source='ssi' AND trade_date<=? ORDER BY symbol,trade_date,source",(asof,)):
        h.update((json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n').encode());count+=1
        first=min(first,row[1]) if first else row[1];last=max(last,row[1]) if last else row[1]
    return dict(rows=count,first_date=first,last_date=last,sha256=h.hexdigest())


def reconstruct(db_path,output_dir):
    lock=json.loads(Path('config/spec_v1_1.lock.json').read_text(encoding='utf-8'))
    cutoff=lock['data']['asof'];locked_at=datetime.fromisoformat(lock['locked_at'])
    src=sqlite3.connect(Path(db_path).resolve().as_uri()+'?mode=ro',uri=True)
    folder=Path(output_dir);folder.mkdir(parents=True,exist_ok=True)
    candidate=folder/f'market_data_{cutoff}.candidate.db'
    if candidate.exists():raise RuntimeError('Candidate exists; preserve the previous diagnostic')
    dst=sqlite3.connect(candidate)
    dst.execute(src.execute("SELECT sql FROM sqlite_master WHERE name='daily_stock'").fetchone()[0])
    count_payloads=0;seen={}
    for payload,ts in src.execute("SELECT payload,fetched_at FROM raw_responses WHERE source='ssi' AND endpoint='data/securitiesSummary' AND fetched_at<=? ORDER BY fetched_at,rowid",(lock['locked_at'],)):
        if datetime.fromisoformat(ts)>locked_at:continue
        count_payloads+=1
        for raw in json.loads(payload):
            row=normalize_stock_row(raw,'ssi','backfill',ts,True)
            if not row or row['trade_date']>cutoff:continue
            # Reapply the existing quality gate's exclusion rules only; no price repair.
            if row['close'] is None or any(row[k] is not None and row[k]<=0 for k in ('close','open','high','low')):continue
            if any(row[k] is not None and row[k]<0 for k in ('volume','value')):continue
            if row['high'] is not None and row['low'] is not None and row['high']<row['low']:continue
            seen[(row['symbol'],row['trade_date'],row['source'])]=row
    if seen:
        cols=list(next(iter(seen.values())))
        dst.executemany(f"INSERT INTO daily_stock({','.join(cols)}) VALUES({','.join('?' for _ in cols)})",[tuple(r[c] for c in cols) for r in seen.values()]);dst.commit()
    actual=digest_rows(dst,cutoff);live=digest_rows(src,cutoff)
    expected={k:lock['data'][k] for k in ('rows','first_date','last_date','sha256')}
    matched=actual==expected
    fields=DATA_FIELDS.split(',');extra=['collected_at','collection_mode'];selection=','.join(fields+extra)
    old={r[:3]:r for r in dst.execute(f"SELECT {selection} FROM daily_stock WHERE source='ssi' AND trade_date<=?",(cutoff,))}
    current={r[:3]:r for r in src.execute(f"SELECT {selection} FROM daily_stock WHERE source='ssi' AND trade_date<=?",(cutoff,))}
    differences=[]
    for key in sorted(set(old)|set(current)):
        a=old.get(key);b=current.get(key)
        changed=[f for i,f in enumerate(fields) if a and b and a[i]!=b[i]]
        if not a or not b or changed:
            differences.append(dict(symbol=key[0],trade_date=key[1],source=key[2],change_type='added_since_candidate' if a is None else 'missing_from_current' if b is None else 'value_changed',collected_at=(b or a)[len(fields)],collection_mode=(b or a)[len(fields)+1],changed_fields=';'.join(changed)))
    report=Path('reports/audit');report.mkdir(parents=True,exist_ok=True)
    with (report/'data_differences.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['symbol','trade_date','source','change_type','collected_at','collection_mode','changed_fields']);writer.writeheader();writer.writerows(differences)
    changes={kind:sum(r['change_type']==kind for r in differences) for kind in ('added_since_candidate','missing_from_current','value_changed')}
    result=dict(status='MATCH' if matched else 'BLOCKED',expected=expected,reconstructed=actual,current=live,pre_lock_payloads=count_payloads,raw_reconstruction_rules='Latest valid SSI raw observation at or before locked_at, trade_date <= asof; existing normalization and exclusion rules; no invented rows or hash tuning.',changes=changes,comparison_basis='verified_locked_snapshot' if matched else 'unverified_raw_candidate_not_original_snapshot',candidate=str(candidate),reason=None if matched else 'Cannot reconstruct the exact locked fingerprint from available pre-lock raw responses; user decision required.')
    dst.close();src.close()
    if matched:
        final=candidate.with_name(f'market_data_{cutoff}.db');candidate.rename(final);final.chmod(0o444);result['snapshot']=str(final)
    (report/'data_lock_diagnostic.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))
    return matched

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--db',default='data/audit/market_audit_copy.db');p.add_argument('--output-dir',default='data/snapshots');args=p.parse_args()
    raise SystemExit(0 if reconstruct(args.db,args.output_dir) else 2)
