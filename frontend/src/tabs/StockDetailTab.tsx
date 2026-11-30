import { rankContext } from '../lib/rankContext';
import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Area,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { BarChart3, ChevronDown, Lightbulb, Layers, Scale, Search, Target, Trophy, X } from 'lucide-react';
import { useApi } from '../api/hooks';
import { detailSchema, rankSchema, methodologyDetailsSchema } from '../api/schemas';
import { movingAverage20 } from '../lib/stockInsights';
import StockExclusionCard from '../components/StockExclusionCard';
import StockBottomCards from '../components/StockBottomCards';
import { dateLabel, groupColors, groupLabels, groups, num } from '../lib/format';

const factorGroups = [
  {
    key: 'momentum',
    label: 'Động lượng',
    color: '#438cff',
    factors: [
      ['mom_20', 'Lợi suất 20 phiên'],
      ['sharpe_20', 'Sharpe 20 phiên'],
      ['rel_mom_20', 'Lợi suất tương đối 20 phiên'],
    ],
  },
  {
    key: 'liquidity',
    label: 'Thanh khoản',
    color: '#43c797',
    factors: [
      ['liq_value_20', 'GTGD trung bình 20 phiên'],
      ['vol_surge_20', 'Đột biến khối lượng'],
      ['amihud_20', 'Độ sâu thanh khoản (ít trượt giá)'],
    ],
  },
  {
    key: 'foreign',
    label: 'Dòng tiền NN',
    color: '#a681f3',
    factors: [
      ['fnet_5', 'Tỷ trọng ngoại ròng 5 phiên'],
      ['fnet_10', 'Tỷ trọng ngoại ròng 10 phiên'],
      ['fbuy_days_10', 'Tỷ lệ phiên ngoại mua ròng (cửa sổ 10 phiên)'],
    ],
  },
  {
    key: 'supply_demand',
    label: 'Cung–cầu',
    color: '#ff9c77',
    factors: [
      ['clv_5', 'Vị thế giá đóng cửa 5p (gần đỉnh phiên)'],
      ['bp_5', 'Áp lực mua chủ động 5p'],
    ],
  },
] as const;

const detailGroupColors = ['#438cff', '#43c797', '#a681f3', '#ff9c77'];

const explanations: Record<string, string> = {
  momentum: 'Đo sức mạnh tăng giá và hiệu quả lợi suất của mã trong các phiên gần đây.',
  liquidity: 'Đo quy mô giao dịch, mức tăng khối lượng và mức tác động giá ước tính.',
  foreign: 'Đo cường độ và tính liên tục của dòng tiền mua ròng nước ngoài.',
  supply_demand: 'Ước tính cân bằng cung cầu từ giá mở, cao, thấp và đóng cửa.',
  amihud_20: 'Thước đo gián tiếp từ biến động giá và giá trị giao dịch, đã đổi chiều để điểm cao là tốt; không đo trực tiếp độ sâu sổ lệnh hay trượt giá.',
  clv_5: 'Vị trí giá đóng cửa trong biên độ cao–thấp, trung bình 5 phiên; cao hơn cho thấy đóng cửa gần đỉnh phiên.',
  bp_5: 'Ước tính áp lực mua từ OHLC trong 5 phiên; không phải số liệu phân loại lệnh mua chủ động thực tế.',
};
function Help({ text }: { text: string }) {
  return <span className="factor-help" tabIndex={0} aria-label={text}>?<span role="tooltip">{text}</span></span>;
}

