"""Cross-sectional filter and score for SPEC v1."""
from __future__ import annotations

import math
import numpy as np
import pandas as pd

from ..factors.spec_v1 import SPEC_FACTOR_META, SPEC_GROUPS


def _winsor(s: pd.Series, lo: float, hi: float, minimum: int) -> pd.Series:
    valid = s.dropna()
    if len(valid) < minimum:
        return pd.Series(np.nan, index=s.index)
    return s.clip(valid.quantile(lo), valid.quantile(hi))


def _z(s: pd.Series) -> pd.Series:
    valid = s.dropna()
    if valid.empty:
        return s * np.nan
    sd = valid.std(ddof=0)
    if not np.isfinite(sd) or sd == 0:
        return s * 0.0
    return (s - valid.mean()) / sd


def score_spec_day(day: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    df = day.copy().set_index("symbol")
    min_history = int(cfg.get("universe", {}).get("min_history", 25))
    min_value = float(cfg.get("universe", {}).get("min_avg_val", 5e9))
    max_zero = int(cfg.get("universe", {}).get("max_zero_vol_20", 1))
    min_groups = int(cfg.get("standardize", {}).get("min_groups", 3))
    min_valid = int(cfg.get("standardize", {}).get("min_valid_per_factor", 20))
    lo, hi = cfg.get("standardize", {}).get("winsor", [0.01, 0.99])
    weights = cfg.get("weights", {g: 0.25 for g in SPEC_GROUPS})

    reason = pd.Series("", index=df.index, dtype=object)
    reason[df["row_present"] == False] = "missing_row"  # noqa: E712
    reason[(reason == "") & (df["hist_days"] < min_history)] = "insufficient_history"
    reason[(reason == "") & (df["avg_value_20d"].fillna(0) < min_value)] = "liquidity_below_threshold"
    reason[(reason == "") & (df["zero_vol_20"].fillna(999) > max_zero)] = "too_many_zero_volume_days"
    eligible = reason == ""

    z = pd.DataFrame(index=df.index)
    for factor, (_, sign) in SPEC_FACTOR_META.items():
        clean = _winsor(df.loc[eligible, factor], lo, hi, min_valid)
        z[factor] = np.nan
        z.loc[eligible, factor] = _z(clean) * sign

    group_scores = {}
    group_min = cfg.get("standardize", {}).get("group_min_valid_frac", 0.5)
    for group in SPEC_GROUPS:
        factors = [f for f, (g, _) in SPEC_FACTOR_META.items() if g == group]
        required = math.ceil(len(factors) * group_min)
        valid_count = z[factors].notna().sum(axis=1)
        group_scores[group] = z[factors].mean(axis=1).where(valid_count >= required)
    gs = pd.DataFrame(group_scores, index=df.index)
    n_groups = gs.notna().sum(axis=1)
    reason[(reason == "") & (n_groups < min_groups)] = "insufficient_factor_groups"
    eligible = reason == ""

    weighted = pd.DataFrame(index=df.index)
    for group in SPEC_GROUPS:
        weighted[group] = gs[group] * float(weights.get(group, 0.25))
    weight_sum = gs.notna().mul(pd.Series({g: float(weights.get(g, 0.25)) for g in SPEC_GROUPS})).sum(axis=1)
    composite = weighted.sum(axis=1).div(weight_sum.replace(0, np.nan)).where(eligible)
    pct = composite.rank(method="average", pct=True).mul(100).where(composite.notna())
    labels = pd.cut(pct, [-np.inf, 70, 90, np.inf], labels=["Trung bình/thấp", "Trên trung bình", "Nhóm điểm cao nhất"])

    out = df.reset_index()[["symbol", "trade_date", "exchange", "sector"]].copy()
    out["eligible"] = eligible.values
    out["exclusion_reason"] = reason.values
    for factor in SPEC_FACTOR_META:
        out[factor] = df[factor].values
        out[f"z_{factor}"] = z[factor].values
    for group in SPEC_GROUPS:
        out[f"G_{group}"] = gs[group].values
    out["n_groups"] = n_groups.values
    out["regime"] = np.where(gs["foreign"].notna(), "4G", "3G")
    out["composite"] = composite.values
    out["pct"] = pct.values
    out["label"] = labels.astype(object).values
    out["n_locked_20"] = df["n_locked_20"].values
    out["flag_exrights_suspect"] = df["flag_exrights_suspect"].values
    out["avg_value_20d"] = df["avg_value_20d"].values
    out["hist_days"] = df["hist_days"].values
    out["explanation"] = [
        f"{row.symbol}: {row.label if pd.notna(row.label) else row.exclusion_reason}; "
        f"mom_20={row.mom_20 * 100:.1f}%" if pd.notna(row.mom_20) else f"{row.symbol}: {row.exclusion_reason}"
        for row in out.itertuples()
    ]
    return out.sort_values(["composite", "symbol"], ascending=[False, True], na_position="last").reset_index(drop=True)


def score_spec_all(factors: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    return pd.concat([score_spec_day(g, cfg) for _, g in factors.groupby("trade_date", sort=True)], ignore_index=True)
