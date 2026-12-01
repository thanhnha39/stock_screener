import {useEffect,useState} from 'react';
import {get} from '../api/client';
import {healthSchema} from '../api/schemas';
import {refreshApiData} from '../api/hooks';
import {dateLabel,num} from '../lib/format';

export default function DataRefresh(){
 const [info,setInfo]=useState<{date:string|null;rows:number;total:number;pct:number}|null>(null);
 useEffect(()=>{
  const controller=new AbortController();let busy=false;let previous:string|undefined;
  const check=async()=>{
   if(busy||document.hidden)return;
   busy=true;
   try{
    const h=await get('/health',healthSchema,controller.signal);
    if(h.publication)setInfo({date:h.latest_trade_date,rows:h.publication.rows,total:h.publication.active_symbols,pct:h.publication.coverage_pct});
    const version=h.data_version??[h.latest_trade_date,h.latest_scored_date,h.last_collected_at].join('|');
    if(previous!==undefined&&previous!==version)refreshApiData();
    previous=version;
   }catch{/* Keep current data while Render restarts; retry next interval. */}
   finally{busy=false;}
  };
  void check();const timer=setInterval(()=>void check(),60000);
  const visible=()=>{if(!document.hidden)void check();};
  document.addEventListener('visibilitychange',visible);
  return()=>{controller.abort();clearInterval(timer);document.removeEventListener('visibilitychange',visible);};
 },[]);
 return info?<div className="score-date" role="status">Dữ liệu EOD {dateLabel(info.date)} · Có dữ liệu {num(info.rows,0)}/{num(info.total,0)} mã ({num(info.pct,1)}%) · Tự kiểm tra phiên bản mới mỗi phút.</div>:null;
}
