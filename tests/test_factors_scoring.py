import numpy as np
import pandas as pd
import pytest
from screener.factors.factors import FACTOR_COLS, compute_factors
from screener.scoring.scoring import score_date, winsorize, zscore
from screener.simdata import make_sim_panel


def panel_one(n=70, sym="A", **over):
    d = [f"2024-01-{i+1:02d}" if i < 31 else f"2024-02-{i-30:02d}" if i < 60 else f"2024-03-{i-59:02d}" for i in range(n)]
    px = 100 * 1.01 ** np.arange(n)
    df = pd.DataFrame({"symbol": sym, "trade_date": d, "close": px, "close_adj": px, "high": px + 1, "low": px - 1, "volume": 1000.0, "value": px * 1000,
                       "f_net_val": px * 100, "f_missing": 0, "buy_trade_vol": 600.0, "sell_trade_vol": 400.0, "listed_shares": 1e6})
    for k, v in over.items():
        df[k] = v
    return df


def test_momentum_hand_calculated():
    f = compute_factors(panel_one(), None, {})
    assert abs(f["mom_20"].iloc[40] - (1.01 ** 20 - 1)) < 1e-9
    assert np.isnan(f["mom_20"].iloc[10]) and np.isnan(f["mom_60"].iloc[30])


def test_liquidity_turnover_and_amihud():
    f = compute_factors(panel_one(), None, {})
    assert abs(f["turnover_20"].iloc[30] - 1000 / 1e6) < 1e-12
    assert f["amihud_20"].iloc[30] > 0


def test_foreign_ratio_and_missing_is_nan_not_zero():
    f = compute_factors(panel_one(), None, {})
    assert abs(f["fnet_5"].iloc[20] - 0.1) < 1e-9 and f["fbuy_days_10"].iloc[20] == 1.0
    p = panel_one()
    p.loc[18, "f_missing"] = 1
    g = compute_factors(p, None, {})
    assert np.isnan(g["fnet_5"].iloc[20]) and not np.isnan(g["fnet_5"].iloc[24])       # NaN chi trong cua so co ngay thieu


def test_supply_demand_factors():
    f = compute_factors(panel_one(), None, {})
    assert abs(f["close_loc_5"].iloc[10] - 0.5) < 1e-9 and abs(f["order_imb_5"].iloc[10] - 0.2) < 1e-9
    assert np.isnan(compute_factors(panel_one().drop(columns=["buy_trade_vol", "sell_trade_vol"]), None, {})["order_imb_5"]).all()


def test_no_lookahead_future_changes_do_not_alter_past():
    p, idx = make_sim_panel(n_symbols=5, n_days=120, seed=1)
    base = compute_factors(p, idx, {})
    cut = sorted(p["trade_date"].unique())[89]
    q = p.copy()
    m = q["trade_date"] > cut
    for c in ["close", "close_adj", "high", "low", "volume", "value", "f_net_val", "buy_trade_vol", "sell_trade_vol"]:
        q.loc[m, c] = q.loc[m, c] * 7.3
    idx2 = idx.copy(); idx2[idx2.index > cut] *= 3
    alt = compute_factors(q, idx2, {})
    a = base[base.trade_date <= cut].set_index(["symbol", "trade_date"])[FACTOR_COLS]
    b = alt[alt.trade_date <= cut].set_index(["symbol", "trade_date"])[FACTOR_COLS]
    pd.testing.assert_frame_equal(a, b)


def test_winsorize_zscore():
    s = pd.Series(list(range(1, 100)) + [10_000.0])
    assert winsorize(s, 0.01, 0.99).max() < 10_000
    z = zscore(pd.Series([1.0, 2.0, 3.0]))
    assert abs(z.mean()) < 1e-12 and abs(z.std(ddof=0) - 1) < 1e-12 and (zscore(pd.Series([5.0, 5.0])) == 0).all()


def day(n=30, seed=0, **kw):
    rng = np.random.default_rng(seed)
    d = pd.DataFrame({"symbol": [f"S{i}" for i in range(n)], "trade_date": "2024-06-03", "hist_days": 100, "avg_value_20d": 1e10})
    for f in FACTOR_COLS:
        d[f] = rng.normal(size=n)
    for k, v in kw.items():
        d[k] = v
    return d


CFG = dict(min_avg_value_20d=5e9, min_history_days=60, min_groups=2)


def test_ranking_weights_and_sign():
    d = day(); d.loc[0, ["mom_20", "mom_60", "sharpe_60", "rel_mom_60"]] = 5.0       # S0 cuc manh dong luong
    only_mom = score_date(d, CFG, {"momentum": 1, "liquidity": 0, "foreign": 0, "supply_demand": 0})
    assert only_mom.iloc[0]["symbol"] == "S0" and only_mom.iloc[0]["rank"] == 1
    d2 = day(); d2.loc[1, "amihud_20"] = -9.0                                          # amihud thap = thanh khoan tot -> diem cao
    liq = score_date(d2, CFG, {"momentum": 0, "liquidity": 1, "foreign": 0, "supply_demand": 0}).set_index("symbol")
    assert liq.loc["S1", "s_liquidity"] > 0


def test_filters_and_missing_groups_reweighted():
    d = day(); d.loc[0, "hist_days"] = 10; d.loc[1, "avg_value_20d"] = 1e8
    d.loc[2, ["fnet_5", "fnet_20", "fbuy_days_10"]] = np.nan                           # thieu nhom NN
    d.loc[3, ["fnet_5", "fnet_20", "fbuy_days_10", "close_loc_5", "order_imb_5", "mom_20", "mom_60", "sharpe_60", "rel_mom_60"]] = np.nan
    s = score_date(d, CFG).set_index("symbol")
    assert s.loc["S0", "excluded_reason"] == "không đủ lịch sử" and pd.isna(s.loc["S0", "rank"])
    assert s.loc["S1", "excluded_reason"] == "thanh khoản dưới ngưỡng"
    assert s.loc["S2", "n_groups"] == 3 and pd.notna(s.loc["S2", "rank"]) and "Thiếu dữ liệu nhóm dòng tiền nước ngoài" in s.loc["S2", "explanation"]
    assert s.loc["S3", "excluded_reason"] == "thiếu dữ liệu nhóm yếu tố"          # con 1 nhom < min_groups
    assert set(s["rank"].dropna().astype(int)) == set(range(1, int(s["rank"].notna().sum()) + 1))


def test_excluded_names_do_not_distort_cross_section():
    d = day(); a = score_date(d, CFG).set_index("symbol")["score"]
    d2 = pd.concat([d, day(5, seed=9).assign(symbol=[f"X{i}" for i in range(5)], hist_days=1)], ignore_index=True)     # them 5 ma bi loai
    b = score_date(d2, CFG).set_index("symbol")["score"].reindex(a.index)
    pd.testing.assert_series_equal(a, b)


def test_explanation_mentions_rank_and_groups():
    s = score_date(day(), CFG)
    assert s.iloc[0]["explanation"].startswith(f"{s.iloc[0]['symbol']} hạng 1/")
