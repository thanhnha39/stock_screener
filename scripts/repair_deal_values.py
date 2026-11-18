"""Populate SSI totalDealValue from already stored raw payloads without API calls."""
from __future__ import annotations

import json
import sqlite3

import _common  # noqa: F401 - sets project import path
from screener.timeutil import parse_date


def main(db_path: str = "data/screener.db") -> int:
    conn = sqlite3.connect(db_path)
    updated = 0
    try:
        rows = conn.execute("SELECT payload FROM raw_responses WHERE source='ssi' AND n_rows>0 ORDER BY id")
        batch = []
        for (payload,) in rows:
            for item in json.loads(payload):
                raw = item.get("totalDealValue")
                day = parse_date(item.get("tradingDate"))
                ticker = item.get("symbol")
                if raw is None or day is None or not ticker:
                    continue
                try:
                    amount = float(str(raw).replace(",", ""))
                except (ValueError, TypeError):
                    continue
                batch.append((amount, ticker.upper(), day.isoformat()))
            if len(batch) >= 1000:
                conn.executemany("UPDATE daily_stock SET deal_val=? WHERE symbol=? AND trade_date=? AND source='ssi'", batch)
                updated += len(batch)
                batch.clear()
        if batch:
            conn.executemany("UPDATE daily_stock SET deal_val=? WHERE symbol=? AND trade_date=? AND source='ssi'", batch)
            updated += len(batch)
        conn.commit()
        return updated
    finally:
        conn.close()


if __name__ == "__main__":
    print("raw deal values processed", main())
