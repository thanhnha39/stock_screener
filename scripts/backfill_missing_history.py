"""Fill historical stock dates absent from the current SSI stock panel."""
from __future__ import annotations

import argparse
from datetime import date

from tqdm import tqdm

import _common
from screener.ingest.collector import Collector


def main(start: date, end: date) -> None:
    settings = _common.get_settings()
    db = _common.get_db(settings)
    try:
        stocks = db.query("SELECT ticker FROM symbols WHERE lower(status)='active' ORDER BY ticker")["ticker"].tolist()
        existing = set(db.query(
            "SELECT DISTINCT symbol FROM daily_stock WHERE source='ssi' AND trade_date BETWEEN ? AND ?",
            (start.isoformat(), end.isoformat()),
        )["symbol"])
        missing = [ticker for ticker in stocks if ticker not in existing]
        print(f"{start} -> {end}: {len(missing)}/{len(stocks)} symbols need history", flush=True)
        collector = Collector(db, _common.build_chain(settings), settings.get("factors.foreign_zero_means_missing", True))
        ok = 0
        for ticker in tqdm(missing, unit="ma", desc="Backfill missing", mininterval=10):
            ok += collector.fetch_symbol(ticker, start, end, "backfill") > 0
        print(f"Recovered {ok}/{len(missing)} symbols", flush=True)
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--from-date", type=date.fromisoformat, default=date(2026, 7, 30))
    parser.add_argument("--to-date", type=date.fromisoformat, default=date(2026, 9, 7))
    args = parser.parse_args()
    main(args.from_date, args.to_date)
