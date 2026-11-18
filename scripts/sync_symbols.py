"""Dong bo danh muc co phieu thuong HOSE/HNX/UPCOM vao SQLite."""
from __future__ import annotations

import logging
from pathlib import Path

import _common  # noqa: E402

S = _common.get_settings()
logging.basicConfig(
    filename=str(Path("data") / "ingestion.log"),
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

from screener.ingest.collector import Collector  # noqa: E402


def sync_symbols() -> list[str]:
    db = _common.get_db(S)
    try:
        exchanges = S.get("universe.exchanges", ["HOSE", "HNX", "UPCOM"])
        symbols = Collector(db, _common.build_chain(S)).build_market_universe(exchanges)
        logging.info("Dong bo universe thanh cong: %d ma", len(symbols))
        print(f"Da dong bo {len(symbols)} ma co phieu thuong: {', '.join(exchanges)}")
        for exchange in exchanges:
            count = db.query(
                "SELECT COUNT(*) AS n FROM universe WHERE index_code=? AND exchange=? AND status='active'",
                ("ALL_MARKET", exchange),
            ).iloc[0, 0]
            print(f"  {exchange}: {int(count)} ma")
        return symbols
    finally:
        db.close()


if __name__ == "__main__":
    sync_symbols()
