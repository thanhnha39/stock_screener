"""Read-only SSI summary/OHLC comparison on reproducible exchange-stratified samples."""
import argparse,json,random,sqlite3
from pathlib import Path
import _common
from screener.audit.evidence import write,now,ROOT
from screener.audit.guards import compare_prices
from screener.ingest.normalize import normalize_stock_row
from screener.timeutil import parse_date

def main():
 p=argparse.ArgumentParser();p.add_argument('--samples',type=int,default=30);args=p.parse_args()
 s=_common.get_settings();provider=_common.build_chain(s).providers[0]
 c=sqlite3.connect((ROOT/'data/audit/market_audit_copy.db').as_uri()+'?mode=ro',uri=True)
 day=c.execute("SELECT MAX(trade_date) FROM daily_stock WHERE source='ssi'").fetchone()[0];selected=[]
 import yaml
 cfg=yaml.safe_load((ROOT/'config/spec_v1.yaml').read_text());rng=random.Random(cfg['seed'])
 for board in ('HOSE','HNX','UPCOM'):
  symbols=[r[0] for r in c.execute("SELECT DISTINCT d.symbol FROM daily_stock d JOIN universe u ON u.symbol=d.symbol WHERE d.source='ssi' AND d.trade_date=? AND u.exchange=? ORDER BY d.symbol",(day,board))]
  selected.extend((board,sym) for sym in rng.sample(symbols,min(len(symbols),max(1,args.samples//3))))
 c.close();run='crosscheck-'+now().replace(':','');rows=[];errors=[]
 for board,symbol in selected:
  try:
   a=provider.daily_stock_price(symbol,parse_date(day),parse_date(day));b=provider.daily_ohlc(symbol,parse_date(day),parse_date(day))
   a=[r for r in a if parse_date(r.get('tradingDate'))==parse_date(day)];b=[r for r in b if parse_date(r.get('tradingDate'))==parse_date(day)]
   if not a or not b:errors.append(dict(symbol=symbol,reason='One endpoint returned no matching date'));continue
   close_a=float(a[0]['close']);close_b=float(b[0]['close']);result=compare_prices(close_a,close_b)
   row=dict(run_id=run,scope='ssi_internal',symbol=symbol,trade_date=day,ssi_close=close_a,other_close=close_b,diff_bps=result['diff_bps'],within_threshold=int(result['within_threshold']),threshold_bps=1.,unit_note='Raw SSI v3 summary and OHLC close in VND; no automatic unit rescaling',created_at=now())
   write('crosscheck_prices',row);rows.append(row)
   print(f'Compared {len(rows)}/{len(selected)} {symbol}',flush=True)
  except Exception as e:errors.append(dict(symbol=symbol,reason=type(e).__name__))
 result=dict(run_id=run,generated_at=now(),scope='ssi_internal',samples_requested=len(selected),samples_completed=len(rows),errors=errors,neo_status='NEO chưa khả dụng / chưa cấu hình; SSI–NEO chưa thực hiện',rows=rows)
 (ROOT/'reports/crosscheck_prices.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
if __name__=='__main__':main()
