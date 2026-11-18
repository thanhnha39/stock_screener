"""Chuoi xu ly: panel -> yeu to -> diem -> kiem chung -> luu DB. Dung chung cho scripts va demo."""
from __future__ import annotations
import pandas as pd
from .factors.factors import compute_factors, to_long
from .scoring.scoring import score_all
from .store.db import Database
from .store.loaders import load_index, load_panel
from .timeutil import now_vn
from .validation.ic import run_validation


def _rows(df: pd.DataFrame):
    return df.astype(object).where(df.notna(), None).to_dict("records")


def compute_and_store(db: Database, panel: pd.DataFrame, index_close, cfg) -> pd.DataFrame:
    wide = compute_factors(panel, index_close, cfg.get("factors", {}))
    scfg = {**cfg.get("scoring", {}), "min_avg_value_20d": cfg.get("universe", {}).get("min_avg_value_20d", 0),
            "min_history_days": cfg.get("universe", {}).get("min_history_days", 60)}
    db.upsert("factor_values", _rows(to_long(wide)))
    sc = score_all(wide, scfg)
    keep = ["symbol", "trade_date", "rank", "score", "s_momentum", "s_liquidity", "s_foreign", "s_supply_demand", "n_groups", "excluded_reason", "explanation"]
    db.upsert("scores", _rows(sc[keep]))
    return wide


def validate_and_store(db: Database, wide: pd.DataFrame, panel: pd.DataFrame, cfg) -> dict:
    scfg = {**cfg.get("scoring", {}), "min_avg_value_20d": cfg.get("universe", {}).get("min_avg_value_20d", 0),
            "min_history_days": cfg.get("universe", {}).get("min_history_days", 60)}
    res = run_validation(wide, panel, scfg, cfg.get("validation", {}))
    db.upsert("ic_daily", _rows(res["ic_daily"]))
    ts = now_vn().isoformat(timespec="seconds")
    db.set_summary("ic_summary", res["summary"], ts)
    db.set_summary("quantiles", {str(h): q.to_dict("records") for h, q in res["quantiles"].items()}, ts)
    db.set_summary("rank_stability", res["rank_stability"], ts)
    db.set_summary("weight_sensitivity", res["sensitivity"].to_dict("records"), ts)
    return res
