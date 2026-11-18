"""Tao CSDL demo tu du lieu MO PHONG (is_simulated) de chay API/dashboard khong can khoa.  python scripts/make_demo_db.py"""
import _common  # noqa
import argparse
import pandas as pd
from screener.pipeline import compute_and_store, validate_and_store
from screener.simdata import make_sim_panel
from screener.store.db import Database
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="data/demo.db"); ap.add_argument("--alpha", type=float, default=0.003)
a = ap.parse_args()
S = _common.get_settings()
panel, idx = make_sim_panel(planted_alpha=a.alpha)
db = Database(a.out)
rows = panel.drop(columns=["is_simulated", "listed_shares"]).assign(source="sim", collection_mode="sim", collected_at="SIMULATED")
db.upsert("daily_stock", rows.astype(object).where(rows.notna(), None).to_dict("records"))
db.upsert("universe", [dict(index_code="SIM", symbol=s, asof_date="2026-11-13", listed_shares=float(v), source="sim") for s, v in panel.groupby("symbol")["listed_shares"].first().items()])
cfg = dict(S.raw); cfg["universe"] = {**cfg["universe"], "min_avg_value_20d": 1e8}
from screener.store.loaders import load_panel
p = load_panel(db, prefer=["sim"])
wide = compute_and_store(db, p, idx, cfg)
validate_and_store(db, wide, p, cfg)
print("Demo DB:", a.out, "| chay API:  SCREENER_DB=", a.out, " uvicorn screener.api.main:app")
