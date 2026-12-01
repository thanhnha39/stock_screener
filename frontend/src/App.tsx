import DataRefresh from './components/DataRefresh';
import { rankContext } from './lib/rankContext';
import {NavLink,Route,Routes,useSearchParams} from 'react-router-dom';
import {BarChart3,Search,ChartNoAxesCombined,ShieldCheck,Database,SlidersHorizontal} from 'lucide-react';
import RankingTab from './tabs/RankingTab';
import StockDetailTab from './tabs/StockDetailTab';
import MarketTab from './tabs/MarketTab';
import ValidationTab from './tabs/ValidationTab';
import DataSourcesTab from './tabs/DataSourcesTab';
import MethodologyTab from './tabs/MethodologyTab';
import {disclaimer} from './lib/format';
const nav=[['/','Xếp hạng',BarChart3],['/stock','Chi tiết mã',Search],['/market','Thị trường & cơ cấu',ChartNoAxesCombined],['/validation','Kiểm chứng',ShieldCheck],['/data','Dữ liệu & nguồn',Database],['/methodology','Phương pháp & hạn chế',SlidersHorizontal]] as const;
export default function App(){const [query]=useSearchParams();const selectedDate=query.get('date');return <div className="shell"><aside className="nav"><div className="brand"><span className="brand-icon"><ChartNoAxesCombined/></span><div><span style={{fontSize:"0.92rem",whiteSpace:"nowrap"}}>VN-QUANTSCREENER</span><small>Smart Ranking</small></div></div><nav>{nav.map(([url,label,Icon])=><NavLink key={url} to={url==='/'||url==='/stock' ? `${url}?${(() => {const p=rankContext(query);const symbol=query.get('symbol');if(symbol)p.set('symbol',symbol);return p.toString();})()}` : selectedDate ? `${url}?date=${encodeURIComponent(selectedDate)}` : url} end={url==='/'}><Icon size={18}/>{label}</NavLink>)}</nav><small className="nav-caption">Dữ liệu cuối phiên · Toàn thị trường</small></aside><main><DataRefresh/><Routes><Route path="/" element={<RankingTab/>}/><Route path="/stock" element={<StockDetailTab/>}/><Route path="/market" element={<MarketTab/>}/><Route path="/validation" element={<ValidationTab/>}/><Route path="/data" element={<DataSourcesTab/>}/><Route path="/methodology" element={<MethodologyTab/>}/></Routes><footer><ShieldCheck size={14}/>{disclaimer}</footer></main></div>}
