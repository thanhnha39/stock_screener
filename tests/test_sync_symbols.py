from datetime import date

from screener.ingest.collector import Collector
from screener.providers.base import DataProvider
from screener.store.db import Database


class BoardProvider(DataProvider):
    name = "ssi"

    def securities(self, market):
        return [
            {"symbol": "VCB", "stockType": "Stock", "icbName": "Banks", "listedShare": "100"},
            {"symbol": "ABC", "stockType": "Warrant", "icbName": "Warrant"},
            {"symbol": "OLD", "stockType": "Stock", "lastTradingDate": "2020/01/01"},
        ]

    def index_components(self, index_code): return []
    def securities_details(self, symbol): return {}
    def daily_stock_price(self, symbol, from_date, to_date): return []
    def daily_index(self, index_id, from_date, to_date): return []


class Chain:
    events = []
    def call(self, method, *args, **kwargs):
        return "ssi", BoardProvider().securities(args[0])


def test_market_universe_keeps_active_common_stocks_only():
    db = Database(":memory:")
    symbols = Collector(db, Chain()).build_market_universe(["HOSE"])
    assert symbols == ["VCB"]
    row = db.query("SELECT exchange, sector, status, listed_shares FROM universe").iloc[0]
    assert row.to_dict() == {"exchange": "HOSE", "sector": "Banks", "status": "active", "listed_shares": 100.0}
