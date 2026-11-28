"""Descriptive cross-sectional statistics; no changes to scoring or locked inputs."""
import math
from collections import Counter
from statistics import median


def numeric(value):
    return isinstance(value, (float, int)) and math.isfinite(value)


def summarize(rows, previous=None):
    eligible = [r for r in rows if r.get("eligible") and numeric(r.get("composite")) and numeric(r.get("rank"))]
    top = [r for r in eligible if numeric(r.get("pct")) and r["pct"] >= 80]
    total, n, nt = len(rows), len(eligible), len(top)
    pct = lambda a, b: 100 * a / b if b else 0
    def med(key):
        values = [r[key] for r in eligible if numeric(r.get(key))]
        return median(values) if values else None
    def mode(r):
        count = sum(numeric(r.get("G_" + g)) for g in ("momentum", "liquidity", "foreign", "supply_demand"))
        return "4G" if count == 4 else "3G" if count == 3 else "Khác"
    def compare(labels, key):
        return [dict(label=label, all_count=sum(key(r) == label for r in eligible), top_count=sum(key(r) == label for r in top),
                     all_pct=pct(sum(key(r) == label for r in eligible), n), top_pct=pct(sum(key(r) == label for r in top), nt)) for label in labels]
    exchanges = ["HOSE", "HNX", "UPCOM"]
    if any(r.get("exchange") not in exchanges for r in eligible):
        exchanges.append("Khác")
    exchange = compare(exchanges, lambda r: r.get("exchange") if r.get("exchange") in exchanges else "Khác")
    def bucket(r):
        v = r.get("avg_value_20d")
        return "Chưa rõ / dưới ngưỡng" if not numeric(v) or v < 5e9 else "5–20 tỷ/phiên" if v <= 20e9 else "20–100 tỷ/phiên" if v <= 100e9 else "> 100 tỷ/phiên"
    buckets = ["5–20 tỷ/phiên", "20–100 tỷ/phiên", "> 100 tỷ/phiên"]
    if any(bucket(r) not in buckets for r in eligible): buckets.append("Chưa rõ / dưới ngưỡng")
    values = [r["composite"] for r in eligible]
    lo = min(-2, math.floor(min(values) * 4) / 4) if values else -2
    hi = max(2.5, math.ceil(max(values) * 4) / 4) if values else 2.5
    # Numeric x-axis allows reference lines at the actual cutoff rather than a rounded bin.
    bins = max(1, round((hi - lo) * 4) + 1)
    histogram = [dict(x=round(lo + i * .25 + .125, 4), lower=round(lo + i * .25, 4), upper=round(lo + (i+1) * .25, 4), count=0) for i in range(bins)]
    for value in values:
        histogram[min(bins-1, max(0, math.floor((value-lo)/.25)))]["count"] += 1
    def cutoff(p):
        scores = [r["composite"] for r in eligible if numeric(r.get("pct")) and r["pct"] >= p]
        return min(scores) if scores else None
    sectors = sorted({r.get("sector") for r in eligible if isinstance(r.get("sector"), str) and r["sector"].strip()})
    sector_summary = []
    for sector in sectors:
        members = [r for r in eligible if r.get("sector") == sector]
        sector_summary.append(dict(label=sector, mean_z=sum(r["composite"] for r in members)/len(members), count=len(members), top_count=sum(r in top for r in members)))
    sector_summary.sort(key=lambda r: r["mean_z"], reverse=True)
    excluded = [r for r in rows if r not in eligible]
    reasons = Counter(r.get("exclusion_reason") or "unknown" for r in excluded)
    coverage = [dict(label=m, count=sum(mode(r)==m for r in eligible), pct=pct(sum(mode(r)==m for r in eligible),total)) for m in ("4G","3G","Khác")]
    coverage.append(dict(label="Bị loại",count=len(excluded),pct=pct(len(excluded),total)))
    previous_n = sum(bool(r.get("eligible")) and numeric(r.get("rank")) and numeric(r.get("composite")) for r in previous) if previous is not None else None
    top_large = sum(numeric(r.get("avg_value_20d")) and r["avg_value_20d"] > 50e9 for r in top)
    all_large = sum(numeric(r.get("avg_value_20d")) and r["avg_value_20d"] > 50e9 for r in eligible)
    foreign_known = [r for r in top if numeric(r.get("fnet_10"))]
    foreign_buy = sum(r["fnet_10"] > 0 for r in foreign_known)
    locked = sum(numeric(r.get("n_locked_20")) and r["n_locked_20"] > 0 for r in top)
    exrights = sum(bool(r.get("flag_exrights_suspect")) for r in top)
    warning = sum((numeric(r.get("n_locked_20")) and r["n_locked_20"] > 0) or bool(r.get("flag_exrights_suspect")) for r in top)
    briefing = []
    if top:
        lead = max(exchange, key=lambda r:r["top_count"])
        delta = lead["top_pct"] - lead["all_pct"]
        briefing.append(f"Độ phủ & sàn dẫn dắt: {lead['label']} chiếm {lead['top_pct']:.1f}% Top 20%, chênh {delta:+.1f} điểm % so với toàn tập Eₜ ({lead['all_pct']:.1f}%). Đây là cơ cấu mẫu, chưa đủ để kết luận thiên lệch mô hình.")
        briefing.append(f"Quy mô & dòng tiền: {pct(top_large,nt):.1f}% Top 20% có thanh khoản > 50 tỷ/phiên (toàn Eₜ: {pct(all_large,n):.1f}%); {foreign_buy}/{nt} mã mua ròng ngoại 10 phiên ({pct(foreign_buy,nt):.1f}% Top 20%; có dữ liệu {len(foreign_known)}/{nt} mã).")
        briefing.append(f"Kiểm soát chất lượng: {warning}/{nt} mã Top 20% có ít nhất một cờ; {locked} mã có phiên H = L, {exrights} mã nghi quyền (có thể trùng nhau). H = L không khẳng định khóa trần/sàn; cờ nghi quyền cần xác minh.")
    else:
        briefing = ["Chưa có mã Top 20% trong phiên để nhận định cơ cấu sàn.", "Chưa đủ dữ liệu Top 20% để so sánh quy mô và dòng tiền.", "Chưa có tập Top 20% để thống kê cờ chất lượng."]
    return dict(total=total, eligible=n, eligible_pct=pct(n,total), top_count=nt, previous_eligible=previous_n,
                eligible_change_pct=(100*(n-previous_n)/previous_n if previous_n else None),
                four_g=sum(mode(r)=="4G" for r in eligible), three_g=sum(mode(r)=="3G" for r in eligible),
                median_z=med("composite"), median_liquidity=med("avg_value_20d"), coverage=coverage,
                exchange_counts=[dict(label=e,count=sum(r.get("exchange")==e for r in rows)) for e in exchanges],
                exclusion_breakdown=[dict(reason=k,count=v,pct=pct(v,len(excluded))) for k,v in reasons.most_common()],
                histogram=histogram, cutoff_80=cutoff(80), cutoff_90=cutoff(90), exchange_comparison=exchange,
                liquidity_bucket_comparison=compare(buckets,bucket), sector_summary=sector_summary,
                regime_comparison=compare(["4G","3G","Khác"],mode), briefing=briefing, data=eligible)