export default function StockDetailTab() {
  const [params, setParams] = useSearchParams();
  const selectedDate = params.get('date');
  const dateSuffix = selectedDate ? '&date=' + encodeURIComponent(selectedDate) : '';
  const rank = useApi('/rank?top=2000&include_excluded=true&' + rankContext(params).toString(), rankSchema);
  const methodology = useApi('/methodology/details', methodologyDetailsSchema);
  const symbol = params.get('symbol') || rank.data?.data.find((item) => item.rank != null)?.symbol || '';
  const [input, setInput] = useState(params.get('symbol') || '');
  const [window, setWindow] = useState(60);
  const [comparison, setComparison] = useState<string[]>([]);
  const detail = useApi(symbol ? `/stock/${encodeURIComponent(symbol)}?days=1000${dateSuffix}` : null, detailSchema);
  const row = rank.data?.data.find((item) => item.symbol === symbol);
  const prices = detail.data?.prices ?? [];
  const latest = prices.at(-1);
  const averages = movingAverage20(prices);
  const shown = prices.map((price, index) => ({
    ma20: averages[index] == null ? null : averages[index]! / 1000,
    ...price,
    price: price.close == null ? null : price.close / 1000,
    vol: price.volume == null ? null : price.volume / 1e6,
  })).slice(-window);
  const foreign = prices.slice(-10).map((price) => ({
    ...price,
    net: price.f_missing || price.f_net_val == null ? null : price.f_net_val / 1e9,
  }));
  const numberValue = (key: string) => {
    const value = row?.[key];
    return typeof value === 'number' ? value : null;
  };
  const availableFactorGroups = factorGroups.map((group) => ({
    ...group,
    factors: group.factors
      .map(([key, label]) => {
        const value = numberValue(key);
        const z = numberValue(`z_${key}`);
        const averageValue = key === 'liq_value_20' ? numberValue('avg_value_20d') : null;
        const distribution = rank.data?.data
          .map((item) => item[`z_${key}`])
          .filter((item): item is number => typeof item === 'number' && Number.isFinite(item)) ?? [];
        const below = z == null ? 0 : distribution.filter((item) => item < z).length;
        const equal = z == null ? 0 : distribution.filter((item) => item === z).length;
        const percentile = z == null || !distribution.length ? null : (below + equal / 2) / distribution.length * 100;
        return { key, label, value, z, averageValue, percentile };
      })
,
  }));
  const availableGroups = groups
    .map((group, index) => ({ group, index, value: numberValue(`G_${group}`) }))
    .filter((item) => item.value != null);
  const hasForeignData = foreign.some((price) => price.net != null);
  const quality = prices.slice(-20);
  const locked = quality.filter((price) => price.high != null && price.low != null && price.high === price.low).length;
  const change = latest?.close != null && latest.ref_price != null && latest.ref_price !== 0
    ? ((latest.close / latest.ref_price) - 1) * 100
    : null;
  const changeAmount = latest?.close != null && latest.ref_price != null
    ? (latest.close - latest.ref_price) / 1000
    : null;

  function choose(value: string) {
    const normalized = value.toUpperCase().trim();
    const next = new URLSearchParams(params);
    if (normalized) next.set('symbol', normalized); else next.delete('symbol');
    setParams(next);
    setInput(normalized);
  }

  return (
    <div className="stock-page">
      <header className="stock-header">
        <h1>Chi tiết mã</h1>
        <p>Phân tích chi tiết và giải thích thứ hạng của từng mã cổ phiếu</p>
      </header>
      <section className="card stock-toolbar">
        <form onSubmit={(event) => { event.preventDefault(); choose(input); }}>
          <Search size={17} />
          <input
            aria-label="Mã cổ phiếu"
            list="stock-symbols"
            value={input}
            placeholder={symbol || 'Nhập mã'}
            onChange={(event) => setInput(event.target.value.toUpperCase())}
          />
          {input && (
            <button type="button" aria-label="Xóa mã đang nhập" onClick={() => setInput('')}>
              <X size={15} />
            </button>
          )}
          <button type="submit">Xem</button>
          <datalist id="stock-symbols">{rank.data?.data.map((item) => <option key={item.symbol} value={item.symbol} />)}</datalist>
        </form>
        {row?.exchange && <span className="stock-exchange">{row.exchange}<ChevronDown size={14} /></span>}
        {row?.rank != null && (
          <div className="stock-rank">
            <Trophy size={20} />
            <span><small>Hạng</small><b>{num(row.rank, 0)}/{rank.data?.n}</b></span>
          </div>
        )}
        {row?.pct != null && (
          <div className="stock-percentile">
            <Target size={20} />
            <span><small>Phân vị</small><b>{num(row.pct, 0)}/100</b></span>
          </div>
        )}
        {row?.rank == null && row && <span className="rank-label">Không đủ điều kiện</span>}
        {row?.label != null && <span className="rank-label">{String(row.label)}</span>}
        <span className="stock-asof">Điểm: {dateLabel(rank.data?.date)} · Giá: {dateLabel(latest?.trade_date)}</span>
        <button
          className="compare-button"
          disabled={!row || comparison.includes(symbol) || comparison.length >= 3}
          onClick={() => setComparison([...comparison, symbol])}
        >
          <Scale size={15} />So sánh thêm mã ({comparison.length}/3)
        </button>
      </section>

      {(detail.error || rank.error) && (
        <div className="notice" role="alert">
          {detail.error || rank.error}
          <button onClick={() => { detail.refetch(); rank.refetch(); }}>Thử lại</button>
        </div>
      )}
      {detail.loading && <div className="skeleton" aria-label="Đang tải chi tiết mã" />}
      {!detail.loading && !detail.data && !detail.error && <div className="empty">Chọn mã để xem dữ liệu.</div>}

      {detail.data && (
        <>
        <div className="stock-grid">
          <div className="stock-column">
            <section className="card stock-price-card">
              <div className="section-heading">
                <h2><BarChart3 />Giá và khối lượng</h2>
                <div className="segments">
                  {[20, 60, 1000].map((period) => (
                    <button key={period} className={window === period ? 'active' : ''} onClick={() => setWindow(period)}>
                      {period === 1000 ? 'Toàn bộ' : `${period} phiên`}
                    </button>
                  ))}
                </div>
              </div>
              <div className="price-heading">
                {latest?.close != null && <strong className="detail-price">{num(latest.close / 1000)}</strong>}
                {change != null && (
                  <span className={`daily-change ${change >= 0 ? 'positive' : 'negative'}`}>
                    {change >= 0 ? '▲ ' : '▼ '}{num(change)}% ({changeAmount != null && changeAmount >= 0 ? '+' : ''}{num(changeAmount)})
                  </span>
                )}
              </div>
              <p className="price-context">
                {[
                  latest?.high != null ? `Cao: ${num(latest.high / 1000)}` : null,
                  latest?.low != null ? `Thấp: ${num(latest.low / 1000)}` : null,
                  latest?.value != null ? `GTGD: ${num(latest.value / 1e9)} tỷ` : null,
                ].filter(Boolean).join(' · ')}
              </p>
              <div className="stock-chart">
                <ResponsiveContainer width="100%" height="100%">
                  <ComposedChart data={shown}>
                    <CartesianGrid stroke="#e5ebf8" vertical={false} />
                    <XAxis
                      dataKey="trade_date"
                      tickFormatter={(date) => String(date).slice(5).split('-').reverse().join('/')}
                      tick={{ fontSize: 9 }}
                      minTickGap={25}
                    />
                    <YAxis yAxisId="price" domain={['auto', 'auto']} tick={{ fontSize: 10 }} width={45} />
                    <YAxis yAxisId="vol" orientation="right" tick={{ fontSize: 9 }} width={35} />
                    <Tooltip labelFormatter={(value) => dateLabel(String(value))} />
                    <Bar yAxisId="vol" dataKey="vol" name="KL (triệu)" fill="#a9d8c6" isAnimationActive={false} />
                    <Area
                      yAxisId="price"
                      dataKey="price"
                      name="Giá đóng cửa (nghìn VNĐ)"
                      type="monotone"
                      stroke="#2878ff"
                      strokeWidth={2}
                      fill="#7aaaff"
                      fillOpacity={0.14}
                      dot={false}
                      connectNulls={false}
                      isAnimationActive={false}
                    />
                    <Line yAxisId="price" dataKey="ma20" name="MA20 (nghìn VNĐ)" stroke="#f59a32" strokeWidth={2} strokeDasharray="6 4" dot={false} connectNulls={false} isAnimationActive={false} />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
              <div className="chart-legend">
                <span><i className="legend-price" />Giá đóng cửa</span>
                <span><i className="legend-ma20" />MA20 (20 phiên)</span>
                <span><i className="legend-volume" />Khối lượng</span>
                <small>Giá chưa điều chỉnh quyền · {shown.length} phiên có dữ liệu</small>
              </div>
            </section>

            {comparison.length > 0 && (
              <section className="card comparison-card">
                <h2><Scale />So sánh mã ({comparison.length}/3)</h2>
                <div className="table-scroll">
                  <table>
                    <thead>
                      <tr><th>Mã</th><th>Sàn</th><th>Hạng</th><th scope="col" className="factor-percentile-heading">Phân vị</th>{groupLabels.map((label) => <th key={label}>{label}</th>)}<th>GTGD TB (tỷ)</th><th /></tr>
                    </thead>
                    <tbody>
                      {comparison.map((item) => {
                        const compared = rank.data?.data.find((candidate) => candidate.symbol === item);
                        return (
                          <tr key={item}>
                            <td><button onClick={() => choose(item)}>{item}</button></td>
                            <td>{compared?.exchange ?? '—'}</td>
                            <td>{num(compared?.rank, 0)}</td>
                            <td>{num(compared?.pct, 0)}</td>
                            {groups.map((group) => <td key={group}>{num(compared?.[`G_${group}`] as number | null)}</td>)}
                            <td>{num(compared?.avg_value_20d == null ? null : compared.avg_value_20d / 1e9)}</td>
                            <td><button aria-label={`Bỏ ${item}`} onClick={() => setComparison(comparison.filter((value) => value !== item))}>×</button></td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </section>
            )}
          </div>

          <div className="stock-column">
            {row && (!row.eligible || Boolean(row.exclusion_reason)) && <StockExclusionCard row={row} prices={prices} limits={methodology.data?.universe} />}
            {row && Boolean(row.eligible) && availableGroups.length > 0 && (
              <section className="card stock-explanation-card">
                <h2><Lightbulb />Cơ sở xếp hạng?</h2>
                <div className="group-summary">
                  <div>
                    {availableGroups.map(({ group, index, value }) => (
                      <div className="detail-group" key={group}>
                        <span><i style={{ background: detailGroupColors[index] }} />{groupLabels[index]}</span>
                        <div><i style={{ background: detailGroupColors[index], width: `${Math.min(100, Math.abs(value!) / 3 * 100)}%` }} /></div>
                        <b>{num(value)}</b>
                      </div>
                    ))}
                  </div>
                  {row.composite != null && (
                    <div className="composite-box"><small>Điểm tổng (Σ w × z)</small><strong>{num(row.composite)}</strong></div>
                  )}
                </div>
                <ul className="stock-insight-list">
                  <li><strong>Đánh giá chung: </strong>{symbol}{row.rank != null ? <> đứng hạng <b>{num(row.rank, 0)}/{rank.data?.data.filter(item => item.rank != null).length}</b> (phân vị <b>{num(row.pct, 0)}/100</b>), thuộc <b>{typeof row.label === 'string' ? row.label : 'Chưa có phân nhóm'}</b>.</> : <> chưa được xếp hạng: {row.exclusion_reason || 'chưa đủ điều kiện dữ liệu'}.</>}</li>
                  <li><strong>Điểm sáng nổi bật: </strong>Hai nhóm có điểm cao nhất của mã là {availableGroups.slice().sort((a, b) => b.value! - a.value!).slice(0, 2).map(({index, value}) => `${groupLabels[index]} (Z = ${value! >= 0 ? '+' : ''}${num(value)})`).join(' và ')}{numberValue('avg_value_20d') != null ? `; GTGD trung bình ${num(numberValue('avg_value_20d')! / 1e9, 1)} tỷ/phiên.` : '; chưa có GTGD trung bình.'}</li>
                  <li><strong>Lưu ý kiểm soát: </strong>Chấm điểm {availableGroups.length}G ({availableGroups.length === 4 ? 'đủ 4 nhóm' : 'thiếu nhóm dữ liệu'}){numberValue('fbuy_days_10') != null ? `; khối ngoại mua ròng ${num(numberValue('fbuy_days_10')! * 100, 1)}% các phiên có dữ liệu trong cửa sổ 10 phiên` : '; thiếu số phiên ngoại mua ròng'}. Trong {quality.length} phiên gần nhất: {locked} phiên H = L; {quality.filter(p => p.volume === 0).length} phiên KL = 0. {row.flag_exrights_suspect == null ? 'Chưa có kết quả cờ biến động giá.' : Boolean(row.flag_exrights_suspect) ? 'Có cờ biến động giá nghi quyền, cần kiểm tra.' : 'Không có cờ biến động giá nghi quyền.'}{quality.some(p => p.high == null || p.low == null || p.volume == null) ? ' Một số bản ghi thiếu giá/khối lượng.' : ''}</li>
                </ul>
              </section>
            )}

            {hasForeignData && (
              <section className="card stock-flow-card">
                <h2><BarChart3 />Dòng tiền nước ngoài 10 phiên</h2>
                <small>Số phiên có dữ liệu: {foreign.filter((price) => price.net != null).length}/{foreign.length} · tỷ VNĐ</small>
                <div className="foreign-chart">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={foreign}>
                      <CartesianGrid stroke="#e5ebf8" vertical={false} />
                      <XAxis dataKey="trade_date" tickFormatter={(date) => String(date).slice(5).split('-').reverse().join('/')} tick={{ fontSize: 9 }} />
                      <YAxis tick={{ fontSize: 9 }} width={45} />
                      <Tooltip labelFormatter={(value) => dateLabel(String(value))} />
                      <ReferenceLine y={0} stroke="#c1cdeb" />
                      <Bar dataKey="net" name="Ngoại ròng (tỷ)" isAnimationActive={false}>
                        {foreign.map((price) => <Cell key={price.trade_date} fill={price.net != null && price.net >= 0 ? '#43c797' : '#f28c85'} />)}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
                <div className="missing-sessions">
                  {foreign.filter((price) => price.net == null).map((price) => (
                    <span key={price.trade_date}>▧ {dateLabel(price.trade_date)}: thiếu dữ liệu</span>
                  ))}
                </div>
              </section>
            )}

          </div>
        </div>
        {availableFactorGroups.length > 0 && (
          <section className="card factor-card">
            <div className="factor-title-row"><h2><Layers />Bảng 11 yếu tố</h2><div className="z-reference" aria-label="Chú thích Z-score">
              <small>Z-score <Help text="So với tập mã có dữ liệu chuẩn hóa trong phiên. Z ≥ 1 biểu thị cao hơn trung bình ít nhất một độ lệch chuẩn, không bảo đảm một phân vị cố định." /></small>
              <span className="z-weak" title="Yếu hơn trung bình thị trường">Z &lt; 0: Yếu hơn trung bình thị trường</span>
              <span className="z-fair" title="Khá (trên trung bình)">0 ≤ Z &lt; 1: Khá (trên trung bình)</span>
              <span className="z-strong" title="Rất mạnh (top đầu thị trường)">Z ≥ 1: Rất mạnh (top đầu thị trường)</span>
            </div></div>
            <div className="table-scroll">
              <table className="factor-table grouped-factor-table">
                <colgroup>
                  <col style={{ width: '13%' }} />
                  <col style={{ width: '32%' }} />
                  <col style={{ width: '14%' }} />
                  <col style={{ width: '7%' }} />
                  <col style={{ width: '18%' }} />
                  <col style={{ width: '16%' }} />
                </colgroup>
                <thead>
                  <tr>
                    <th scope="col">Nhóm</th>
                    <th scope="col">Yếu tố</th>
                    <th scope="col" className="factor-numeric">Giá trị</th>
                    <th scope="col" className="factor-numeric">z</th>
                    <th>Phân vị</th>
                    <th scope="col" className="factor-status-heading">Trạng thái</th>
                  </tr>
                </thead>
                <tbody>
                  {availableFactorGroups.map((group) => group.factors.map((factor, index) => {
                    const displayValue = factor.key === 'liq_value_20' && factor.averageValue != null
                      ? `${num(factor.averageValue / 1e9, 1)} tỷ`
                      : factor.value == null
                        ? '—'
                        : factor.key === 'mom_20' || factor.key === 'rel_mom_20' || factor.key === 'fnet_5' || factor.key === 'fnet_10'
                          ? `${factor.value > 0 ? '+' : ''}${num(factor.value * 100, 1)}%`
                          : factor.key === 'vol_surge_20'
                            ? `${Math.expm1(factor.value) >= 0 ? '+' : ''}${num(Math.expm1(factor.value) * 100, 1)}%`
                            : factor.key === 'fbuy_days_10'
                              ? `${num(factor.value * 100, 1)}% phiên hợp lệ`
                              : `${factor.value > 0 ? '+' : ''}${num(factor.value, factor.key === 'amihud_20' ? 3 : 2)}`;
                    const status = factor.value != null && factor.z != null
                      ? 'Hợp lệ'
                      : factor.value != null
                        ? 'Chưa chuẩn hóa'
                        : factor.z != null ? 'Có z-score' : 'Thiếu dữ liệu';
                    return (
                      <tr key={factor.key}>
                        {index === 0 && (
                          <th className={`factor-group-cell factor-group-${group.key}`} rowSpan={group.factors.length}>
                            <span style={{ color: group.color }}><BarChart3 size={18} />{group.label}<Help text={explanations[group.key]} /></span>
                            <b>({group.factors.length})</b>
                          </th>
                        )}
                        <td className="factor-name"><b>{factor.key}</b><span>– {factor.label} {explanations[factor.key] && <Help text={explanations[factor.key]} />}</span></td>
                        <td className={`factor-numeric ${factor.value == null ? '' : factor.value < 0 ? 'factor-negative' : 'factor-positive'}`}>{displayValue}</td>
                        <td className={`factor-numeric ${factor.z == null ? '' : factor.z < 0 ? 'factor-negative' : 'factor-positive'}`}>{num(factor.z)}</td>
                        <td>
                          {factor.percentile == null
                            ? '—'
                            : <span className="factor-percentile"><i><b style={{ width: `${factor.percentile}%` }} /></i>{num(factor.percentile, 0)}</span>}
                        </td>
                        <td className="factor-status-cell"><span className={`factor-status ${status === 'Hợp lệ' ? 'valid' : 'incomplete'}`}>{status}</span></td>
                      </tr>
                    );
                  }))}
                </tbody>
              </table>
            </div>
          </section>
        )}
        <StockBottomCards prices={prices} row={row} limits={methodology.data?.universe} />
        </>
      )}
    </div>
  );
}
