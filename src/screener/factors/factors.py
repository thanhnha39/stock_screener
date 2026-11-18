"""4 nhom yeu to. MOI yeu to tai ngay t CHI dung du lieu den het ngay t (rolling lui) -> khong nhin truoc.
Loi suat tuong lai CHI duoc dung trong validation/."""
from __future__ import annotations
import numpy as np
import pandas as pd

# group, sign (+1: cang cao cang tot; -1: cang thap cang tot), mo ta
FACTOR_META = {
    "mom_20":       dict(group="momentum", sign=1,  vi="Loi suat 20 phien (gia dieu chinh)"),
    "mom_60":       dict(group="momentum", sign=1,  vi="Loi suat 60 phien (gia dieu chinh)"),
    "sharpe_60":    dict(group="momentum", sign=1,  vi="Loi suat TB / do lech chuan 60 phien"),
    "rel_mom_60":   dict(group="momentum", sign=1,  vi="Loi suat 60 phien vuot VN-Index"),
    "liq_value_20": dict(group="liquidity", sign=1,  vi="log gia tri giao dich TB 20 phien"),
    "turnover_20":  dict(group="liquidity", sign=1,  vi="Vong quay TB 20 phien (KL / co phieu niem yet)"),
    "amihud_20":    dict(group="liquidity", sign=-1, vi="Amihud 20 phien (|loi suat| / gia tri), cang thap cang thanh khoan"),
    "fnet_5":       dict(group="foreign", sign=1,  vi="Mua/ban rong NN 5 phien / gia tri giao dich"),
    "fnet_20":      dict(group="foreign", sign=1,  vi="Mua/ban rong NN 20 phien / gia tri giao dich"),
    "fbuy_days_10": dict(group="foreign", sign=1,  vi="Ty le ngay NN mua rong trong 10 phien"),
    "close_loc_5":  dict(group="supply_demand", sign=1, vi="Vi tri gia dong cua trong bien do ngay (TB 5 phien)"),
    "order_imb_5":  dict(group="supply_demand", sign=1, vi="Chenh lech KL mua - ban 5 phien (CAN xac minh nghia truong)"),
}
GROUPS = ["momentum", "liquidity", "foreign", "supply_demand"]
GROUP_VI = {"momentum": "động lượng", "liquidity": "thanh khoản", "foreign": "dòng tiền nước ngoài", "supply_demand": "cung–cầu"}
FACTOR_COLS = list(FACTOR_META)


def _safe_div(a, b):
    return a / b.where(b != 0)


def _factors_one(g: pd.DataFrame, idx_close: pd.Series | None, cfg: dict) -> pd.DataFrame:
    g = g.sort_values("trade_date").reset_index(drop=True)
    px = g["close_adj"].where(g["close_adj"] > 0, g["close"])
    ret = px.pct_change()
    out = pd.DataFrame({"symbol": g["symbol"], "trade_date": g["trade_date"]})
    W1, W2 = cfg.get("mom_windows", [20, 60])
    out[f"mom_{W1}"] = px / px.shift(W1) - 1
    out[f"mom_{W2}"] = px / px.shift(W2) - 1
    out["sharpe_60"] = ret.rolling(60, min_periods=60).mean() / ret.rolling(60, min_periods=60).std()
    if idx_close is not None and len(idx_close):
        ic = g["trade_date"].map(idx_close)
        out["rel_mom_60"] = out["mom_60"] - (ic / ic.shift(60) - 1)
    else:
        out["rel_mom_60"] = np.nan
    LW = cfg.get("liq_window", 20)
    val = g["value"].astype(float)
    avg_val = val.rolling(LW, min_periods=LW).mean()
    out["liq_value_20"] = np.log(avg_val.where(avg_val > 0))
    sh = g["listed_shares"].astype(float) if "listed_shares" in g else pd.Series(np.nan, index=g.index)
    out["turnover_20"] = (g["volume"] / sh.where(sh > 0)).rolling(LW, min_periods=LW).mean()
    out["amihud_20"] = (ret.abs() / val.where(val > 0)).rolling(LW, min_periods=LW // 2).mean() * 1e9
    # --- dong tien nuoc ngoai: ngay co f_missing -> NaN (khong coi la 0) ---
    fnet = g["f_net_val"].astype(float).where(g["f_missing"].fillna(0).astype(int) == 0)
    for w in cfg.get("foreign_windows", [5, 20]):
        out[f"fnet_{w}"] = fnet.rolling(w, min_periods=w).sum() / val.rolling(w, min_periods=w).sum().where(lambda s: s > 0)
    sw = cfg.get("foreign_streak_window", 10)
    out["fbuy_days_10"] = (fnet > 0).astype(float).where(fnet.notna()).rolling(sw, min_periods=sw).mean()
    # --- cung-cau ---
    rng = (g["high"] - g["low"]).astype(float)
    loc = ((g["close"] - g["low"]) / rng.where(rng > 0)).fillna(0.5).clip(0, 1)
    SW = cfg.get("supply_window", 5)
    out["close_loc_5"] = loc.rolling(SW, min_periods=SW).mean()
    if "buy_trade_vol" in g and "sell_trade_vol" in g:
        b, s = g["buy_trade_vol"].astype(float), g["sell_trade_vol"].astype(float)
        out["order_imb_5"] = (b - s).rolling(SW, min_periods=SW).sum() / (b + s).rolling(SW, min_periods=SW).sum().where(lambda x: x > 0)
    else:
        out["order_imb_5"] = np.nan
    # --- cot phuc vu bo loc ---
    out["hist_days"] = np.arange(1, len(g) + 1)
    out["avg_value_20d"] = avg_val
    return out


def compute_factors(panel: pd.DataFrame, index_close: pd.Series | None, cfg: dict | None = None) -> pd.DataFrame:
    """Tra bang RONG: symbol, trade_date, 12 yeu to, hist_days, avg_value_20d."""
    cfg = cfg or {}
    parts = [_factors_one(g, index_close, cfg) for _, g in panel.groupby("symbol", sort=False)]
    res = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["symbol", "trade_date"] + FACTOR_COLS)
    for c in FACTOR_COLS:
        if c not in res:
            res[c] = np.nan
    return res


AUX_COLS = ["hist_days", "avg_value_20d"]


def to_long(wide: pd.DataFrame) -> pd.DataFrame:
    m = wide.melt(id_vars=["symbol", "trade_date"], value_vars=FACTOR_COLS + AUX_COLS, var_name="factor", value_name="value")
    return m.dropna(subset=["value"])


def from_long(long: pd.DataFrame) -> pd.DataFrame:
    w = long.pivot_table(index=["symbol", "trade_date"], columns="factor", values="value").reset_index()
    for c in FACTOR_COLS + AUX_COLS:
        if c not in w:
            w[c] = np.nan
    return w
