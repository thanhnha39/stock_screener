import sys,json
from datetime import date
from pathlib import Path
sys.path.insert(0,str(Path('scripts').resolve()))
import _common
s=_common.get_settings();p=_common.build_chain(s).providers[0]
checks=[('summary_range','securitiesSummary',{'symbol':'FPT','from':'2026/11/13','to':'2026/11/25'}),('summary_24','securitiesSummary',{'symbol':'FPT','from':'2026/11/24','to':'2026/11/24'}),('summary_25','securitiesSummary',{'symbol':'FPT','from':'2026/11/25','to':'2026/11/25'}),('summary_iso25','securitiesSummary',{'symbol':'FPT','from':'2026-11-25','to':'2026-11-25'}),('ohlc25','ohlc',{'symbol':'FPT','from':'2026/11/24 00:00:00','to':'2026/11/25 23:59:59','timeFrame':'1d'})]
for name,endpoint,params in checks:
 try:
  body=p._get(endpoint,{**params,'pageIndex':1,'pageSize':100});rows=body if isinstance(body,list) else body.get('data',[])
  dates=[str(r.get('tradingDate') or r.get('date') or r.get('time') or r.get('timestamp')) for r in rows]
  meta={k:v for k,v in body.items() if k!='data'} if isinstance(body,dict) else {}
  print(json.dumps({'check':name,'count':len(rows),'dates':dates[:12],'meta':meta,'fields':list(rows[0]) if rows else []}))
 except Exception as e: print(json.dumps({'check':name,'error':type(e).__name__,'detail':str(e)[:150]}))
