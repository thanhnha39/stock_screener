"""Backfill VNINDEX, HNXINDEX va UPCOMINDEX vao index_daily/daily_stock."""
from __future__ import annotations

import argparse
from datetime import timedelta

import _common  # noqa: E402
from screener.ingest.collector import Collector  # noqa: E402
from screener.timeutil import now_vn  # noqa: E402


def main(sessions: int = 50) -> None:
    if sessions < 1:
        raise ValueError("--sessions phai >= 1")
    settings = _common.get_settings()
    db = _common.get_db(settings)
    try:
        d_to = now_vn().date()
        d_from = d_to - timedelta(days=max(45, sessions * 2 + 10))
        collector = Collector(db, _common.build_chain(settings), False)
        for index_id in ("VNINDEX", "HNXINDEX", "UPCOMINDEX"):
            count = collector.fetch_index(index_id, d_from, d_to, "index_backfill")
            print(f"{index_id}: {count} phien ({d_from} -> {d_to})")
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sessions", type=int, default=50)
    args = parser.parse_args()
    main(args.sessions)
