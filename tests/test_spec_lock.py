from pathlib import Path
import hashlib
import json
import sqlite3

import pytest

from scripts.lock_spec import fingerprint, require_lock


def test_evaluation_rejects_missing_lock(tmp_path):
    source = tmp_path / "spec.yaml"
    source.write_text("spec_version: 1", encoding="utf-8")
    with pytest.raises(RuntimeError, match="lock missing"):
        require_lock(tmp_path / "missing.json", source)


def test_data_lock_detects_old_mutation_but_ignores_new_sessions(tmp_path):
    db = tmp_path / "market.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE daily_stock(symbol TEXT,trade_date TEXT,source TEXT,open REAL,high REAL,low REAL,close REAL,close_adj REAL,ref_price REAL,volume REAL,value REAL,deal_val REAL,f_net_val REAL,f_missing INTEGER)")
    conn.execute("INSERT INTO daily_stock(symbol,trade_date,source,close) VALUES('AAA','2024-01-02','ssi',100)")
    conn.commit()
    data = fingerprint(db, "2024-01-02")
    source = tmp_path / "spec.yaml"
    source.write_text("spec_version: 1.1", encoding="utf-8")
    lock = tmp_path / "lock.json"
    lock.write_text(json.dumps({"sha256": hashlib.sha256(source.read_bytes()).hexdigest(), "data": data}), encoding="utf-8")
    conn.execute("INSERT INTO daily_stock(symbol,trade_date,source,close) VALUES('AAA','2024-01-03','ssi',101)")
    conn.commit()
    require_lock(lock, source, verify_repository=False)
    conn.execute("UPDATE daily_stock SET close=99 WHERE trade_date='2024-01-02'")
    conn.commit()
    conn.close()
    with pytest.raises(RuntimeError, match="data differs"):
        require_lock(lock, source, verify_repository=False)
