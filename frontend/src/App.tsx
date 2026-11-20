import {NavLink,Route,Routes} from 'react-router-dom';
import {BarChart3,Search,ChartNoAxesCombined,ShieldCheck,Database,SlidersHorizontal} from 'lucide-react';
import RankingTab from './tabs/RankingTab';
import StockDetailTab from './tabs/StockDetailTab';
import MarketTab from './tabs/MarketTab';
import ValidationTab from './tabs/ValidationTab';
import DataSourcesTab from './tabs/DataSourcesTab';
import MethodologyTab from './tabs/MethodologyTab';
import {disclaimer} from './lib/format';
const nav=[['/','Xếp hạng',BarChart3],['/stock','Chi tiết mã',Search],['/market','Thị trường & cơ cấu',ChartNoAxesCombined],['/validation','Kiểm chứng',ShieldCheck],['/data','Dữ liệu & nguồn',Database],['/methodology','Phương pháp & hạn chế',SlidersHorizontal]] as const;
export default function App(){return <div className="shell"><aside className="nav"><div className="brand"><span className="brand-icon"><ChartNoAxesCombined/></span><div>StockScreener<small>Smart Ranking</small></div></div><nav>{nav.map(([url,label,Icon])=><NavLink key={url} to={url} end={url==='/'}><Icon size={18}/>{label}</NavLink>)}</nav><div className="nav-art" aria-hidden="true"><i/><i/><i/><i/></div><small className="nav-caption">Dữ liệu cuối phiên · Toàn thị trường</small></aside><main><Routes><Route path="/" element={<RankingTab/>}/><Route path="/stock" element={<StockDetailTab/>}/><Route path="/market" element={<MarketTab/>}/><Route path="/validation" element={<ValidationTab/>}/><Route path="/data" element={<DataSourcesTab/>}/><Route path="/methodology" element={<MethodologyTab/>}/></Routes><footer><ShieldCheck size={14}/>{disclaimer}</footer></main></div>}
