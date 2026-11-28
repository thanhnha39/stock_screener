from __future__ import annotations
import json
import sqlite3
import threading
from importlib import resources
from pathlib import Path
from typing import Iterable
import pandas as pd

TABLES = {"raw_responses", "universe", "symbols", "daily_stock", "index_daily", "collection_log", "quality_log",
          "factor_values", "scores", "ic_daily", "validation_summary", "latest_scores", "latest_factors", "historical_factors"}


class Database:
    def __init__(self, path):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._c = sqlite3.connect(self.path, check_same_thread=False)
        self._c.execute("PRAGMA journal_mode=WAL")
        self._c.executescript(resources.files("screener.store").joinpath("schema.sql").read_text(encoding="utf-8"))
        self._migrate_universe_columns()
        self._migrate_latest_scores()
        self._refresh_symbols_table()

    def _migrate_latest_scores(self) -> None:
        existing = {r[1] for r in self._c.execute("PRAGMA table_info(latest_scores)")}
        if "hist_days" not in existing:
            self._c.execute("ALTER TABLE latest_scores ADD COLUMN hist_days INTEGER")
            self._c.commit()

    def _migrate_universe_columns(self) -> None:
        existing = {r[1] for r in self._c.execute("PRAGMA table_info(universe)").fetchall()}
        for column in ("exchange", "sector", "status"):
            if column not in existing:
                self._c.execute(f"ALTER TABLE universe ADD COLUMN {column} TEXT")
        self._c.commit()

    def _refresh_symbols_table(self) -> None:
        """Keep the assignment-friendly symbols table synced from universe."""
        self._c.execute(
            """
            INSERT OR REPLACE INTO symbols(ticker, exchange, sector, status, listed_shares, asof_date, source)
            SELECT u.symbol, u.exchange, u.sector, u.status, u.listed_shares, u.asof_date, u.source
            FROM universe u
            JOIN (
                SELECT symbol, MAX(asof_date) AS asof_date
                FROM universe WHERE index_code='ALL_MARKET' GROUP BY symbol
            ) latest ON latest.symbol=u.symbol AND latest.asof_date=u.asof_date
            WHERE u.index_code='ALL_MARKET'
            """
        )
        self._c.commit()

    def upsert(self, table: str, rows: Iterable[dict]) -> int:
        """INSERT OR REPLACE - chay lai cung 1 job la idempotent (khong nhan doi du lieu)."""
        assert table in TABLES, table
        rows = list(rows)
        if not rows:
            return 0
        cols = list(rows[0])
        sql = f"INSERT OR REPLACE INTO {table}({','.join(cols)}) VALUES({','.join('?' * len(cols))})"
        with self._lock:
            self._c.executemany(sql, [tuple(r.get(c) for c in cols) for r in rows])
            self._c.commit()
            if table == "universe":
                self._refresh_symbols_table()
        return len(rows)

    def insert(self, table: str, rows: Iterable[dict]) -> int:
        assert table in TABLES, table
        rows = list(rows)
        if not rows:
            return 0
        cols = list(rows[0])
        with self._lock:
            self._c.executemany(f"INSERT INTO {table}({','.join(cols)}) VALUES({','.join('?' * len(cols))})", [tuple(r.get(c) for c in cols) for r in rows])
            self._c.commit()
        return len(rows)

    def query(self, sql: str, params: tuple = ()) -> pd.DataFrame:
        with self._lock:
            return pd.read_sql_query(sql, self._c, params=params)

    def execute(self, sql: str, params: tuple = ()) -> None:
        with self._lock:
            self._c.execute(sql, params)
            self._c.commit()

    def set_summary(self, key: str, value, ts: str) -> None:
        self.upsert("validation_summary", [dict(key=key, value=json.dumps(value, ensure_ascii=False), updated_at=ts)])

    def get_summary(self, key: str):
        df = self.query("SELECT value FROM validation_summary WHERE key=?", (key,))
        return json.loads(df.iloc[0, 0]) if len(df) else None

    def close(self):
        self._c.close()
