from pathlib import Path

import pytest

from scripts.lock_spec import require_lock


def test_evaluation_rejects_missing_lock(tmp_path):
    source = tmp_path / "spec.yaml"
    source.write_text("spec_version: 1", encoding="utf-8")
    with pytest.raises(RuntimeError, match="lock missing"):
        require_lock(tmp_path / "missing.json", source)
