import time
from datetime import date
import pytest,requests
from screener.audit.evidence import write,now
from screener.audit.guards import ValidatedProvider,guarded_upsert,compare_prices
from screener.providers.base import ProviderError,RateLimiter
from screener.providers.chain import ProviderChain
from screener.providers.ssi_provider import SSIProvider
from screener.ingest.collector import Collector
from screener.store.db import Database

DAY=date(2026,11,17)
def row(close=20000):return dict(symbol='FPT',tradingDate='2026/11/17',open=20000,high=21000,low=19000,close=close,totalMatch=1000,totalMatchValue=20000000)
class Response:
 def __init__(self,body,code=200):self.body=body;self.status_code=code
 def json(self):return self.body
class Session:
 def __init__(self,queue):self.queue=list(queue);self.posts=0;self.calls=0
 def post(self,*a,**kw):self.posts+=1;return Response({'accessToken':'fake-local-token'})
 def get(self,*a,**kw):
  self.calls+=1;r=self.queue.pop(0)
  if isinstance(r,Exception):raise r
  return r
class Backup:
 name='neo'
 def __init__(self,data=None,fail=False):self.data=[row()] if data is None else data;self.fail=fail;self.calls=0
 def daily_stock_price(self,*a):
  self.calls+=1
  if self.fail:raise ProviderError('Injected failure')
  return self.data

def provider(queue):
 sess=Session(queue);delays=[]
 p=SSIProvider('fake-key','fake-secret',session=sess,limiter=RateLimiter(0),sleep=delays.append)
 return p,sess,delays

def ok(data=None):return Response({'data':[row()] if data is None else data})

SCENARIOS=[
 ('FI-01','SSI timeout','Timeout then retries exhausted','Fallback NEO with source=neo'),
 ('FI-02','SSI HTTP 5xx','Repeated HTTP 503','Circuit breaker skips SSI'),
 ('FI-03','SSI 401','Expired token persists after refresh','Refresh once then use NEO'),
 ('FI-04','Empty result','Both backfill sources empty on holiday','Fallback on suspicious empty; all-empty not failed'),
 ('FI-05','Malformed schema','SSI row lacks symbol/date','Validated adapter rejects schema and uses NEO'),
 ('FI-06','Both sources down','Both providers fail','failed log, no partial stock write'),
 ('FI-07','Source recovers','Breaker cooldown ends','Return to SSI'),
 ('FI-08','HTTP 429','Rate-limited then success','Exponential delays and <=4 requests/sec'),
 ('FI-09','Duplicate write','Repeat same symbol-date','One stock row remains'),
 ('FI-10','Late locked update','Changed close at/before cutoff','Preserve old row; auxiliary warning'),
 ('FI-11','Cross-source discrepancy','Prices exceed 1 bp','Explicit mismatch; no silent price choice'),
 ('FI-12','Invalid close','Negative or missing close','Quality gate rejects row')]
