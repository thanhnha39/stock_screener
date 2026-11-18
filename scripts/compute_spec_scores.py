"""Tinh factors + bo loc SPEC v1 va xuat CSV de kiem tra."""
from __future__ import annotations

from pathlib import Path
import sys

import _common  # noqa: E402
from screener.factors.spec_v1 import compute_spec_factors  # noqa: E402
from screener.scoring.spec_v1 import score_spec_all  # noqa: E402
from screener.store.loaders import load_panel  # noqa: E402


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    settings = _common.get_settings()
    spec = settings.raw
    # Read SPEC v1 separately from the operational settings file.
    import yaml
    with open("config/spec_v1.yaml", encoding="utf-8") as f:
        spec = yaml.safe_load(f)
    db = _common.get_db(settings)
    try:
        panel = load_panel(db)
        if panel.empty:
            raise SystemExit("Chua co daily_stock; chay backfill truoc.")
        calendar = db.query("SELECT DISTINCT trade_date FROM index_daily ORDER BY trade_date")["trade_date"].tolist()
        indices = {}
        for exchange, index_id in spec["board_index"].items():
            rows = db.query("SELECT trade_date,index_value FROM index_daily WHERE index_id=? ORDER BY trade_date", (index_id,))
            indices[exchange] = rows.set_index("trade_date")["index_value"] if not rows.empty else None
        factors = compute_spec_factors(panel, indices, calendar, spec)
        scores = score_spec_all(factors, spec)
        Path("reports").mkdir(exist_ok=True)
        factors.to_csv("reports/spec_factors_latest.csv", index=False, encoding="utf-8-sig")
        scores.to_csv("reports/spec_scores_latest.csv", index=False, encoding="utf-8-sig")
        print(f"Da tinh {len(factors):,} dong factors va {len(scores):,} dong scores.")
        print(scores[scores["eligible"]].head(10)[["trade_date", "symbol", "exchange", "composite", "pct", "label"]].to_string(index=False))
    finally:
        db.close()


if __name__ == "__main__":
    main()
