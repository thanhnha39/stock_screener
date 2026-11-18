"""BUOC 1 - tham do SSI FastConnect API v3, ghi docs/api_probe_report.md.
Chay SAU KHI co khoa SSI de kiem tra lich su, truong nuoc ngoai va close_adj."""
import _common  # noqa
import time
from datetime import date, timedelta
from pathlib import Path
from screener.ingest.normalize import normalize_stock_row
from screener.providers.base import ProviderError
from screener.timeutil import now_vn

S = _common.get_settings()
chain = _common.build_chain(S)
ssi = chain.providers[0]
lines = [f"# Bien ban tham do API ({now_vn():%Y-%m-%d %H:%M})", "", f"- Nguon: {ssi.name} | api_version: {S.get('sources.ssi.api_version')} | base: {S.get('sources.ssi.base_url')}", ""]
today = date.today()
for sym in ["VCB", "FPT", "HUB"]:
    for years in (1, 2, 5):
        d_from = today - timedelta(days=365 * years)
        t = time.time()
        try:
            rows = ssi.daily_stock_price(sym, d_from, today)
            norm = [normalize_stock_row(r, "ssi", "probe", "") for r in rows]
            norm = [n for n in norm if n]
            first = min((n["trade_date"] for n in norm), default="-")
            f_ok = sum(1 for n in norm if not n["f_missing"]); adj = sum(1 for n in norm if n.get("close_adj"))
            lines.append(f"- {sym} lui {years} nam: {len(rows)} dong, ngay som nhat {first}, co du lieu NN {f_ok}/{len(norm)}, close_adj {adj}/{len(norm)}, {time.time()-t:.1f}s")
        except ProviderError as e:
            lines.append(f"- {sym} lui {years} nam: LOI {e}")
sample = ssi.daily_stock_price("VCB", today - timedelta(days=7), today)
lines += ["", "## Ten truong tra ve (1 dong mau)", "", "```", str(sorted(sample[0].keys())) if sample else "(rong)", "```"]
Path("docs").mkdir(exist_ok=True)
Path("docs/api_probe_report.md").write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))
