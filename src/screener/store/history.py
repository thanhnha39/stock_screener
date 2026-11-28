"""Persist operational factor history for date selection and custom weights."""
from __future__ import annotations

import pandas as pd

FACTOR_COLUMNS = [
    "symbol", "trade_date", "exchange", "sector", "row_present", "hist_days",
    "avg_value_20d", "zero_vol_20", "n_locked_20", "flag_exrights_suspect",
    "mom_20", "rel_mom_20", "sharpe_20", "liq_value_20", "vol_surge_20",
    "amihud_20", "fnet_5", "fnet_10", "fbuy_days_10", "clv_5", "bp_5",
]


def store_factor_history(db, factors: pd.DataFrame) -> int:
    if factors.empty:
        return 0
    selected = factors[FACTOR_COLUMNS].astype(object)
    selected = selected.where(selected.notna(), None)
    return db.upsert("historical_factors", selected.to_dict("records"))
