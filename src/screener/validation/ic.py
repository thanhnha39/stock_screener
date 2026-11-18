"""Kiem chung: IC (Spearman) giua diem tai ngay t va loi suat tuong lai; chia nhom phan vi; do on dinh; do nhay trong so."""
from __future__ import annotations
import numpy as np
import pandas as pd
from scipy import stats
from ..scoring.scoring import score_all
from ..factors.factors import GROUPS


def add_forward_returns(panel: pd.DataFrame, horizons) -> pd.DataFrame:
    parts = []
    for sym, g in panel.groupby("symbol", sort=False):
        g = g.sort_values("trade_date")
        px = g["close_adj"].where(g["close_adj"] > 0, g["close"])
        d = pd.DataFrame({"symbol": sym, "trade_date": g["trade_date"].values})
        for h in horizons:
            target = px.shift(-h)
            d[f"fwd_{h}"] = (target / px - 1).values       # CHI dung de danh gia, khong bao gio dung de tinh yeu to
            d[f"attrition_{h}"] = target.isna().astype(int).values
        parts.append(d)
    return pd.concat(parts, ignore_index=True)


def daily_ic(scores: pd.DataFrame, fwd: pd.DataFrame, h: int, min_names: int = 20) -> pd.DataFrame:
    m = scores.dropna(subset=["score"]).merge(fwd[["symbol", "trade_date", f"fwd_{h}"]], on=["symbol", "trade_date"]).dropna(subset=[f"fwd_{h}"])
    rows = []
    for d, g in m.groupby("trade_date"):
        if len(g) >= min_names:
            rows.append(dict(trade_date=d, horizon=h, ic=g["score"].corr(g[f"fwd_{h}"], method="spearman"), n=len(g)))
    return pd.DataFrame(rows, columns=["trade_date", "horizon", "ic", "n"])


def attrition_stats(scores: pd.DataFrame, fwd: pd.DataFrame, h: int) -> dict:
    """Report symbols unavailable at t+1+h instead of silently dropping them."""
    m = scores.dropna(subset=["score"]).merge(
        fwd[["symbol", "trade_date", f"attrition_{h}"]], on=["symbol", "trade_date"], how="left"
    )
    flag = m[f"attrition_{h}"].fillna(1).astype(bool)
    n = len(m)
    return {"attrition_count": int(flag.sum()), "attrition_rate_pct": float(flag.mean() * 100) if n else float("nan")}


