import { BarChart3, CalendarDays, Check, Database, Layers, LockKeyhole, Scale, ShieldCheck, TriangleAlert } from 'lucide-react';
import type { RankRow } from '../api/schemas';
import { dateLabel, groups, num } from '../lib/format';
import { dailyReturn, foreignNetBillions, qualityWindow, type PriceObservation } from '../lib/stockQuality';

type Limits = { min_history: number; min_avg_val: number; max_zero_vol_20: number };
type Props = { prices: PriceObservation[]; row?: RankRow; limits?: Limits };
const signClass = (value: number | null) => value == null ? 'is-missing' : value > 0 ? 'is-positive' : value < 0 ? 'is-negative' : 'is-neutral';
const signed = (value: number | null, suffix = '') => value == null ? '—' : `${value > 0 ? '+' : ''}${num(value)}${suffix}`;

export default function StockBottomCards({ prices, row, limits }: Props) {
  const recent = prices.map((price, i) => ({ ...price, change: dailyReturn(price, prices[i - 1]), net: foreignNetBillions(price) })).slice(-5).reverse();
  const q = qualityWindow(prices);
  const history = typeof row?.hist_days === 'number' ? row.hist_days : null;
  const avg = row?.avg_value_20d ?? null;
  const groupCount = row ? groups.filter(g => row[`G_${g}`] != null).length : 0;
  const flagged = row?.flag_exrights_suspect == null ? null : Boolean(row.flag_exrights_suspect);
  const known = Boolean(row && limits && history != null && avg != null && flagged != null && q.sessions && !q.missingVolume && !q.missingRange);
  const problems: string[] = [];
  if (limits && avg != null && avg < limits.min_avg_val) problems.push('thanh khoản dưới ngưỡng');
  if (limits && history != null && history < limits.min_history) problems.push('chưa đủ lịch sử');
  if (q.zeroVolume) problems.push(`${q.zeroVolume} phiên khối lượng bằng 0`);
  if (q.locked) problems.push(`${q.locked} phiên giá cao nhất bằng thấp nhất`);
  if (flagged) problems.push('có cờ biến động giá nghi quyền');
  if (q.missingVolume || q.missingRange) problems.push('thiếu dữ liệu khối lượng hoặc biên giá');
  if (row && !row.eligible) problems.push('chưa đủ điều kiện xếp hạng');
  const verdict = problems.length ? 'review' : known ? 'pass' : 'unknown';
  const conclusion = verdict === 'pass'
    ? `Mã đáp ứng ngưỡng thanh khoản TB 20 phiên (≥ ${num(limits!.min_avg_val / 1e9)} tỷ/phiên) và lịch sử tối thiểu (≥ ${limits!.min_history} phiên). Không ghi nhận phiên khối lượng bằng 0 hoặc giá H = L trong ${q.sessions} phiên có dữ liệu gần nhất; không có cờ giá nghi quyền trong cửa sổ tính toán.`
    : verdict === 'review'
      ? `Cần lưu ý: ${problems.join('; ')}. Kiểm tra các điểm này trước khi sử dụng kết quả xếp hạng.`
      : 'Chưa đủ dữ liệu hoặc cấu hình kiểm định để kết luận. Các chỉ số chưa có dữ liệu được hiển thị bằng dấu —.';
  const tiles = [
    { icon: Database, value: num(prices.length, 0), label: 'Phiên có bản ghi', tone: 'blue', note: '' },
    { icon: CalendarDays, value: num(history, 0), label: 'Phiên lịch sử tới ngày chấm điểm', tone: 'blue', note: '' },
    { icon: Layers, value: groupCount ? `${groupCount}G` : '—', label: 'Nhóm yếu tố có dữ liệu', tone: 'violet', note: groupCount === 4 ? 'Đủ 4 nhóm' : groupCount ? `Có ${groupCount}/4 nhóm` : '' },
    { icon: BarChart3, value: q.sessions ? num(q.zeroVolume, 0) : '—', label: 'Phiên KL = 0', tone: q.zeroVolume ? 'orange' : 'blue', note: `${q.sessions} phiên có dữ liệu gần nhất` },
    { icon: LockKeyhole, value: q.sessions ? num(q.locked, 0) : '—', label: 'Phiên H = L', tone: 'orange', note: `Trong ${q.sessions} phiên gần nhất` },
    { icon: flagged === false ? Check : TriangleAlert, value: flagged == null ? '—' : flagged ? 'Có cờ' : 'Không cờ', label: 'Biến động giá nghi quyền', tone: flagged === false ? 'green' : 'orange', note: 'Cờ sàng lọc, chưa xác minh sự kiện' },
  ];
  return <div className="detail-bottom-grid redesigned-bottom">
    {prices.length > 0 && <section className="card recent-prices-card">
      <h2><span className="bottom-heading-icon"><Scale size={23} /></span>Giá 5 phiên gần nhất</h2>
      <div className="recent-price-scroll"><table className="recent-price-table">
        <thead><tr><th>Ngày</th><th>Mở</th><th>Cao</th><th>Thấp</th><th>Đóng</th><th>+/− %</th><th>Khối lượng<small>(nghìn CP)</small></th><th>NN ròng<small>(tỷ)</small></th></tr></thead>
        <tbody>{recent.map(price => <tr key={price.trade_date}>
          <td>{dateLabel(price.trade_date)}</td>
          {[price.open, price.high, price.low, price.close].map((value, i) => <td key={i}>{num(value == null ? null : value / 1000, 1)}</td>)}
          <td><span className={`data-value-pill ${signClass(price.change)}`}>{signed(price.change, '%')}</span></td>
          <td>{num(price.volume == null ? null : price.volume / 1000, 0)}</td>
          <td><span className={`data-value-pill ${signClass(price.net)}`}>{signed(price.net)}</span></td>
        </tr>)}</tbody>
      </table></div>
      <p className="recent-price-note">Giá nghìn VNĐ, chưa điều chỉnh quyền · Khối lượng khớp lệnh. % so với giá tham chiếu; dùng đóng cửa phiên trước khi thiếu tham chiếu.</p>
    </section>}
    {row && <section className="card stock-quality-card">
      <h2><span className="bottom-heading-icon plain"><Layers size={25} /></span>Chất lượng dữ liệu của mã</h2>
      <div className="quality-metric-grid">{tiles.map(({ icon: Icon, value, label, tone, note }) => <div className={`quality-metric tone-${tone}`} key={label}>
        <span className="quality-metric-icon"><Icon size={24} /></span>
        <div><strong>{value}</strong><span>{label}</span>{note && <small>{note}</small>}</div>
      </div>)}</div>
      <div className={`quality-verdict verdict-${verdict}`} role="status">
        <span className="quality-verdict-icon">{verdict === 'pass' ? <ShieldCheck size={25} /> : <TriangleAlert size={25} />}</span>
        <p><b>Kết luận kiểm định dữ liệu: </b>{conclusion}</p>
      </div>
    </section>}
  </div>;
}
