from datetime import datetime

from screener.timeutil import VN_TZ

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ingest_eod_market


def test_eod_window_skips_weekend_and_before_cutoff(monkeypatch):
    monkeypatch.setattr(
        ingest_eod_market,
        "now_vn",
        lambda: datetime(2026, 11, 17, 15, 14, tzinfo=VN_TZ),
    )
    assert ingest_eod_market.is_eod_window() == (False, "chua den 15:15 (15:14)")

    monkeypatch.setattr(
        ingest_eod_market,
        "now_vn",
        lambda: datetime(2026, 11, 21, 15, 20, tzinfo=VN_TZ),
    )
    assert ingest_eod_market.is_eod_window() == (False, "cuoi tuan")


def test_eod_window_allows_after_cutoff(monkeypatch):
    monkeypatch.setattr(
        ingest_eod_market,
        "now_vn",
        lambda: datetime(2026, 11, 17, 15, 20, tzinfo=VN_TZ),
    )
    assert ingest_eod_market.is_eod_window() == (True, "eod")
