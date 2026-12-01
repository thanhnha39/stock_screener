"""Retry chi cac ma chua co du lieu EOD cua ngay gan nhat."""
from __future__ import annotations

import argparse
import logging
from datetime import date, timedelta
from pathlib import Path

from tqdm import tqdm

import _common  # noqa: E402
from screener.ingest.collector import Collector  # noqa: E402
from screener.timeutil import now_vn  # noqa: E402
from ingest_eod_market import configure_logging  # noqa: E402


def main(target: str | None = None) -> None:
    configure_logging()
    settings = _common.get_settings()
    db = _common.get_db(settings)
    try:
        target_date = date.fromisoformat(target) if target else now_vn().date()
        symbols = db.query(
            "SELECT ticker FROM symbols WHERE lower(status)='active' ORDER BY ticker"
        )["ticker"].tolist()
        have = set(db.query(
            "SELECT DISTINCT symbol FROM daily_stock WHERE trade_date=? AND source='ssi'",
            (target_date.isoformat(),),
        )["symbol"].tolist())
        missing = [symbol for symbol in symbols if symbol not in have]
        print(f"Ngay {target_date}: da co {len(have)}/{len(symbols)}, retry {len(missing)} ma.")
        collector = Collector(db, _common.build_chain(settings), settings.get("factors.foreign_zero_means_missing", True))
        recovery_days = int(settings.get("collection.eod_recovery_calendar_days", 10))
        result = {symbol: collector.fetch_symbol(symbol, target_date - timedelta(days=recovery_days), target_date, "daily")
                  for symbol in tqdm(missing, desc="Retry EOD missing", unit="ma")}
        for index_id in ("VNINDEX", "HNXINDEX", "UPCOMINDEX"):
            collector.fetch_index(index_id, target_date, target_date, "daily")
        have_after = set(db.query("SELECT DISTINCT symbol FROM daily_stock WHERE trade_date=? AND source IN ('ssi','neo')", (target_date.isoformat(),))["symbol"].tolist())
        recovered = len(have_after.intersection(missing))
        logging.info("Retry EOD %s: missing=%d recovered=%d", target_date, len(missing), recovered)
        today_rows = int(db.query("SELECT COUNT(*) AS n FROM daily_stock WHERE source='ssi' AND trade_date=?", (target_date.isoformat(),)).iloc[0, 0])
        if target_date == now_vn().date() and today_rows >= 500:
            from compute_spec_scores import main as publish_scores
            publish_scores()
            from publish_demo_update import after_eod
            after_eod(db.path, target_date.isoformat())
        print(f"Retry hoàn tất: {recovered}/{len(missing)} mã đã có dữ liệu trả về.")
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", help="YYYY-MM-DD; mac dinh la ngay hien tai")
    args = parser.parse_args()
    main(args.date)
