import { Info } from 'lucide-react';
import type { RankRow } from '../api/schemas';
import { dateLabel, num } from '../lib/format';
import type { PriceObservation } from '../lib/stockQuality';

type Props = { row: RankRow; prices: PriceObservation[]; limits?: { min_history: number; min_avg_val: number; max_zero_vol_20: number } };
export default function StockExclusionCard({ row, prices, limits }: Props) {
  const history = typeof row.hist_days === 'number' ? row.hist_days : null;
  const money = (value: number) => value < 1e9 ? `${num(value / 1e6, 2)} triệu đồng` : `${num(value / 1e9, 2)} tỷ đồng`;
  const reason = row.exclusion_reason;
  const reasons: Record<string, string> = {
    missing_row: 'Chưa có bản ghi giá và giao dịch cho ngày chấm điểm. Lịch sử cũ, nếu có, vẫn được hiển thị.',
    insufficient_history: `Lịch sử chưa đủ dài${history == null ? '' : `: có ${num(history, 0)} phiên`}${limits ? `, yêu cầu tối thiểu ${limits.min_history} phiên` : ''}.`,
    liquidity_below_threshold: `Thanh khoản dưới ngưỡng lọc: GTGD trung bình 20 phiên ${row.avg_value_20d == null ? 'chưa có dữ liệu' : `đạt ${money(row.avg_value_20d)}/phiên`}${limits ? `, yêu cầu tối thiểu ${money(limits.min_avg_val)}/phiên` : ''}.`,
    too_many_zero_volume_days: `Không đạt điều kiện khối lượng giao dịch trong cửa sổ 20 phiên${limits ? ` (cho phép tối đa ${limits.max_zero_vol_20} phiên khối lượng bằng 0)` : ''}. Cần kiểm tra thêm các phiên bằng 0 hoặc thiếu dữ liệu khối lượng.`,
    insufficient_factor_groups: 'Chưa đủ nhóm yếu tố hợp lệ để tổng hợp điểm. Một số yếu tố thiếu dữ liệu đầu vào hoặc chưa đủ điều kiện chuẩn hóa trong tập mã của phiên.',
  };
  const missingForeign = prices.slice(-10).filter(p => p.f_missing || p.f_net_val == null).length;
  return <section className="card stock-exclusion-card" aria-label="Chú thích nguyên nhân không được xếp hạng">
    <h2><Info />Chú thích: Mã chưa đủ điều kiện xếp hạng</h2>
    <span className="exclusion-badge">{row.symbol} · Không có điểm xếp hạng</span>
    <p className="exclusion-main"><strong>Nguyên nhân: </strong>{reasons[reason ?? ''] ?? 'Backend chưa cung cấp lý do chi tiết. Cần kiểm tra điều kiện đầu vào và kết quả tính điểm của phiên.'}</p>
    <dl className="exclusion-facts">
      <div><dt>Dữ liệu giá đang có</dt><dd>{prices.length ? `${prices.length} phiên · mới nhất ${dateLabel(prices.at(-1)?.trade_date)}` : 'Chưa có bản ghi giá để hiển thị'}</dd></div>
      <div><dt>Dòng tiền nước ngoài</dt><dd>{prices.length ? missingForeign ? `Thiếu ${missingForeign}/${Math.min(10, prices.length)} phiên gần nhất` : 'Có dữ liệu trong 10 phiên gần nhất' : 'Chưa có dữ liệu để kiểm tra'}</dd></div>
    </dl>
    <div className="exclusion-explainer"><strong>Vì sao có dấu —?</strong><p>Mã chưa đủ điều kiện nên không có điểm tổng, phân vị và thứ hạng. Các ô Z-score hoặc điểm nhóm chưa tính được hiển thị bằng dấu —; các giá trị gốc tính được vẫn giữ lại để tham khảo.</p><p>“Chưa chuẩn hóa” nghĩa là có giá trị yếu tố gốc nhưng chưa có Z-score. Đây là trạng thái điều kiện tính toán, không tự động đồng nghĩa dữ liệu bị lỗi.</p></div>
  </section>;
}
