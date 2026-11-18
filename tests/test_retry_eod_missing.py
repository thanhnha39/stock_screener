from pathlib import Path


def test_retry_script_exists_and_is_read_only_market_logic():
    text = Path("scripts/retry_eod_missing.py").read_text(encoding="utf-8")
    assert "daily_stock" in text
    assert "place_order" not in text
    assert "retry" in text.lower()
