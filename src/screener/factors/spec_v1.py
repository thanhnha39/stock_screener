"""11 factors SPEC v1, chi dung thong tin den ngay t.

This module uses raw close because SSI v3 does not provide adjusted close or
order-book depth in the collected EOD payload.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

SPEC_FACTOR_META = {
    "mom_20": ("momentum", 1), "rel_mom_20": ("momentum", 1), "sharpe_20": ("momentum", 1),
    "liq_value_20": ("liquidity", 1), "vol_surge_20": ("liquidity", 1), "amihud_20": ("liquidity", 1),
    "fnet_5": ("foreign", 1), "fnet_10": ("foreign", 1), "fbuy_days_10": ("foreign", 1),
    "clv_5": ("supply_demand", 1), "bp_5": ("supply_demand", 1),
}
SPEC_FACTOR_COLS = list(SPEC_FACTOR_META)
SPEC_GROUPS = ["momentum", "liquidity", "foreign", "supply_demand"]


def _rolling_mean(s: pd.Series, window: int, minimum: int) -> pd.Series:
    return s.rolling(window, min_periods=minimum).mean()


def _one_symbol(g: pd.DataFrame, calendar: list[str], index_values: pd.Series, board_limit: float, cfg: dict) -> pd.DataFrame:
    g = g.drop_duplicates("trade_date", keep="last").set_index("trade_date").reindex(calendar)
    present = g["symbol"].notna()
    symbol = str(g["symbol"].dropna().iloc[0])
    close = pd.to_numeric(g["close"], errors="coerce").where(present)
    high = pd.to_numeric(g["high"], errors="coerce").where(present)
    low = pd.to_numeric(g["low"], errors="coerce").where(present)
    open_ = pd.to_numeric(g["open"], errors="coerce").where(present)
    volume = pd.to_numeric(g["volume"], errors="coerce").where(present)
    value = pd.to_numeric(g["value"], errors="coerce").where(present)
    ret = close.pct_change(fill_method=None)
    exchange = str(g["exchange"].dropna().iloc[0]) if "exchange" in g and g["exchange"].notna().any() else ""
    sector = str(g["sector"].dropna().iloc[0]) if "sector" in g and g["sector"].notna().any() else ""
    out = pd.DataFrame({"symbol": symbol, "trade_date": calendar, "exchange": exchange, "sector": sector, "row_present": present.astype(bool).values})
    out["hist_days"] = present.astype(int).cumsum().values
    out["avg_value_20d"] = _rolling_mean(value, 20, 18).values
    out["zero_vol_20"] = volume.eq(0).where(present).rolling(20, min_periods=1).sum().values
    out["n_locked_20"] = high.eq(low).where(present).rolling(20, min_periods=1).sum().values
    out["flag_exrights_suspect"] = (ret.abs() > 1.05 * board_limit).rolling(20, min_periods=1).max().fillna(False).astype(bool).values

    mom20 = close / close.shift(20) - 1
    out["mom_20"] = mom20.values
    idx = index_values.reindex(calendar).astype(float)
    index_mom20 = idx / idx.shift(20) - 1
    out["rel_mom_20"] = (mom20.to_numpy() - index_mom20.to_numpy())
    std20 = ret.rolling(20, min_periods=15).std(ddof=1)
    sharpe = mom20.to_numpy() / (std20.to_numpy() + float(cfg.get("sharpe_eps", 1e-4)))
    out["sharpe_20"] = np.where(std20.to_numpy() != 0, sharpe, np.nan)

    out["liq_value_20"] = np.log1p(out["avg_value_20d"].where(out["avg_value_20d"] >= 0)).values
    ma5 = _rolling_mean(volume, 5, 4)
    ma20_prior = _rolling_mean(volume.shift(5), 20, 15)
    out["vol_surge_20"] = np.log((ma5 / ma20_prior).where((ma5 > 0) & (ma20_prior > 0))).values
    amihud_term = ret.abs() / (value / 1e9).where(value > 0)
    out["amihud_20"] = -np.log(_rolling_mean(amihud_term, 20, 10) + float(cfg.get("amihud_eps", 1e-9))).values

    valid_foreign = present & (pd.to_numeric(g["f_missing"], errors="coerce").fillna(1) == 0)
    fnet = pd.to_numeric(g["f_net_val"], errors="coerce").where(valid_foreign)
    deal = pd.to_numeric(g["deal_val"], errors="coerce") if "deal_val" in g else pd.Series(0.0, index=g.index)
    valid_value = (value + deal.fillna(0)).where(valid_foreign)
    for window, minimum in ((5, 3), (10, 5)):
        numerator = fnet.rolling(window, min_periods=minimum).sum()
        denominator = valid_value.rolling(window, min_periods=minimum).sum()
        out[f"fnet_{window}"] = (numerator / denominator.where(denominator > 0)).clip(-1, 1).values
    out["fbuy_days_10"] = _rolling_mean((fnet > 0).astype(float).where(fnet.notna()), 10, 5).values

    ref = pd.to_numeric(g["ref_price"], errors="coerce").where(present)
    ref = ref.fillna(close.shift(1))
    rng = high - low
    clv = ((close - low) - (high - close)) / rng.where(rng > 0)
    bp = (close - open_) / rng.where(rng > 0)
    locked = rng == 0
    sign = np.sign(close - ref).where(ref.notna())
    clv = clv.where(~locked, sign)
    bp = bp.where(~locked, sign)
    out["clv_5"] = _rolling_mean(clv, 5, 4).values
    out["bp_5"] = _rolling_mean(bp, 5, 4).values
    return out


def compute_spec_factors(panel: pd.DataFrame, index_by_exchange: dict[str, pd.Series], calendar: list[str], cfg: dict) -> pd.DataFrame:
    parts = []
    limits = cfg.get("board_limit", {"HOSE": 0.07, "HNX": 0.10, "UPCOM": 0.15})
    for (symbol, exchange), group in panel.groupby(["symbol", "exchange"], dropna=False, sort=False):
        index = index_by_exchange.get(str(exchange).upper(), pd.Series(dtype=float))
        parts.append(_one_symbol(group, calendar, index, float(limits.get(str(exchange).upper(), 0.15)), cfg.get("factors", cfg)))
    result = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    for col in SPEC_FACTOR_COLS:
        if col not in result:
            result[col] = np.nan
    return result