def newey_west_t(x: np.ndarray, lag: int) -> float:
    """t-stat co hieu chinh tu tuong quan chuoi (IC cac ngay lien tiep chong lan khi h>1)."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 3:
        return float("nan")
    mu, e = x.mean(), x - x.mean()
    var = (e @ e) / n
    for l in range(1, min(lag, n - 1) + 1):
        var += 2 * (1 - l / (lag + 1)) * (e[l:] @ e[:-l]) / n
    se = np.sqrt(max(var, 1e-18) / n)
    return float(mu / se)


def summarize_ic(ic: pd.DataFrame, h: int) -> dict:
    x = ic["ic"].dropna().to_numpy()
    if len(x) == 0:
        return dict(horizon=h, n_days=0)
    non_overlap = x[::max(int(h), 1)]
    t_non = float(stats.ttest_1samp(non_overlap, 0.0, nan_policy="omit").statistic) if len(non_overlap) >= 2 else float("nan")
    p_non = float(stats.ttest_1samp(non_overlap, 0.0, nan_policy="omit").pvalue) if len(non_overlap) >= 2 else float("nan")
    return dict(horizon=h, n_days=int(len(x)), mean_ic=float(x.mean()), std_ic=float(x.std(ddof=1)) if len(x) > 1 else float("nan"),
                t_naive=float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 1 and x.std(ddof=1) > 0 else float("nan"),
                t_newey_west=newey_west_t(x, max(h - 1, 1)), hit_rate=float((x > 0).mean()),
                non_overlapping_n=int(len(non_overlap)), non_overlapping_t=t_non,
                non_overlapping_p=p_non, non_overlapping_is_primary=True)


def quantile_returns(scores: pd.DataFrame, fwd: pd.DataFrame, h: int, q: int = 5, min_names: int = 20,
                     attrition_worst_case: bool = False, penalty_return: float = -0.07,
                     penalty_by_exchange: dict | None = None) -> pd.DataFrame:
    cols = ["symbol", "trade_date", f"fwd_{h}", f"attrition_{h}"]
    m = scores.dropna(subset=["score"]).merge(fwd[cols], on=["symbol", "trade_date"])
    if attrition_worst_case:
        penalty = m["exchange"].map(penalty_by_exchange).fillna(penalty_return) if penalty_by_exchange and "exchange" in m else penalty_return
        m[f"fwd_{h}"] = m[f"fwd_{h}"].where(m[f"attrition_{h}"].fillna(1).eq(0), penalty)
    m = m.dropna(subset=[f"fwd_{h}"])
    rows = []
    for d, g in m.groupby("trade_date"):
        if len(g) < max(min_names, q):
            continue
        b = pd.qcut(g["score"].rank(method="first"), q, labels=False) + 1      # 1 = diem thap nhat, q = cao nhat
        r = g.groupby(b)[f"fwd_{h}"].mean()
        rows.append(r.rename(d))
    if not rows:
        return pd.DataFrame(columns=["quantile", "mean_fwd"])
    t = pd.concat(rows, axis=1).T.mean()
    return pd.DataFrame({"quantile": t.index.astype(int), "mean_fwd": t.values})


def top_fraction_return(scores: pd.DataFrame, fwd: pd.DataFrame, h: int, fraction: float = 0.20,
                        attrition_worst_case: bool = False, penalty_return: float = -0.07) -> pd.DataFrame:
    """Equal-weighted return of the primary Top 20% portfolio by date."""
    cols = ["symbol", "trade_date", f"fwd_{h}", f"attrition_{h}"]
    m = scores.dropna(subset=["score"]).merge(fwd[cols], on=["symbol", "trade_date"])
    if attrition_worst_case:
        m[f"fwd_{h}"] = m[f"fwd_{h}"].where(m[f"attrition_{h}"].fillna(1).eq(0), penalty_return)
    rows = []
    for d, g in m.groupby("trade_date"):
        cutoff = g["score"].quantile(1 - fraction)
        chosen = g[g["score"] >= cutoff][f"fwd_{h}"].dropna()
        if len(chosen):
            rows.append({"trade_date": d, "mean_fwd": float(chosen.mean()), "n": int(len(chosen))})
    return pd.DataFrame(rows)


def rank_stability(scores: pd.DataFrame) -> float:
    """Trung binh tuong quan hang giua 2 ngay lien tiep (cao = xep hang on dinh)."""
    p = scores.dropna(subset=["rank"]).pivot(index="symbol", columns="trade_date", values="rank")
    cols = list(p.columns)
    cs = [p[cols[i]].corr(p[cols[i + 1]], method="spearman") for i in range(len(cols) - 1)]
    cs = [c for c in cs if pd.notna(c)]
    return float(np.mean(cs)) if cs else float("nan")


def weight_sensitivity(wide: pd.DataFrame, cfg: dict, fwd: pd.DataFrame, h: int, min_names: int = 20) -> pd.DataFrame:
    sets = {"deu_nhau": {g: .25 for g in GROUPS}, **{f"chi_{g}": {x: float(x == g) for x in GROUPS} for g in GROUPS}}
    rows = []
    for name, w in sets.items():
        sc = score_all(wide, cfg, w)
        ic = daily_ic(sc, fwd, h, min_names)
        s = summarize_ic(ic, h)
        rows.append(dict(weights=name, horizon=h, mean_ic=s.get("mean_ic"), t_newey_west=s.get("t_newey_west"), n_days=s.get("n_days")))
    return pd.DataFrame(rows)


def run_validation(wide: pd.DataFrame, panel: pd.DataFrame, cfg_scoring: dict, cfg_val: dict) -> dict:
    hs, q, mn = cfg_val.get("horizons", [1, 5, 10]), cfg_val.get("quantiles", 5), cfg_val.get("min_names_per_day", 20)
    scores = score_all(wide, cfg_scoring)
    fwd = add_forward_returns(panel, hs)
    ics, summ, quants = [], [], {}
    for h in hs:
        ic = daily_ic(scores, fwd, h, mn)
        ics.append(ic)
        summ.append({**summarize_ic(ic, h), **attrition_stats(scores, fwd, h)})
        quants[h] = quantile_returns(scores, fwd, h, q, mn)
        quants[f"{h}_attrition_worst_case"] = quantile_returns(scores, fwd, h, q, mn, True)
        quants[f"{h}_top20"] = top_fraction_return(scores, fwd, h, 0.20)
    return dict(scores=scores, ic_daily=pd.concat(ics, ignore_index=True), summary=summ, quantiles=quants,
                rank_stability=rank_stability(scores), sensitivity=weight_sensitivity(wide, cfg_scoring, fwd, hs[min(1, len(hs) - 1)], mn))
