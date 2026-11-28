import pandas as pd
import pytest
from fastapi.testclient import TestClient

from screener.factors.spec_v1 import SPEC_FACTOR_META
from screener.store.db import Database
from screener.store.history import store_factor_history


@pytest.fixture
def history_client(tmp_path, monkeypatch):
    from screener.api import main
    database = Database(tmp_path / "history.db")
    rows = []
    for day in ("2026-11-19", "2026-11-20"):
        for i in range(30):
            row = dict(symbol=f"S{i:02}", trade_date=day, exchange="HOSE", sector="test",
                       row_present=1, hist_days=60, avg_value_20d=10e9, zero_vol_20=0,
                       n_locked_20=0, flag_exrights_suspect=0)
            for factor, (group, _) in SPEC_FACTOR_META.items():
                row[factor] = i if group == "momentum" else 29-i
            rows.append(row)
    factors = pd.DataFrame(rows)
    store_factor_history(database, factors)
    database.upsert("latest_factors", [r for r in rows if r["trade_date"] == "2026-11-20"])
    database.upsert("latest_scores", [dict(symbol="S00", trade_date="2026-11-20", eligible=1)])
    database.upsert("daily_stock", [dict(symbol="S00", trade_date=d, source="ssi", close=p)
                                    for d,p in (("2026-11-19",100), ("2026-11-20",110))])
    database.upsert("index_daily", [dict(index_id="VNINDEX",trade_date=d,source="ssi",index_value=p)
                                    for d,p in (("2026-11-19",1000), ("2026-11-20",1100))])
    monkeypatch.setattr(main, "db", lambda: database)
    with TestClient(main.app) as client:
        yield client
    database.close()


def test_date_list_contains_history_beyond_latest_snapshot(history_client):
    result = history_client.get("/quotes").json()
    assert result["dates"] == ["2026-11-20", "2026-11-19"]


def test_historical_rank_recomputes_weights_without_latest_scores(history_client):
    params = dict(date="2026-11-19", top=30, w_momentum=1, w_liquidity=0,
                  w_foreign=0, w_supply_demand=0)
    first = history_client.get("/rank", params=params)
    assert first.status_code == 200
    a = first.json()
    params.update(w_momentum=0, w_liquidity=1)
    b = history_client.get("/rank", params=params).json()
    assert a["date"] == b["date"] == "2026-11-19"
    assert a["data"][0]["symbol"] == "S29"
    assert b["data"][0]["symbol"] == "S00"
    assert all(r["trade_date"] == "2026-11-19" for r in a["data"])


def test_historical_price_and_market_do_not_use_future_rows(history_client):
    assert history_client.get("/quotes?date=2026-11-19").json()["data"][0]["close"] == 100
    result = history_client.get("/stock/S00?date=2026-11-19").json()
    assert [r["trade_date"] for r in result["prices"]] == ["2026-11-19"]
    assert result["scores"] == []
    market = history_client.get("/market?days=1&date=2026-11-19").json()
    assert market[0]["trade_date"] == "2026-11-19"
    assert market[0]["index_value"] == 1000


def test_unknown_historical_session_returns_404(history_client):
    assert history_client.get("/rank?date=2026-11-18").status_code == 404