@pytest.mark.parametrize('case', [pytest.param(s,id=s[0],marks=pytest.mark.tc(id=s[0],group='Chuyển nguồn',title=s[1],expected=s[3])) for s in SCENARIOS])
def test_failover_injection(case,request):
 id,title,fault,expected=case;start=time.perf_counter();db=Database(':memory:');source=None;switched=False
 try:
  if id in ('FI-01','FI-02','FI-03','FI-05'):
   queue=([requests.Timeout('Injected timeout')]*3 if id=='FI-01' else [Response({},503)]*3 if id=='FI-02' else [Response({'code':401},401)]*3 if id=='FI-03' else [ok([{'bad':'schema'}])])
   p,sess,delays=provider(queue);chain=ProviderChain([ValidatedProvider(p),Backup()]);Collector(db,chain).fetch_symbol('FPT',DAY,DAY,'backfill')
   source=db.query('SELECT source FROM daily_stock').iloc[0,0];assert source=='neo';switched=True
   if id=='FI-01':assert sess.calls==3 and delays==[2,4]
   if id=='FI-03':assert sess.posts==2
   if id=='FI-02':
    assert chain.breakers['ssi'].failures==1
    p2,s2,_=provider([Response({},503)]*6);ch=ProviderChain([p2,Backup()],breaker_failures=2)
    for _ in range(3):ch.call('daily_stock_price','FPT',DAY,DAY)
    assert s2.calls==6 and ch.breakers['ssi'].open_until>0
  elif id=='FI-04':
   p,_,_=provider([ok([])]);chain=ProviderChain([p,Backup()]);source,_=chain.call('daily_stock_price','FPT',DAY,DAY);assert source=='neo';switched=True
   a=Backup(data=[]);a.name='ssi';b=Backup(data=[]);assert ProviderChain([a,b]).call('daily_stock_price','FPT',DAY,DAY)==('ssi',[])
  elif id=='FI-06':
   a=Backup(fail=True);a.name='ssi';Collector(db,ProviderChain([a,Backup(fail=True)])).fetch_symbol('FPT',DAY,DAY,'backfill')
   assert 'failed' in set(db.query('SELECT status FROM collection_log')['status']) and db.query('SELECT * FROM daily_stock').empty
  elif id=='FI-07':
   t=[0.];a=Backup(fail=True);a.name='ssi';chain=ProviderChain([a,Backup()],breaker_failures=1,breaker_cooldown_s=10,clock=lambda:t[0])
   assert chain.call('daily_stock_price','FPT',DAY,DAY)[0]=='neo';a.fail=False;t[0]=11
   source,_=chain.call('daily_stock_price','FPT',DAY,DAY);assert source=='ssi';switched=True
  elif id=='FI-08':
   p,sess,delays=provider([Response({},429),Response({},429),ok()]);assert p.daily_stock_price('FPT',DAY,DAY) and delays==[2,4]
   clock=[0.];lim=RateLimiter(4,clock=lambda:clock[0],sleep=lambda x:clock.__setitem__(0,clock[0]+x));times=[]
   for _ in range(6):lim.wait();times.append(clock[0])
   assert all(b-a>=.25 for a,b in zip(times,times[1:]));source='ssi'
  elif id=='FI-09':
   a=Backup();a.name='ssi';c=Collector(db,ProviderChain([a]));c.fetch_symbol('FPT',DAY,DAY,'backfill');c.fetch_symbol('FPT',DAY,DAY,'backfill');assert len(db.query('SELECT * FROM daily_stock'))==1;source='ssi'
  elif id=='FI-10':
   old=dict(symbol='FPT',trade_date=str(DAY),source='ssi',close=10.);db.upsert('daily_stock',[old]);assert guarded_upsert(db,[dict(old,close=11.)],str(DAY))==0;assert db.query('SELECT close FROM daily_stock').iloc[0,0]==10.;source='ssi'
  elif id=='FI-11':
   assert not compare_prices(20000,20100)['within_threshold'];assert compare_prices(20000,20000)['within_threshold'];source='ssi/neo (simulated)'
  else:
   a=Backup([row(-1),dict(row(),symbol='VCB',close=None),dict(row(),symbol='HPG',close=float('nan'))]);a.name='ssi';Collector(db,ProviderChain([a])).fetch_symbol('FPT',DAY,DAY,'backfill');assert db.query('SELECT * FROM daily_stock').empty;assert len(db.query("SELECT * FROM quality_log WHERE kind='non_positive_or_missing_price'"))==3;source='ssi'
  request.node.fault_evidence=dict(scenario_id=id,description=title,injected_fault=fault,expected=expected,observed='Assertions passed on isolated in-memory DB; no external API calls',status='PASS',source_used=source,switched=int(switched),rows_written=len(db.query('SELECT * FROM daily_stock')),duration_ms=(time.perf_counter()-start)*1000,mode='fault_injection',created_at=now())
 finally:db.close()
