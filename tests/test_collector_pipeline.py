from datetime import date, timedelta
import pandas as pd
from screener.ingest.collector import Collector
from screener.providers.base import DataProvider, ProviderError
from screener.providers.chain import ProviderChain
from screener.store.db import Database
from screener.store.loaders import load_panel
from screener.timeutil import today_vn


def mkrow(sym, d, close=20000.0, **kw):
    r = {"TradingDate": d.strftime("%d/%m/%Y"), "Symbol": sym, "ClosePrice": str(close), "OpenPrice": str(close), "HighestPrice": str(close + 100), "LowestPrice": str(close - 100),
         "ClosePriceAdjusted": str(close), "TotalMatchVol": "1000", "TotalMatchVal": str(close * 1000), "ForeignBuyVolTotal": "10", "ForeignSellVolTotal": "5",
         "ForeignBuyValTotal": "200000", "ForeignSellValTotal": "100000"}
    r.update(kw)
    return r


class P(DataProvider):
    def __init__(self, name, fail=False):
        self.name, self.fail = name, fail
    def index_components(self, i): return ["AAA", "BBB"]
    def securities_details(self, s): return {"Symbol": s, "ListedShare": "1000000"}
    def daily_stock_price(self, s, a, b):
        if self.fail: raise ProviderError("SSI down")
        out, d = [], a
        while d <= b:
            if d.weekday() < 5: out.append(mkrow(s, d))
            d += timedelta(days=1)
        return out
    def daily_index(self, i, a, b):
        return [{"IndexId": i, "TradingDate": a.strftime("%d/%m/%Y"), "IndexValue": "1200"}]


def test_backfill_idempotent_and_raw_saved():
    db = Database(":memory:")
    c = Collector(db, ProviderChain([P("ssi")]))
    c.backfill(["AAA"], 30)
    n1 = len(db.query("SELECT * FROM daily_stock"))
    c.backfill(["AAA"], 30)
    assert n1 > 15 and len(db.query("SELECT * FROM daily_stock")) == n1          # chay lai khong nhan doi
    assert db.query("SELECT COUNT(*) n FROM raw_responses").iloc[0, 0] >= 2 and db.query("SELECT payload FROM raw_responses LIMIT 1").iloc[0, 0].startswith("[")


def test_daily_update_uses_recovery_overlap_window():
    class RecordingProvider(P):
        def __init__(self):
            super().__init__("ssi")
            self.calls = []

        def daily_stock_price(self, s, a, b):
            self.calls.append((a, b))
            return super().daily_stock_price(s, a, b)

    db = Database(":memory:")
    provider = RecordingProvider()
    db.upsert("daily_stock", [dict(symbol="AAA", trade_date="2024-01-10", source="ssi", close=10.0)])
    Collector(db, ProviderChain([provider])).daily_update(["AAA"], index_ids=(), recovery_calendar_days=10)
    assert provider.calls[0][0] == date(2023, 12, 31)


def test_daily_history_without_target_is_stale_but_still_saved():
    class DelayedProvider(P):
        def daily_stock_price(self, s, a, b):
            return [mkrow(s, date(2024, 1, 9))]
    db = Database(":memory:")
    c = Collector(db, ProviderChain([DelayedProvider("ssi")]))
    assert c.fetch_symbol("AAA", date(2024, 1, 8), date(2024, 1, 10), "daily") == 1
    row = db.query("SELECT status,detail FROM collection_log").iloc[-1]
    assert row["status"] == "stale"
    assert "target=2024-01-10" in row["detail"]
    assert "latest=2024-01-09" in row["detail"]
    assert len(db.query("SELECT * FROM daily_stock")) == 1


def test_daily_target_is_ok_even_when_response_is_unsorted():
    class UnsortedProvider(P):
        def daily_stock_price(self, s, a, b):
            return [mkrow(s, b), mkrow(s, a)]
    db = Database(":memory:")
    Collector(db, ProviderChain([UnsortedProvider("ssi")])).fetch_symbol(
        "AAA", date(2024, 1, 8), date(2024, 1, 10), "daily"
    )
    assert db.query("SELECT status FROM collection_log").iloc[-1, 0] == "ok"


def test_repair_only_inserts_missing_dates_and_preserves_existing_price():
    db = Database(":memory:")
    db.upsert("daily_stock", [dict(symbol="AAA", trade_date="2024-01-08", source="ssi", close=12345.0)])
    c = Collector(db, ProviderChain([P("ssi")]))
    n = c.fetch_symbol("AAA", date(2024, 1, 8), date(2024, 1, 10), "repair", missing_only=True)
    assert n == 2
    assert db.query("SELECT close FROM daily_stock WHERE trade_date='2024-01-08'").iloc[0, 0] == 12345.0
    assert len(db.query("SELECT * FROM daily_stock")) == 3
    assert c.fetch_symbol("AAA", date(2024, 1, 8), date(2024, 1, 10), "repair", missing_only=True) == 0


def test_failover_recorded_in_source_and_log():
    db = Database(":memory:")
    c = Collector(db, ProviderChain([P("ssi", fail=True), P("neo")]))
    c.fetch_symbol("AAA", today_vn() - timedelta(days=10), today_vn(), "backfill")
    assert set(db.query("SELECT DISTINCT source FROM daily_stock")["source"]) == {"neo"}
    assert "fallback_used" in set(db.query("SELECT status FROM collection_log")["status"])


def test_both_sources_down_logs_failure_without_crash():
    db = Database(":memory:")
    c = Collector(db, ProviderChain([P("ssi", fail=True), P("neo", fail=True)]))
    assert c.fetch_symbol("AAA", today_vn() - timedelta(days=10), today_vn(), "daily") == 0
    assert "failed" in set(db.query("SELECT status FROM collection_log")["status"])


def test_panel_prefers_primary_and_uses_backup_for_gaps():
    db = Database(":memory:")
    ts = "t"
    base = dict(symbol="AAA", close=1.0, open=1.0, high=1.0, low=1.0, volume=1.0, value=1.0, f_missing=0, collection_mode="x", collected_at=ts)
    db.upsert("daily_stock", [dict(base, trade_date="2024-01-02", source="ssi", close=10.0), dict(base, trade_date="2024-01-02", source="neo", close=99.0),
                               dict(base, trade_date="2024-01-03", source="neo", close=11.0)])
    p = load_panel(db).set_index("trade_date")["close"]
    assert p["2024-01-02"] == 10.0 and p["2024-01-03"] == 11.0


def test_universe_fallback_when_all_sources_fail():
    class Bad(P):
        def index_components(self, i): raise ProviderError("x")
    db = Database(":memory:")
    syms = Collector(db, ProviderChain([Bad("ssi")])).build_universe("VN100", fallback=["AAA", "BBB"])
    assert syms == ["AAA", "BBB"] and db.query("SELECT source FROM universe").iloc[0, 0] == "config"
