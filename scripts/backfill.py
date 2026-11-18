"""Backfill lich su gia va dong tien ngoai cho toan bo universe.

Vi du: python scripts/backfill.py --sessions 30
"""
from __future__ import annotations

import argparse
import logging
from datetime import timedelta
from pathlib import Path

from tqdm import tqdm

import _common  # noqa: E402
from screener.ingest.collector import Collector  # noqa: E402
from screener.timeutil import now_vn  # noqa: E402


def backfill(sessions: int) -> dict[str, int]:
    if sessions < 1:
        raise ValueError("--sessions phai >= 1")
    S = _common.get_settings()
    db = _common.get_db(S)
    logging.basicConfig(filename=str(Path("data") / "ingestion.log"), level=logging.INFO,
                        format="%(asctime)s [%(levelname)s] %(message)s")
    try:
        universe_code = S.get("universe.index_code", "ALL_MARKET")
        symbols = db.query(
            "SELECT symbol FROM universe WHERE index_code=? AND status='active' GROUP BY symbol ORDER BY symbol",
            (universe_code,),
        )["symbol"].tolist()
        if not symbols:
            raise RuntimeError("Bảng universe đang trống; chạy scripts/sync_symbols.py trước.")

        # 2 calendar days/session + buffer cho cuối tuần và ngày lễ.
        calendar_days = max(45, sessions * 2 + 10)
        d_to = now_vn().date()
        d_from = d_to - timedelta(days=calendar_days)
        collector = Collector(db, _common.build_chain(S), S.get("factors.foreign_zero_means_missing", True))
        print(f"Bat dau backfill toi thieu {sessions} phien cho {len(symbols)} ma ({d_from} -> {d_to})")

        result: dict[str, int] = {}
        for symbol in tqdm(symbols, desc="Backfill SSI/NEO", unit="ma"):
            result[symbol] = collector.fetch_symbol(symbol, d_from, d_to, "backfill")
        for index_id in ("VNINDEX", "VN30"):
            result[f"index:{index_id}"] = collector.fetch_index(index_id, d_from, d_to, "backfill")

        _export_samples(db)
        rows = db.query("SELECT COUNT(*) n FROM daily_stock WHERE source='ssi'").iloc[0, 0]
        dates = db.query("SELECT COUNT(DISTINCT trade_date) n FROM daily_stock WHERE source='ssi'").iloc[0, 0]
        failed = sum(value == 0 for key, value in result.items() if not key.startswith("index:"))
        print(f"Da luu {int(rows):,} dong daily_stock tren {int(dates)} ngay giao dich.")
        print(f"Ma khong co du lieu/loi: {failed}/{len(symbols)}")
        logging.info("Backfill hoan tat: sessions=%d symbols=%d rows=%d dates=%d failed=%d", sessions, len(symbols), rows, dates, failed)
        return result
    finally:
        db.close()


def _export_samples(db) -> None:
    Path("data_sample").mkdir(exist_ok=True)
    quotes = db.query(
        "SELECT symbol, trade_date, open, high, low, close, ref_price, ceiling_price, floor_price, volume, value, source "
        "FROM daily_stock WHERE symbol <> 'VNINDEX' ORDER BY trade_date DESC, symbol LIMIT 100"
    )
    quotes.to_csv("data_sample/sample_market_quotes.csv", index=False, encoding="utf-8-sig")
    foreign = db.query(
        "SELECT symbol, trade_date, f_buy_vol AS foreign_buy_vol, f_sell_vol AS foreign_sell_vol, "
        "f_net_val AS foreign_net_val, f_room AS current_room, f_missing, source FROM daily_stock "
        "WHERE symbol <> 'VNINDEX' ORDER BY trade_date DESC, symbol LIMIT 100"
    )
    foreign.to_csv("data_sample/sample_foreign_flow.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Backfill lich su toan thi truong")
    parser.add_argument("--sessions", type=int, default=30, help="So phien toi thieu (mac dinh: 30)")
    parser.add_argument("--days", type=int, help="Tuong thich lenh cu; quy doi xap xi sang so phien")
    args = parser.parse_args()
    backfill(max(1, (args.days * 5) // 7) if args.days else args.sessions)
