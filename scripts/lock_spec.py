"""Validate and freeze the patched SPEC v1 configuration."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import subprocess
from datetime import datetime
from pathlib import Path

import yaml


REQUIRED = {
    "evaluation.primary_portfolio",
    "evaluation.secondary_portfolio",
    "evaluation.non_overlapping_ic",
    "evaluation.attrition",
}


def _get(data: dict, dotted: str):
    value = data
    for key in dotted.split("."):
        value = value[key]
    return value


def require_lock(lock_path: Path = Path("config/spec_v1.lock.json"),
                 source: Path = Path("config/spec_v1.yaml")) -> dict:
    """Reject evaluation when the configuration or data lock is missing/stale."""
    if not lock_path.is_file():
        raise RuntimeError("SPEC lock missing")
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    if lock.get("sha256") != hashlib.sha256(source.read_bytes()).hexdigest():
        raise RuntimeError("SPEC configuration differs from lock")
    if not lock.get("data", {}).get("sha256"):
        raise RuntimeError("SPEC data fingerprint missing")
    return lock


def main() -> None:
    source = Path("config/spec_v1.yaml")
    raw = source.read_bytes()
    cfg = yaml.safe_load(raw)
    missing = [key for key in REQUIRED if _get(cfg, key) is None]
    if missing:
        raise SystemExit(f"SPEC missing required keys: {missing}")
    digest = hashlib.sha256(raw).hexdigest()
    db_path = Path(os.getenv("SCREENER_DB") or "data/screener.db")
    if not db_path.exists():
        raise SystemExit(f"Database not found: {db_path}")
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute("SELECT symbol,trade_date,source,close,volume,value,f_net_val,f_missing FROM daily_stock WHERE source='ssi' ORDER BY symbol,trade_date,source")
        data_hash = hashlib.sha256()
        count, first, last = 0, None, None
        for row in rows:
            data_hash.update((json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8"))
            count += 1
            first = min(first, row[1]) if first else row[1]
            last = max(last, row[1]) if last else row[1]
    finally:
        conn.close()
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=False)
    lock = {
        "spec_version": cfg.get("spec_version"),
        "locked_at": datetime.now().astimezone().isoformat(),
        "source": str(source),
        "sha256": digest,
        "data": {"database": str(db_path), "rows": count, "first_date": first, "last_date": last, "sha256": data_hash.hexdigest()},
        "git_commit": commit.stdout.strip() if commit.returncode == 0 else None,
        "evaluation": cfg["evaluation"],
    }
    Path("config/spec_v1.lock.json").write_text(json.dumps(lock, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"SPEC v1 locked: {digest}")


if __name__ == "__main__":
    main()
