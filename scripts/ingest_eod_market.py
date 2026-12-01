"""Cap nhat du lieu EOD toan thi truong sau 15:15, gio Viet Nam.

Chay thu cong:
    python scripts/ingest_eod_market.py --force

Windows Task Scheduler se goi khong co --force; script tu kiem tra thu/ gio
de tranh ghi du lieu giua phien.
"""
from __future__ import annotations

import argparse
import logging
import sys
from datetime import time
from pathlib import Path

from tqdm import tqdm

import _common  # noqa: E402
from screener.ingest.collector import Collector  # noqa: E402
from screener.timeutil import now_vn  # noqa: E402


EOD_START = time(15, 15)


def configure_logging() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    Path("data").mkdir(exist_ok=True)
    log_path = Path("data") / "ingestion.log"
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    if not any(isinstance(h, logging.FileHandler) and Path(h.baseFilename) == log_path.resolve() for h in root.handlers):
        handler = logging.FileHandler(log_path, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        root.addHandler(handler)


def is_eod_window(force: bool = False) -> tuple[bool, str]:
    """Return whether the job may run, using Asia/Ho_Chi_Minh time."""
    if force:
        return True, "force"
    now = now_vn()
    if now.weekday() >= 5:
        return False, "cuoi tuan"
    if now.time() < EOD_START:
        return False, f"chua den 15:15 ({now:%H:%M})"
    return True, "eod"


def export_samples(db) -> None:
    Path("data_sample").mkdir(exist_ok=True)
    quotes = db.query(
        "SELECT symbol, trade_date, open, high, low, close, ref_price, ceiling_price, "
        "floor_price, volume, value, source FROM daily_stock "
        "WHERE symbol <> 'VNINDEX' ORDER BY trade_date DESC, symbol LIMIT 100"
    )
    quotes.to_csv("data_sample/sample_market_quotes.csv", index=False, encoding="utf-8-sig")
    foreign = db.query(
        "SELECT symbol, trade_date, f_buy_vol AS foreign_buy_vol, f_sell_vol AS foreign_sell_vol, "
        "f_net_val AS foreign_net_val, f_room AS current_room, f_missing, source FROM daily_stock "
        "WHERE symbol <> 'VNINDEX' ORDER BY trade_date DESC, symbol LIMIT 100"
    )
    foreign.to_csv("data_sample/sample_foreign_flow.csv", index=False, encoding="utf-8-sig")


def ingest_today_eod(force: bool = False, limit: int | None = None) -> dict[str, int]:
    configure_logging()
    allowed, reason = is_eod_window(force)
    now = now_vn()
    if not allowed:
        logging.info("EOD bo qua: %s (%s)", reason, now.isoformat(timespec="seconds"))
        print(f"Bo qua ingest EOD: {reason}")
        return {}

    settings = _common.get_settings()
    db = _common.get_db(settings)
    try:
        index_code = settings.get("universe.index_code", "ALL_MARKET")
        symbols = db.query(
            "SELECT symbol FROM universe WHERE index_code=? AND status='active' GROUP BY symbol ORDER BY symbol",
            (index_code,),
        )["symbol"].tolist()
        if not symbols:
            raise RuntimeError("Bảng universe đang trống; chạy scripts/sync_symbols.py trước.")
        if limit is not None:
            if limit < 1:
                raise ValueError("--limit phai >= 1")
            symbols = symbols[:limit]

        logging.info("=== BAT DAU EOD %s: %d ma ===", now.date().isoformat(), len(symbols))
        collector = Collector(
            db,
            _common.build_chain(settings),
            settings.get("factors.foreign_zero_means_missing", True),
        )

        # Chay tung ma de collector ghi raw response, daily_stock, quality_log
        # va collection_log ngay ca khi mot ma rieng le gap loi.
        recovery_days = int(settings.get("collection.eod_recovery_calendar_days", 10))
        logging.info("EOD recovery window: %d ngay lich", recovery_days)
        result: dict[str, int] = {}
        iterator = tqdm(symbols, desc="EOD SSI/NEO", unit="ma", disable=not sys.stdout.isatty())
        for symbol in iterator:
            result[symbol] = collector.daily_update(
                [symbol], index_ids=(), recovery_calendar_days=recovery_days
            ).get(symbol, 0)

        for index_id in ("VNINDEX", "HNXINDEX", "UPCOMINDEX"):
            result[f"index:{index_id}"] = collector.fetch_index(
                index_id, now.date(), now.date(), "daily"
            )

        export_samples(db)
        ok = sum(value > 0 for key, value in result.items() if not key.startswith("index:"))
        empty = sum(value == 0 for key, value in result.items() if not key.startswith("index:"))
        total_rows = sum(result.values())
        logging.info(
            "=== KET THUC EOD %s: ok=%d empty=%d rows=%d ===",
            now.date().isoformat(), ok, empty, total_rows,
        )
        today_rows = int(db.query("SELECT COUNT(*) AS n FROM daily_stock WHERE source='ssi' AND trade_date=?", (now.date().isoformat(),)).iloc[0, 0])
        if limit is None and today_rows >= 500:
            from compute_spec_scores import main as publish_scores
            publish_scores()
            logging.info("Published daily scores for %s with %d stock rows", now.date(), today_rows)
            from publish_demo_update import after_eod
            after_eod(db.path, now.date().isoformat())
        elif limit is None:
            logging.warning("Scores not published: only %d stock rows for %s", today_rows, now.date())
        fresh = set(db.query("SELECT DISTINCT symbol FROM daily_stock WHERE trade_date=? AND source IN ('ssi','neo')", (now.date().isoformat(),))["symbol"])
        target_count = len(fresh.intersection(symbols))
        historical_only = sum(value > 0 and symbol not in fresh for symbol, value in result.items() if not symbol.startswith("index:"))
        logging.info("EOD target coverage %s: present=%d/%d historical_only=%d empty_or_failed=%d", now.date(), target_count, len(symbols), historical_only, empty)
        print(f"EOD {now.date()}: target={target_count}/{len(symbols)}; historical_only={historical_only}; empty_or_failed={empty}; processed_rows={total_rows:,}")
        return result
    except Exception:
        logging.exception("EOD that bai")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Cap nhat EOD toan thi truong")
    parser.add_argument("--force", action="store_true", help="Bo qua kiem tra 15:15 va thu trong tuan de test thu cong")
    parser.add_argument("--limit", type=int, help="Chi test N ma dau tien; Task Scheduler khong dung tham so nay")
    args = parser.parse_args()
    ingest_today_eod(force=args.force, limit=args.limit)

