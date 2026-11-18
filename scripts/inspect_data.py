"""Hien thi nhanh schema va mau du lieu SQLite."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd


DB_PATH = Path("data") / "screener.db"


def main() -> None:
    if not DB_PATH.exists():
        raise SystemExit(f"Khong tim thay database: {DB_PATH.resolve()}")

    conn = sqlite3.connect(DB_PATH)
    try:
        tables = pd.read_sql_query(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name", conn
        )
        print("=== CAC BANG ===")
        print(tables.to_string(index=False))

        for table in ("symbols", "universe", "daily_stock", "index_daily", "collection_log"):
            print(f"\n=== COT BANG {table} ===")
            schema = conn.execute(f"PRAGMA table_info({table})").fetchall()
            print(" | ".join(row[1] for row in schema))

        symbol_summary = pd.read_sql_query(
            "SELECT exchange, COUNT(*) AS total, "
            "SUM(CASE WHEN sector IS NOT NULL AND sector <> '' THEN 1 ELSE 0 END) AS with_sector "
            "FROM symbols GROUP BY exchange ORDER BY exchange",
            conn,
        )
        print("\n=== SYMBOLS THEO SAN ===")
        print(symbol_summary.to_string(index=False))

        print("\n=== 10 DONG DAILY_STOCK MOI NHAT ===")
        sample = pd.read_sql_query(
            "SELECT symbol, trade_date, open, high, low, close, volume, value, "
            "f_net_val, f_missing, source FROM daily_stock "
            "ORDER BY trade_date DESC, symbol LIMIT 10",
            conn,
        )
        print(sample.to_string(index=False))

        print("\n=== CHI SO SAN ===")
        indices = pd.read_sql_query(
            "SELECT index_id, COUNT(*) AS sessions, MIN(trade_date) AS first_date, "
            "MAX(trade_date) AS last_date FROM index_daily GROUP BY index_id ORDER BY index_id",
            conn,
        )
        print(indices.to_string(index=False))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
