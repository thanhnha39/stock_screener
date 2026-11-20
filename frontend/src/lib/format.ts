export const num = (v: number | null | undefined, digits=2) => v == null || !Number.isFinite(v) ? '—' : new Intl.NumberFormat('vi-VN',{maximumFractionDigits:digits}).format(v);
export const dateLabel = (v?: string | null) => v ? new Date(v.length===10?v+'T00:00:00+07:00':v).toLocaleDateString('vi-VN',{timeZone:'Asia/Ho_Chi_Minh'}) : '—';
export const disclaimer='Công cụ phân tích định lượng phục vụ mục đích nghiên cứu học thuật, không cấu thành khuyến nghị mua hoặc bán chứng khoán.';
export const groups = ['momentum','liquidity','foreign','supply_demand'] as const;
export const groupLabels = ['Động lượng','Thanh khoản','Dòng tiền nước ngoài','Cung–cầu'];
export const groupColors = ['#1F6FEB','#22B8CF','#5CC96B','#F4A340'];
export function csvCell(value: unknown) { const s=String(value??''); return '"'+(/^[=+@\-]/.test(s)?"'":'')+s.replaceAll('"','""')+'"'; }
