import {dateLabel, num} from '../lib/format';

type IndexQuote = {index_id:string; trade_date:string; index_value:number|null; ratio_change:number|null};
const indices = [['VNINDEX','VN-INDEX'],['VN30','VN30'],['HNXINDEX','HNX-INDEX']] as const;

export default function MarketChips({data}:{data?:IndexQuote[]}) {
  return <div className="market-chips">{indices.map(([id,label])=>{
    const quote=data?.find(row=>row.index_id===id);
    const change=quote?.ratio_change;
    const direction=change==null?'unknown':change>0?'up':change<0?'down':'flat';
    return <span className="index-chip" key={id} title={`${label} · Phiên ${dateLabel(quote?.trade_date)}`}>
      <span className="index-name">{label}</span>
      <strong>{num(quote?.index_value)}</strong>
      <b className={`index-change ${direction}`}>{change==null?'—':`${change>0?'▲ +':change<0?'▼ ':'• '}${num(change)}%`}</b>
    </span>;
  })}</div>;
}
