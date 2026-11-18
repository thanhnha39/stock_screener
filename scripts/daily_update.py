"""Chay moi cuoi phien (sau 15:00, vd Task Scheduler/cron 15:30):  python scripts/daily_update.py"""
import _common  # noqa
from screener.ingest.collector import Collector
S = _common.get_settings(); db = _common.get_db(S)
syms = db.query("SELECT DISTINCT symbol FROM universe WHERE index_code=?", (S.get("universe.index_code"),))["symbol"].tolist() or S.get("universe.fallback_symbols")
res = Collector(db, _common.build_chain(S), S.get("factors.foreign_zero_means_missing", True)).daily_update(syms)
print({k: v for k, v in res.items() if v == 0} or "Tat ca ma deu co du lieu")
