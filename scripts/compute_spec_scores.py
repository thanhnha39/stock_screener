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
        # Stock observations can arrive before the corresponding index row.
        # Keep those sessions in the operational panel; index factors stay null
        # until their source data arrives rather than crashing publication.
        calendar = sorted(set(db.query("SELECT DISTINCT trade_date FROM index_daily")["trade_date"]) | set(panel["trade_date"]))
        indices = {}
        for exchange, index_id in spec["board_index"].items():
            rows = db.query("SELECT trade_date,index_value FROM index_daily WHERE index_id=? ORDER BY trade_date", (index_id,))
            indices[exchange] = rows.set_index("trade_date")["index_value"] if not rows.empty else None
        factors = compute_spec_factors(panel, indices, calendar, spec)
        scores = score_spec_all(factors, spec)
        from screener.store.history import store_factor_history
        stored = store_factor_history(db, factors)
        print(f"Stored {stored:,} historical factor rows.")
        latest_date = panel["trade_date"].max()
        latest = scores[scores["trade_date"].eq(latest_date)]
        stock_count = panel[panel["trade_date"].eq(latest_date)]["symbol"].nunique()
        # Publish the latest complete EOD snapshot in one SQLite transaction.
        if not latest.empty and stock_count >= 500:
            columns = {"G_momentum": "g_momentum", "G_liquidity": "g_liquidity",
                       "G_foreign": "g_foreign", "G_supply_demand": "g_supply_demand"}
            snapshot = latest.rename(columns=columns)[[
                "symbol", "trade_date", "exchange", "sector", "eligible", "exclusion_reason",
                "composite", "pct", "regime", *columns.values(), "avg_value_20d", "hist_days", "mom_20", "explanation"
            ]]
            import sqlite3
            with sqlite3.connect(db.path) as conn:
                selected_factors = factors[factors["trade_date"].eq(latest_date)]
                factor_columns = ["symbol", "trade_date", "exchange", "sector", "row_present", "hist_days",
                                  "avg_value_20d", "zero_vol_20", "n_locked_20", "flag_exrights_suspect",
                                  "mom_20", "rel_mom_20", "sharpe_20", "liq_value_20", "vol_surge_20",
                                  "amihud_20", "fnet_5", "fnet_10", "fbuy_days_10", "clv_5", "bp_5"]
                conn.execute("DELETE FROM latest_factors")
                conn.executemany(
                    f"INSERT INTO latest_factors({','.join(factor_columns)}) VALUES ({','.join('?' for _ in factor_columns)})",
                    [tuple(None if __import__('pandas').isna(x) else x for x in row)
                     for row in selected_factors[factor_columns].itertuples(index=False, name=None)],
                )
                conn.execute("DELETE FROM latest_scores")
                conn.executemany(
                    "INSERT INTO latest_scores(symbol,trade_date,exchange,sector,eligible,exclusion_reason,composite,pct,regime,g_momentum,g_liquidity,g_foreign,g_supply_demand,avg_value_20d,hist_days,mom_20,explanation) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    [tuple(None if __import__('pandas').isna(x) else x for x in row)
                     for row in snapshot.itertuples(index=False, name=None)],
                )
        elif not latest.empty:
            print(f"Phien {latest_date} moi co {stock_count} ma; giu bang xep hang da cong bo truoc do.")
        Path("reports").mkdir(exist_ok=True)
        factors.to_csv("reports/spec_factors_latest.csv", index=False, encoding="utf-8-sig")
        scores.to_csv("reports/spec_scores_latest.csv", index=False, encoding="utf-8-sig")
        print(f"Da tinh {len(factors):,} dong factors va {len(scores):,} dong scores.")
        print(latest[latest["eligible"]].head(10)[["trade_date", "symbol", "exchange", "composite", "pct", "label"]].to_string(index=False))
    finally:
        db.close()


if __name__ == "__main__":
    main()
