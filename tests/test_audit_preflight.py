"""Preflight checks before the user resolves locked specification discrepancies."""
import json,sqlite3,sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from check_consistency import fingerprint_matches
from audit_data_snapshot import digest_rows


def test_fingerprint_negative_62800_is_not_62799():
    original={'rows':62799,'first_date':'2026-07-30','last_date':'2026-11-17','sha256':'a'}
    assert not fingerprint_matches(original,{**original,'rows':62800})


def test_equal_row_counts_do_not_hide_changed_values():
    base={'rows':1,'first_date':'2026-11-17','last_date':'2026-11-17','sha256':'a'}
    assert not fingerprint_matches(base,{**base,'sha256':'b'})


def test_matching_fingerprint_ignores_location_only():
    base={'rows':1,'first_date':'2026-11-17','last_date':'2026-11-17','sha256':'a'}
    assert fingerprint_matches({**base,'database':'a.db'},{**base,'database':'b.db'})


def test_reconstructed_snapshot_really_matches_lock():
    root=Path(__file__).resolve().parents[1]
    path=root/'data/snapshots/market_data_2026-11-17.db'
    if not path.exists():pytest.skip('Local reconstructed snapshot is not distributed in Git')
    lock=json.loads((root/'config/spec_v1_1.lock.json').read_text())
    c=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)
    try:
        assert fingerprint_matches(lock['data'],digest_rows(c,lock['data']['asof']))
        with pytest.raises(sqlite3.OperationalError):c.execute('DELETE FROM daily_stock')
    finally:c.close()
