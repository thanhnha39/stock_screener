"""Additional branch coverage with fake transports and deterministic panels."""
import asyncio,json
import pandas as pd
import pytest,requests
from screener.providers.neo_provider import NEOProvider
from screener.providers.base import ProviderError,RateLimiter
from screener.providers.neo_market_stream import NEOMarketStream,NEOMarketStreamError
from screener.quality.checks import cross_source_diff,coverage
from screener.validation.ic import run_validation,attrition_stats,rank_stability,quantile_returns,top_fraction_return
from screener.factors.factors import compute_factors
from screener.simdata import make_sim_panel

class Resp:
 def __init__(self,body,code=200):self.body=body;self.status_code=code
 def raise_for_status(self):
  if self.status_code>=400:raise requests.HTTPError('fake http error')
 def json(self):return self.body
class Transport:
 def __init__(self,queue):self.queue=list(queue)
 def get(self,*a,**k):
  r=self.queue.pop(0)
  if isinstance(r,Exception):raise r
  return r

def neo(queue):
 delays=[];p=NEOProvider('https://fake.local','fake-token',session=Transport(queue),endpoints={k:'fake-read' for k in ('daily_prices','daily_index','index_components','stock_detail')},sleep=delays.append);p.limiter=RateLimiter(0);return p,delays

def test_neo_retry_and_all_read_methods():
 p,waits=neo([Resp({},429),Resp({},503),Resp({'data':[{'symbol':'FPT'}]}),Resp([{'symbol':'VCB'}]),Resp({'data':{'symbol':'FPT'}}),Resp([{'indexValue':100}])])
 from datetime import date
 d=date(2026,11,17)
 assert p.daily_stock_price('FPT',d,d)==[{'symbol':'FPT'}] and waits==[2,4]
 assert p.index_components('ALL')==['VCB'];assert p.securities_details('FPT')['symbol']=='FPT';assert p.daily_index('VNINDEX',d,d)
 p,_=neo([requests.Timeout('fake')]*3)
 with pytest.raises(ProviderError):p.daily_stock_price('FPT',d,d)

def test_market_stream_auth_subscription_and_failed_reconnect(monkeypatch):
 import screener.providers.neo_market_stream as m
 sent=[]
 class Socket:
  def __init__(self):self.messages=iter([json.dumps({'type':'auth','status':'success'}),json.dumps({'price':1})])
  async def send(self,text):sent.append(json.loads(text))
  async def recv(self):return next(self.messages)
 class Context:
  async def __aenter__(self):return Socket()
  async def __aexit__(self,*a):pass
 monkeypatch.setattr(m.websockets,'connect',lambda *a,**k:Context())
 async def collect():return [r async for r in NEOMarketStream('https://fake.local','fake').listen({'type':'sub','channel':'stockInfo'},max_messages=2)]
 assert len(asyncio.run(collect()))==2 and sent[1]['type']=='sub'
 assert NEOMarketStream.decode(b'{}').payload=={}
 assert NEOMarketStream._websocket_url('http://fake.local')=='ws://fake.local'
 assert NEOMarketStream.load_subscribe_messages('')==[]
 with pytest.raises(ValueError):NEOMarketStream.load_subscribe_messages('[1]')
 class Broken:
  async def __aenter__(self):raise OSError('fake unavailable')
  async def __aexit__(self,*a):pass
 monkeypatch.setattr(m.websockets,'connect',lambda *a,**k:Broken())
 async def no_sleep(*a):pass
 monkeypatch.setattr(m.asyncio,'sleep',no_sleep)
 async def fail():return [r async for r in NEOMarketStream('wss://fake.local','fake',reconnect_attempts=1).listen(max_messages=1)]
 with pytest.raises(NEOMarketStreamError):asyncio.run(fail())

def test_quality_crosscheck_and_coverage():
 df=pd.DataFrame([dict(symbol='FPT',trade_date='2026-11-17',source='ssi',close=20000),dict(symbol='FPT',trade_date='2026-11-17',source='neo',close=20010)])
 assert cross_source_diff(df).iloc[0]['diff_bps']==5
 assert coverage(df,['2026-11-17','2026-11-18']).iloc[0]['n_days']==1

def test_validation_supplementary_paths_on_synthetic_panel():
 p,idx=make_sim_panel(n_symbols=25,n_days=110,seed=19,planted_alpha=.003)
 wide=compute_factors(p,idx,{})
 result=run_validation(wide,p,dict(min_avg_value_20d=1,min_history_days=30),dict(horizons=[1,5],min_names_per_day=10,quantiles=5))
 assert len(result['summary'])==2 and not result['sensitivity'].empty
 scores=pd.DataFrame([dict(symbol='FPT',trade_date='2026-11-17',score=1.,exchange='HNX',rank=1)])
 fwd=pd.DataFrame([dict(symbol='FPT',trade_date='2026-11-17',fwd_5=float('nan'),attrition_5=1)])
 assert attrition_stats(scores,fwd,5)['attrition_count']==1
 q=quantile_returns(scores,fwd,5,q=1,min_names=1,attrition_worst_case=True,penalty_by_exchange={'HNX':-.1});assert q['mean_fwd'].iloc[0]==-.1
 assert top_fraction_return(scores,fwd,5,attrition_worst_case=True)['mean_fwd'].iloc[0]==-.07
 assert quantile_returns(scores,fwd,5).empty
