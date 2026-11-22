"""Read-only provenance audit; does not run any return evaluation."""
import hashlib
import json
import sqlite3
from pathlib import Path
from lock_spec import fingerprint, recorded_gate_checks

def digest_table(connection, table):
    columns = [r[1] for r in connection.execute(f"PRAGMA table_info({table})")]
    rows = connection.execute(f"SELECT * FROM {table} ORDER BY " + ",".join(columns)).fetchall()
    return hashlib.sha256(json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()

def main():
    report = Path("reports/spec_v11_evaluation.json")
    lock = json.loads(Path("config/spec_v1_1.lock.json").read_text(encoding="utf-8"))
    connection = sqlite3.connect(lock["data"]["database"])
    before = {"report": hashlib.sha256(report.read_bytes()).hexdigest(),
              "ic_daily": digest_table(connection, "ic_daily"),
              "validation_summary": digest_table(connection, "validation_summary")}
    checks = recorded_gate_checks(lock, Path("config/spec_v1.yaml"))
    actual = fingerprint(Path(lock["data"]["database"]), lock["data"]["asof"])
    after = {"report": hashlib.sha256(report.read_bytes()).hexdigest(),
             "ic_daily": digest_table(connection, "ic_daily"),
             "validation_summary": digest_table(connection, "validation_summary")}
    assert before == after
    output = {"primary_unchanged": True, "before": before, "after": after,
              "checks": checks, "expected_data": lock["data"], "actual_data": actual,
              "supplementary_computation": "blocked: original locked data/scope no longer match"}
    Path("reports/validation_extension_audit.json").write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(json.dumps(output, indent=2))

if __name__ == "__main__":
    main()
