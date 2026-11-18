"""Chuan hoa cat ngang (cross-section) -> diem nhom -> diem tong co trong so -> xep hang -> giai thich xac dinh (mau cau, khong dung LLM)."""
from __future__ import annotations
import numpy as np
import pandas as pd
from ..factors.factors import FACTOR_META, GROUPS, GROUP_VI

DEFAULT_WEIGHTS = {g: 0.25 for g in GROUPS}


def winsorize(s: pd.Series, lo: float = 0.01, hi: float = 0.99) -> pd.Series:
    v = s.dropna()
    if len(v) < 5:
        return s
    a, b = v.quantile(lo), v.quantile(hi)
    return s.clip(a, b)


def zscore(s: pd.Series) -> pd.Series:
    sd = s.std(ddof=0)
    if not np.isfinite(sd) or sd == 0:
        return s * 0.0
    return (s - s.mean()) / sd


def _explain(sym, rank, n, row, gscores, contrib, missing) -> str:
    avail = {g: v for g, v in gscores.items() if pd.notna(v)}
    top = sorted(avail, key=lambda g: contrib[g], reverse=True)[:2]
    weak = min(avail, key=lambda g: avail[g]) if avail else None
    parts = [f"{sym} hạng {rank}/{n}: mạnh ở " + " và ".join(f"{GROUP_VI[g]} ({avail[g]:+.2f})" for g in top)]
    if weak and weak not in top:
        parts.append(f"yếu ở {GROUP_VI[weak]} ({avail[weak]:+.2f})")
    if pd.notna(row.get("mom_60")):
        parts.append(f"lợi suất 60 phiên {row['mom_60']*100:+.1f}%")
    if pd.notna(row.get("avg_value_20d")):
        parts.append(f"GTGD TB 20 phiên {row['avg_value_20d']/1e9:,.1f} tỷ")
    txt = "; ".join(parts) + "."
    if missing:
        txt += " Thiếu dữ liệu nhóm " + ", ".join(GROUP_VI[g] for g in missing) + " (đã chia lại trọng số)."
    return txt


def score_date(wide_day: pd.DataFrame, cfg: dict | None = None, weights: dict | None = None,
               min_value: float | None = None, min_history: int | None = None) -> pd.DataFrame:
    """wide_day: cac dong cua MOT ngay (tu compute_factors). Tra moi ma 1 dong, ke ca ma bi loai (rank=NaN + ly do)."""
    cfg = cfg or {}
    w = {g: float((weights or cfg.get("weights") or DEFAULT_WEIGHTS).get(g, 0)) for g in GROUPS}
    lo, hi = cfg.get("winsor", [0.01, 0.99])
    min_groups = int(cfg.get("min_groups", 2))
    min_value = float(cfg.get("min_avg_value_20d", 0) if min_value is None else min_value)     # ep kieu: YAML '5e9' la chuoi
    min_history = int(cfg.get("min_history_days", 60) if min_history is None else min_history)
    df = wide_day.set_index("symbol").copy()
    reason = pd.Series("", index=df.index)
    reason[df["hist_days"] < min_history] = "không đủ lịch sử"
    reason[(reason == "") & (df["avg_value_20d"].fillna(0) < min_value)] = "thanh khoản dưới ngưỡng"
    ok = reason == ""
    z = pd.DataFrame(index=df.index)
    for f, meta in FACTOR_META.items():       # z chi tinh tren tap du dieu kien -> ma bi loai khong lam meo cross-section
        col = pd.Series(np.nan, index=df.index)
        col[ok] = zscore(winsorize(df.loc[ok, f], lo, hi))
        z[f] = col * meta["sign"]
    gs = pd.DataFrame({g: z[[f for f, m in FACTOR_META.items() if m["group"] == g]].mean(axis=1, skipna=True) for g in GROUPS})
    n_groups = gs.notna().sum(axis=1)
    reason[ok & (n_groups < min_groups)] = "thiếu dữ liệu nhóm yếu tố"
    ok = reason == ""
    wmat = pd.DataFrame({g: np.where(gs[g].notna(), w[g], 0.0) for g in GROUPS}, index=df.index)
    wsum = wmat.sum(axis=1).replace(0, np.nan)
    contrib = (gs.fillna(0) * wmat).div(wsum, axis=0)
    total = contrib.sum(axis=1).where(ok)
    rank = total.rank(ascending=False, method="first")
    n_ok = int(ok.sum())
    out = pd.DataFrame({"symbol": df.index, "trade_date": df["trade_date"].values, "rank": rank.values, "score": total.values,
                        **{f"s_{g}": gs[g].values for g in GROUPS}, **{f"c_{g}": contrib[g].values for g in GROUPS},
                        "n_groups": n_groups.values, "excluded_reason": reason.values})
    expl = []
    for sym in df.index:
        if not ok[sym]:
            expl.append(f"{sym} bị loại: {reason[sym]}.")
            continue
        missing = [g for g in GROUPS if pd.isna(gs.loc[sym, g]) and w[g] > 0]
        expl.append(_explain(sym, int(rank[sym]), n_ok, df.loc[sym], gs.loc[sym].to_dict(), contrib.loc[sym].to_dict(), missing))
    out["explanation"] = expl
    return out.sort_values(["rank", "symbol"], na_position="last").reset_index(drop=True)


def score_all(wide: pd.DataFrame, cfg: dict | None = None, weights: dict | None = None, dates=None) -> pd.DataFrame:
    dates = sorted(wide["trade_date"].unique()) if dates is None else dates
    parts = [score_date(wide[wide["trade_date"] == d], cfg, weights) for d in dates]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
