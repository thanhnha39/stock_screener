import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

spec = importlib.util.spec_from_file_location("gate_scope", Path(__file__).parents[1] / "scripts/lock_spec.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def test_frontend_dirty_and_different_head_do_not_fail_scoped_gate(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    source = Path("spec.yaml")
    source.write_bytes(b"rules")
    data = {"sha256": "data", "database": "unused", "asof": "2026-11-17"}
    lock = {"sha256": gate.hashlib.sha256(b"rules").hexdigest(), "data": data, "tag": "locked"}
    monkeypatch.setattr(gate, "LOCKED_SCOPE", ("spec.yaml",))
    monkeypatch.setattr(gate, "fingerprint", lambda *_: data)
    def run(args, **kwargs):
        if args[1] == "show":
            return SimpleNamespace(returncode=0, stdout=b"rules")
        return SimpleNamespace(returncode=0, stdout="frontend modified" if args[1] == "status" else "new-head" if args[1] == "rev-parse" else "old-head")
    monkeypatch.setattr(gate.subprocess, "run", run)
    checks = gate.recorded_gate_checks(lock, source)
    assert checks["passed"] and not checks["tree_clean"] and not checks["head_at_tag"]
    source.write_bytes(b"changed rules")
    assert not gate.recorded_gate_checks(lock, source)["passed"]
    source.write_bytes(b"rules")
    monkeypatch.setattr(gate, "fingerprint", lambda *_: {**data, "sha256": "different"})
    assert not gate.recorded_gate_checks(lock, source)["passed"]
