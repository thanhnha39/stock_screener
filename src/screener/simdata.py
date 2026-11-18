"""Du lieu MO PHONG (is_simulated) de chay demo/kiem thu khi chua co du lieu that.
planted_alpha > 0: cai dat tin hieu biet truoc (dong tien NN tien doan loi suat ngay sau) de kiem tra validation co phat hien duoc.
KHONG dung ket qua tren du lieu nay lam ket qua bao cao."""
from __future__ import annotations
import numpy as np
import pandas as pd


def make_sim_panel(n_symbols: int = 60, n_days: int = 320, seed: int = 0, planted_alpha: float = 0.0, end: str = "2026-11-13"):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(end=end, periods=n_days)
    syms = [f"S{i:03d}" for i in range(n_symbols)]
    mkt = rng.normal(0, 0.008, n_days)
    rows = []
    for s in syms:
        beta = rng.uniform(0.6, 1.4)
        vol0 = rng.lognormal(13, 0.8)
        shares = rng.uniform(1e8, 2e9)
        f = np.zeros(n_days)
        for t in range(1, n_days):
            f[t] = 0.7 * f[t - 1] + rng.normal(0, 1)
        ret = beta * mkt + rng.normal(0, 0.015, n_days)
        ret[1:] += planted_alpha * f[:-1]
        px = 20000 * np.exp(np.cumsum(ret))
        vol = np.round(vol0 * rng.lognormal(0, 0.4, n_days))
        val = vol * px
        fr = np.clip(0.08 * f + rng.normal(0, 0.03, n_days), -1, 1)
        bt = vol * np.clip(0.5 + rng.normal(0, 0.1, n_days), 0.1, 0.9)
        rows.append(pd.DataFrame({
            "symbol": s, "trade_date": [d.date().isoformat() for d in dates], "source": "sim",
            "close": px, "close_adj": px, "open": px, "high": px * (1 + rng.uniform(0, .015, n_days)), "low": px * (1 - rng.uniform(0, .015, n_days)),
            "volume": vol, "value": val, "f_net_val": fr * val, "f_buy_val": np.maximum(fr, 0) * val, "f_sell_val": np.maximum(-fr, 0) * val,
            "f_buy_vol": 1.0, "f_sell_vol": 1.0, "f_missing": 0,
            "buy_trade_vol": bt, "sell_trade_vol": vol - bt, "listed_shares": shares, "is_simulated": True}))
    panel = pd.concat(rows, ignore_index=True)
    idx = pd.Series(1000 * np.exp(np.cumsum(mkt)), index=[d.date().isoformat() for d in dates])
    return panel, idx
