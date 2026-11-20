import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from screener.factors.factors import compute_factors
from screener.pipeline import compute_and_store, validate_and_store
from screener.scoring.scoring import score_all
from screener.settings import Settings
from screener.simdata import make_sim_panel
from screener.store.db import Database
from screener.validation.ic import add_forward_returns, daily_ic, newey_west_t, quantile_returns, summarize_ic

SC = dict(min_avg_value_20d=1e8, min_history_days=60)


def ic_for(alpha, seed=0, h=5):
    p, idx = make_sim_panel(n_symbols=50, n_days=260, seed=seed, planted_alpha=alpha)
    w = compute_factors(p, idx, {})
    sc = score_all(w, SC)
    return summarize_ic(daily_ic(sc, add_forward_returns(p, [h]), h), h), sc, add_forward_returns(p, [h])


def test_validation_detects_planted_signal_and_null_is_near_zero():
    planted, sc, fwd = ic_for(0.004)
    null, _, _ = ic_for(0.0)
    assert planted["mean_ic"] > 0.05 and planted["t_newey_west"] > 3
    assert abs(null["mean_ic"]) < 0.04 and abs(null["t_newey_west"]) < 3          # khong co tin hieu -> khong phat hien
    q = quantile_returns(sc, fwd, 5, 5)
    assert q["mean_fwd"].iloc[-1] > q["mean_fwd"].iloc[0]


def test_newey_west_wider_than_naive_for_autocorrelated_series():
    rng = np.random.default_rng(0)
    e = rng.normal(size=400); x = 0.1 + np.convolve(e, np.ones(10) / 10, mode="same")
    naive = x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))
    assert abs(newey_west_t(x, 9)) < abs(naive)
    assert np.isnan(newey_west_t(np.array([1.0]), 1))


def test_forward_returns_are_future_only_and_end_nan():
    p, _ = make_sim_panel(n_symbols=3, n_days=30, seed=1)
    f = add_forward_returns(p, [1, 5])
    g = f[f.symbol == "S000"].reset_index(drop=True)
    px = p[p.symbol == "S000"]["close_adj"].reset_index(drop=True)
    assert abs(g["fwd_1"].iloc[3] - (px.iloc[4] / px.iloc[3] - 1)) < 1e-12 and g["fwd_5"].iloc[-1:].isna().all()


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    import os
    path = tmp_path_factory.mktemp("d") / "t.db"
    os.environ["SCREENER_DB"] = str(path)
    S = Settings.load()
    cfg = dict(S.raw); cfg["universe"] = {**cfg["universe"], "min_avg_value_20d": 1e8}
    p, idx = make_sim_panel(n_symbols=40, n_days=200, seed=2, planted_alpha=0.003)
    db = Database(path)
    rows = p.drop(columns=["is_simulated", "listed_shares"]).assign(collection_mode="sim", collected_at="SIM")
    db.upsert("daily_stock", rows.astype(object).where(rows.notna(), None).to_dict("records"))
    db.upsert("index_daily", [
        {"index_id": "VNINDEX", "trade_date": "2024-01-02", "source": "ssi",
         "index_value": 1100.0, "change": 2.0, "ratio_change": 0.18},
        {"index_id": "VNINDEX", "trade_date": "2024-01-03", "source": "ssi",
         "index_value": 1110.0, "change": 10.0, "ratio_change": 0.91},
        {"index_id": "HNXINDEX", "trade_date": "2024-01-03", "source": "ssi",
         "index_value": 230.0, "change": 1.0, "ratio_change": 0.44},
    ])
    wide = compute_and_store(db, p, idx, cfg)
    validate_and_store(db, wide, p, cfg)
    db.close()
    from screener.api import main
    main.db.cache_clear()
    main.S = Settings.load(); main.S.raw["universe"]["min_avg_value_20d"] = 1e8
    return TestClient(main.app)


def test_api_endpoints(client):
    h = client.get("/health").json()
    assert h["latest_trade_date"] and "disclaimer" in h and any(s["source"] == "sim" for s in h["sources"])
    r = client.get("/rank", params={"top": 10}).json()
    assert r["n"] > 0 and len(r["data"]) == 10 and r["data"][0]["rank"] == 1 and r["data"][0]["explanation"]
    assert client.get("/rank", params={"sector": "No such sector"}).json()["data"] == []
    # doi trong so -> thu tu co the doi, tong trong so 0 -> 400
    r2 = client.get("/rank", params={"w_momentum": 0, "w_liquidity": 0, "w_supply_demand": 0, "w_foreign": 1, "top": 5}).json()
    assert r2["weights"]["foreign"] == 1 and r2["data"][0]["s_foreign"] >= r2["data"][-1]["s_foreign"]
    assert client.get("/rank", params={"w_momentum": 0, "w_liquidity": 0, "w_supply_demand": 0, "w_foreign": 0}).status_code == 400
    assert client.get("/stock/S001").json()["symbol"] == "S001" and client.get("/stock/NOPE").status_code == 404
    assert len(client.get("/factors").json()) == 12
    market = client.get("/market", params={"days": 1})
    assert market.status_code == 200
    assert {row["index_id"] for row in market.json()} == {"VNINDEX", "HNXINDEX"}
    assert all(row["trade_date"] == "2024-01-03" for row in market.json())
    assert client.get("/market", params={"days": 0}).status_code == 422
    v = client.get("/validation").json()
    assert v["ic_summary"] and v["ic_daily"] and "limitations" in client.get("/methodology").json()
    assert client.get("/quality").status_code == 200 and client.get("/universe").status_code == 200


def test_settings_numeric_types_from_yaml():
    """Loi that da gap: PyYAML doc '5.0e9' (khong co dau mu) thanh CHUOI."""
    S = Settings.load()
    for k in ["universe.min_avg_value_20d", "universe.min_history_days", "sources.ssi.max_rps", "sources.ssi.page_size",
              "scoring.winsor", "scoring.weights.momentum", "validation.horizons"]:
        v = S.get(k)
        assert not isinstance(v, str), (k, v)
    assert isinstance(S.get("universe.min_avg_value_20d"), (int, float))
