"""One-shot SPEC v1.1 evaluation; refuses stale data or an unlocked Git tree."""
from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

import _common
from lock_spec import require_lock, recorded_gate_checks
from screener.factors.spec_v1 import compute_spec_factors
from screener.scoring.spec_v1 import score_spec_all
from screener.store.loaders import load_panel
from screener.validation.ic import summarize_ic
from screener.validation.spec_v11 import clean_forward_windows, forward_windows


def main() -> None:
    output = Path("reports/spec_v11_evaluation.json")
    if output.exists():
        raise RuntimeError("Evaluation output already exists; preserve the first result")
    recorded_lock = json.loads(Path("config/spec_v1_1.lock.json").read_text(encoding="utf-8"))
    checks = recorded_gate_checks(recorded_lock, Path("config/spec_v1.yaml"))
    run_id = "evaluation-" + uuid.uuid4().hex
    started = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).isoformat()
    with sqlite3.connect(recorded_lock["data"]["database"]) as connection:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(runs)")}
        for name, kind in (("lock_checks", "TEXT"), ("exploratory", "INTEGER"), ("git_commit", "TEXT")):
            if name not in columns:
                connection.execute(f"ALTER TABLE runs ADD COLUMN {name} {kind}")
        connection.execute("INSERT INTO runs(run_id,started_at,pipeline,db_path,status,lock_checks,exploratory,git_commit) VALUES (?,?,?,?,?,?,?,?)",
                           (run_id, started, "evaluation_spec_v11", recorded_lock["data"]["database"],
                            "gate_passed" if checks["passed"] else "gate_failed", json.dumps(checks), 0, checks["commit"]))
    lock = require_lock()
    asof = lock["data"]["asof"]
    cfg = yaml.safe_load(Path("config/spec_v1.yaml").read_text(encoding="utf-8"))
    db = _common.get_db(_common.get_settings())
    try:
        panel = load_panel(db)
        panel = panel[panel["trade_date"] <= asof].copy()
        calendar = db.query("SELECT DISTINCT trade_date FROM index_daily WHERE trade_date<=? ORDER BY trade_date", (asof,))["trade_date"].tolist()
        indices = {}
        for board, index_id in cfg["board_index"].items():
            frame = db.query("SELECT trade_date,index_value FROM index_daily WHERE index_id=? AND trade_date<=? ORDER BY trade_date", (index_id, asof))
            indices[board] = frame.set_index("trade_date")["index_value"] if len(frame) else pd.Series(dtype=float)
        factors = compute_spec_factors(panel, indices, calendar, cfg)
        scores = score_spec_all(factors, cfg)
        scores = scores[scores["eligible"] & scores["composite"].notna()]
        horizon = int(cfg["evaluation"]["primary"]["horizon"])
        windows = forward_windows(panel, calendar, horizon)
        joined = scores.merge(clean_forward_windows(windows), on=["symbol", "trade_date", "exchange"], how="left")
        eligible_days = calendar[25:-(horizon + 1)]
        joined = joined[joined["trade_date"].isin(eligible_days)]
        daily = []
        for day, group in joined.groupby("trade_date"):
            good = group.dropna(subset=["future_return"])
            if len(good) < cfg["evaluation"]["min_stocks_ic"]:
                continue
            cutoff = group["composite"].quantile(.8)
            daily.append({"trade_date": day, "ic": good["composite"].corr(good["future_return"], method="spearman"),
                          "n": len(good), "attrition_count": int(group["missing_future_price"].sum()),
                          "event_excluded": int(group["future_price_event"].sum()),
                          "top20_return": float(good.loc[good["composite"] >= cutoff, "future_return"].mean()),
                          "equal_weight_return": float(good["future_return"].mean())})
        frame = pd.DataFrame(daily)
        result = {"lock_tag": lock["tag"], "data_sha256": lock["data"]["sha256"],
                  "run": {"run_id": run_id, "created_at": started, "exploratory": False,
                          "lock_checks": checks, "commit": checks["commit"]},
                  "primary": summarize_ic(frame[["ic"]], horizon) if len(frame) else {"n_days": 0},
                  "daily": json.loads(frame.to_json(orient="records"))}
        output.parent.mkdir(exist_ok=True)
        output.write_text(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")
        with sqlite3.connect(lock["data"]["database"]) as connection:
            connection.execute("UPDATE runs SET finished_at=?,status='success' WHERE run_id=?",
                               (datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).isoformat(), run_id))
        print(f"Saved {output}; days={len(frame)}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
