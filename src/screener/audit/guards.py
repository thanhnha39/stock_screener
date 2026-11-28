"""Opt-in guard/validator used by isolated evidence drills and ingestion adapters."""
import hashlib,json,math
from screener.providers.base import ProviderError
from .evidence import write,now

def validate_rows(rows):
 if not isinstance(rows,list) or any(not isinstance(r,dict) or not (r.get('symbol') or r.get('Symbol')) or not (r.get('tradingDate') or r.get('TradingDate')) for r in rows):raise ProviderError('Invalid market-data schema')
 return rows

class ValidatedProvider:
 def __init__(self,provider):self.provider=provider;self.name=provider.name
 def __getattr__(self,name):
  method=getattr(self.provider,name)
  if name!='daily_stock_price':return method
  def call(*args,**kwargs):return validate_rows(method(*args,**kwargs))
  return call

def row_hash(row):return hashlib.sha256(json.dumps(row,sort_keys=True,separators=(',',':'),default=str).encode()).hexdigest()

def guarded_upsert(db,rows,asof,mode='fault_injection',writer=None):
 writer=writer or (lambda rows:db.upsert('daily_stock',rows))
 written=0
 for row in rows:
  old=db.query('SELECT * FROM daily_stock WHERE symbol=? AND trade_date=? AND source=?',(row['symbol'],row['trade_date'],row['source']))
  if row['trade_date']<=asof and len(old):
   existing=old.iloc[0].to_dict();business=[k for k in row if k not in ('collected_at','collection_mode')];clean=lambda v:None if isinstance(v,float) and math.isnan(v) else v;a={k:clean(existing.get(k)) for k in business};b={k:clean(row[k]) for k in business}
   if a!=b:write('data_change_log',dict(ts=now(),symbol=row['symbol'],trade_date=row['trade_date'],source=row['source'],change_type='blocked_locked_update',old_hash=row_hash(a),new_hash=row_hash(b),mode=mode))
   continue
  written+=writer([row])
 return written

def compare_prices(a,b,threshold=1.0):
 if a is None or b is None or not math.isfinite(a) or not math.isfinite(b) or a<=0 or b<=0:raise ValueError('Positive finite prices required')
 diff=abs(a-b)/a*1e4
 return dict(diff_bps=diff,within_threshold=diff<=threshold)


from screener.store.db import Database
from .evidence import ROOT
class LockedMarketDatabase(Database):
 """Production ingestion adapter: preserve existing pre-cutoff observations."""
 def upsert(self,table,rows):
  if table!='daily_stock':return super().upsert(table,rows)
  lock=json.loads((ROOT/'config/spec_v1_1.lock.json').read_text(encoding='utf-8'))
  return guarded_upsert(self,list(rows),lock['data']['asof'],mode='production',writer=lambda batch:super(LockedMarketDatabase,self).upsert('daily_stock',batch))
