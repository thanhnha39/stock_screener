"""Chay pipeline dq -> features -> score va ghi cac quyet dinh vao runs."""
from __future__ import annotations

import json
import sys
import uuid
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

import _common  # noqa: E402
from screener.factors.spec_v1 import compute_spec_factors  # noqa: E402
from screener.quality.checks import check_daily, coverage  # noqa: E402
from screener.scoring.spec_v1 import score_spec_all  # noqa: E402
from screener.store.loaders import load_panel  # noqa: E402
from screener.timeutil import now_vn  # noqa: E402
from screener.utils.logger import get_logger  # noqa: E402


def _write_csv(df: pd.DataFrame, name: str) -> None:
    Path("reports").mkdir(exist_ok=True)
    df.to_csv(Path("reports") / name, index=False, encoding="utf-8-sig")


def detect_foreign_incident_days(db, cfg: dict) -> pd.DataFrame:
    """Detect incidents from f_missing in the daily value-ranked top 50.

    The incident test deliberately does not require a 20-session history. It
    uses the actual daily ``value`` field, as required by SPEC v1, so the
    first sessions are not incorrectly classified because AvgVal_20 is NaN.
    """
    rows = db.query(
        "SELECT trade_date, symbol, value, f_missing FROM daily_stock "
        "WHERE source='ssi' AND symbol NOT LIKE 'VN%INDEX'"
    )
    if rows.empty:
        return pd.DataFrame(columns=["trade_date", "top_n", "top_count", "missing_count", "missing_share", "incident", "method"])
    top_n = int(cfg["foreign"].get("incident_top_n", 50))
    share_cut = float(cfg["foreign"].get("incident_share", 0.80))
    min_stocks = int(cfg["foreign"].get("incident_min_stocks", 30))
    records = []
    for _, day in rows.groupby("trade_date"):
        day = day.dropna(subset=["value"]).sort_values("value", ascending=False).head(top_n)
        top_count = len(day)
        missing_count = int(pd.to_numeric(day["f_missing"], errors="coerce").fillna(1).eq(1).sum())
        missing_share = missing_count / top_count if top_count else 0.0
        records.append({
            "trade_date": str(day["trade_date"].iloc[0]) if top_count else str(_),
            "top_n": top_n,
            "top_count": top_count,
            "missing_count": missing_count,
            "missing_share": missing_share,
            "incident": int(top_count >= min_stocks and missing_share >= share_cut),
            "method": "daily_value_top50_f_missing",
        })
    return pd.DataFrame(records).sort_values("trade_date").reset_index(drop=True)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    started = now_vn()
    logger = get_logger("dq")
    run_id = f"{started.strftime('%Y%m%dT%H%M%S%z')}-{uuid.uuid4().hex[:8]}"
    settings = _common.get_settings()
    db = _common.get_db(settings)
    try:
        with open("config/spec_v1.yaml", encoding="utf-8") as handle:
            cfg = yaml.safe_load(handle)
        raw = db.query("SELECT * FROM daily_stock WHERE source='ssi'")
        logger.info("DQ started: database=%s rows=%d", db.path, len(raw))
        calendar = db.query(
            "SELECT DISTINCT trade_date FROM index_daily ORDER BY trade_date"
        )["trade_date"].tolist()
        clean, issues = check_daily(raw)
        cov = coverage(clean, calendar)
        issue_counts = (
            issues.groupby("kind", as_index=False).size().rename(columns={"size": "rows"})
            if not issues.empty else pd.DataFrame(columns=["kind", "rows"])
        )
        _write_csv(issue_counts, "dq_issue_counts.csv")
        _write_csv(cov, "dq_coverage.csv")
        summary = pd.DataFrame([
            {"metric": "raw_rows", "value": len(raw)},
            {"metric": "clean_rows", "value": len(clean)},
            {"metric": "issue_rows", "value": len(issues)},
            {"metric": "symbols", "value": raw["symbol"].nunique() if not raw.empty else 0},
            {"metric": "calendar_days", "value": len(calendar)},
        ])
        _write_csv(summary, "dq_summary.csv")

        panel = load_panel(db)
        indices = {}
        for exchange, index_id in cfg["board_index"].items():
            rows = db.query(
                "SELECT trade_date,index_value FROM index_daily WHERE index_id=? ORDER BY trade_date",
                (index_id,),
            )
            indices[exchange] = rows.set_index("trade_date")["index_value"] if not rows.empty else None
        factors = compute_spec_factors(panel, indices, calendar, cfg)
        scores = score_spec_all(factors, cfg)
        factors.to_csv("reports/dq_features_latest.csv", index=False, encoding="utf-8-sig")
        scores.to_csv("reports/dq_scores_latest.csv", index=False, encoding="utf-8-sig")

        pair = factors[["mom_20", "rel_mom_20"]].dropna()
        corr = float(pair["mom_20"].corr(pair["rel_mom_20"])) if len(pair) > 1 else np.nan
        rel_dropped = int(np.isfinite(corr) and abs(corr) > float(cfg["factors"]["rel_mom_drop_corr"]))
        incidents = detect_foreign_incident_days(db, cfg)
        _write_csv(incidents, "dq_foreign_incident_days.csv")
        for row in incidents.itertuples(index=False):
            db.execute(
                "INSERT OR REPLACE INTO foreign_incident_days VALUES (?,?,?,?,?,?,?,?)",
                (row.trade_date, row.top_n, row.top_count, row.missing_count,
                 row.missing_share, row.incident, row.method, now_vn().isoformat()),
            )
        incident_days = int(incidents["incident"].sum()) if not incidents.empty else 0
        total_days = int(len(incidents))
        incident_share = incident_days / total_days if total_days else 0.0
        foreign_enabled = int(incident_share <= float(cfg["foreign"]["disable_if_incident_days_share_gt"]))

        scored = scores.dropna(subset=["composite"]).copy()
        top20 = []
        for _, day in scored.groupby("trade_date"):
            cutoff = day["composite"].quantile(1 - float(cfg["evaluation"]["top_fraction"]))
            top20.append(day.assign(top20=day["composite"] >= cutoff))
        top = pd.concat(top20, ignore_index=True) if top20 else scored.assign(top20=False)
        all_3g = float((scored["regime"] == "3G").mean()) if len(scored) else np.nan
        top_3g = float((top.loc[top["top20"], "regime"] == "3G").mean()) if top["top20"].any() else np.nan
        delta = top_3g - all_3g if np.isfinite(all_3g) and np.isfinite(top_3g) else np.nan
        regime_norm = int(np.isfinite(delta) and abs(delta) > float(cfg["regime"]["balance_threshold"]))

        finished = now_vn()
        db.execute(
            "INSERT OR REPLACE INTO runs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (run_id, started.isoformat(), finished.isoformat(), "dq_features_score", str(db.path),
             corr, rel_dropped, incident_days, total_days, incident_share, foreign_enabled,
             all_3g, top_3g, delta, regime_norm, len(raw), len(factors), len(scores),
             int(scores["eligible"].sum()) if "eligible" in scores else 0, "success",
             json.dumps({"database": str(db.path), "config": "config/spec_v1.yaml"}, ensure_ascii=False)),
        )
        report = [
            "# Data quality summary", "", f"- Run: `{run_id}`", f"- Database: `{db.path}`",
            f"- Raw rows: **{len(raw):,}**; issues: **{len(issues):,}**; clean rows: **{len(clean):,}**",
            f"- Factors: **{len(factors):,}**; scores: **{len(scores):,}**",
            "", "## Automatic decisions", "",
            f"- `rel_mom_dropped`: **{rel_dropped}** (corr={corr:.4f} if available)",
            f"- `foreign_group_enabled`: **{foreign_enabled}** (incident_days={incident_days}/{total_days}, share={incident_share:.2%})",
            f"- `regime_normalization`: **{regime_norm}** (3G delta={delta:.2%} if available)",
            "", "## Outputs", "", "- `reports/dq_*.csv`", "- `reports/dq_features_latest.csv`", "- `reports/dq_scores_latest.csv`",
        ]
        Path("reports/dq_summary.md").write_text("\n".join(report), encoding="utf-8")
        logger.info("DQ/features/score completed: factors=%d scores=%d eligible=%d", len(factors), len(scores), int(scores["eligible"].sum()))
        print("DQ -> features -> score hoàn tất")
        print(f"run_id={run_id}")
        print(f"rel_mom_dropped={rel_dropped}; foreign_group_enabled={foreign_enabled}; regime_normalization={regime_norm}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
