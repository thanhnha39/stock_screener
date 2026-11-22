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

DATA_FIELDS = "symbol,trade_date,source,open,high,low,close,close_adj,ref_price,volume,value,deal_val,f_net_val,f_missing"
LOCKED_SCOPE = ("config/spec_v1.yaml", "src/screener/factors/spec_v1.py",
                "src/screener/scoring/spec_v1.py", "src/screener/validation/spec_v11.py",
                "src/screener/validation/ic.py", "src/screener/store/loaders.py")


def recorded_gate_checks(lock: dict, source: Path) -> dict:
    """Execute at evaluation time only, never while serving a dashboard."""
    config_matches = lock.get("sha256") == hashlib.sha256(source.read_bytes()).hexdigest()
    data = lock.get("data", {})
    data_matches = bool(data.get("sha256")) and fingerprint(Path(data["database"]), data["asof"]) == data
    scope_matches = True
    for name in LOCKED_SCOPE:
        tagged = subprocess.run(["git", "show", f"{lock['tag']}:{name}"], capture_output=True, check=False)
        if tagged.returncode or not Path(name).exists() or tagged.stdout != Path(name).read_bytes().replace(b"\r\n", b"\n"):
            scope_matches = False
    # Historical HEAD/tree facts are recorded for audit, not used as the gate.
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    tagged_head = subprocess.run(["git", "rev-list", "-n", "1", lock["tag"]], capture_output=True, text=True, check=True).stdout.strip()
    clean = not subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True, check=True).stdout.strip()
    return dict(config_matches=config_matches, data_matches=data_matches,
                locked_scope_matches=scope_matches, head_at_tag=head == tagged_head,
                tree_clean=clean, commit=head,
                passed=bool(config_matches and data_matches and scope_matches))


def fingerprint(db_path: Path, asof: str) -> dict:
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            f"SELECT {DATA_FIELDS} FROM daily_stock WHERE source='ssi' AND trade_date<=? "
            "ORDER BY symbol,trade_date,source", (asof,)
        )
        digest = hashlib.sha256()
        count, first, last = 0, None, None
        for row in rows:
            digest.update((json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8"))
            count += 1
            first = min(first, row[1]) if first else row[1]
            last = max(last, row[1]) if last else row[1]
        return {"database": str(db_path), "asof": asof, "rows": count,
                "first_date": first, "last_date": last, "sha256": digest.hexdigest()}
    finally:
        conn.close()


def _get(data: dict, dotted: str):
    value = data
    for key in dotted.split("."):
        value = value[key]
    return value


def require_lock(lock_path: Path = Path("config/spec_v1_1.lock.json"),
                 source: Path = Path("config/spec_v1.yaml"), *, verify_repository: bool = True) -> dict:
    """Reject evaluation when the configuration or data lock is missing/stale."""
    if not lock_path.is_file():
        raise RuntimeError("SPEC lock missing")
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    if lock.get("sha256") != hashlib.sha256(source.read_bytes()).hexdigest():
        raise RuntimeError("SPEC configuration differs from lock")
    data = lock.get("data", {})
    if not data.get("sha256"):
        raise RuntimeError("SPEC data fingerprint missing")
    if fingerprint(Path(data["database"]), data["asof"]) != data:
        raise RuntimeError("SPEC data differs from lock")
    if verify_repository:
        checks = recorded_gate_checks(lock, source)
        if not checks["passed"]:
            raise RuntimeError("Evaluation requires unchanged locked-scope files and matching data fingerprint")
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
    asof = os.getenv("SCREENER_LOCK_ASOF") or "2026-11-17"
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=False)
    lock = {
        "spec_version": cfg.get("spec_version"),
        "locked_at": datetime.now().astimezone().isoformat(),
        "source": str(source),
        "sha256": digest,
        "data": fingerprint(db_path, asof),
        "tag": "spec-v1.1-locked",
        "git_commit": commit.stdout.strip() if commit.returncode == 0 else None,
        "evaluation": cfg["evaluation"],
    }
    Path("config/spec_v1_1.lock.json").write_text(json.dumps(lock, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"SPEC v1 locked: {digest}")


if __name__ == "__main__":
    main()
