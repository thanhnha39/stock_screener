"""Backend FastAPI (chi DOC tu SQLite). Chay: uvicorn screener.api.main:app --port 8000"""
from __future__ import annotations
import json
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from typing import Optional
import pandas as pd
import yaml
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from ..factors.factors import FACTOR_META, GROUPS, GROUP_VI, from_long
from ..scoring.scoring import score_date
from ..scoring.spec_v1 import score_spec_day
from ..settings import Settings
from ..settings import ROOT
from ..store.db import Database
from ..timeutil import today_vn

S = Settings.load()
app = FastAPI(title=S.get("project.name"), version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"], allow_headers=["*"])
DISCLAIMER = S.get("project.disclaimer")


@lru_cache(maxsize=1)
def db() -> Database:
    return Database(S.db_path)


def _rec(df: pd.DataFrame) -> list[dict]:
    return json.loads(df.to_json(orient="records"))


def _latest_date() -> Optional[str]:
    latest = db().query("SELECT MAX(trade_date) d FROM latest_scores").iloc[0, 0]
    if latest:
        return latest
    r = db().query("SELECT MAX(trade_date) d FROM scores").iloc[0, 0]
    return r


def _scoring_cfg() -> dict:
    return {**S.get("scoring", {}), "min_avg_value_20d": S.get("universe.min_avg_value_20d", 0), "min_history_days": S.get("universe.min_history_days", 60)}


@app.get("/health")
def health():
    d = db()
    last_data = d.query("SELECT MAX(trade_date) d, MAX(collected_at) c FROM daily_stock").iloc[0]
    src = d.query("SELECT source, COUNT(*) n FROM daily_stock GROUP BY source")
    latest = last_data["d"]
    age = (today_vn() - pd.Timestamp(latest).date()).days if latest else None
    state = "NO_DATA" if latest is None else ("STALE" if age is not None and age > 4 else "OK")   # >4 ngay: qua cuoi tuan+le
    return dict(state=state, latest_trade_date=latest, last_collected_at=last_data["c"], data_age_days=age,
                sources=_rec(src), latest_scored_date=_latest_date(), disclaimer=DISCLAIMER)


@app.get("/universe")
def universe():
    return _rec(db().query("SELECT * FROM universe ORDER BY asof_date DESC, symbol"))


@app.get("/rank")
def rank(date: Optional[str] = None, top: int = Query(50, le=2000), w_momentum: Optional[float] = None, w_liquidity: Optional[float] = None,
         w_foreign: Optional[float] = None, w_supply_demand: Optional[float] = None, min_value: Optional[float] = None,
         min_history: Optional[int] = None, exchange: Optional[str] = None, include_excluded: bool = False):
    """Xep hang theo ngay; trong so/bo loc tuy chinh -> tinh lai tren cat ngang cua ngay do (khong doi du lieu goc)."""
    d = date or _latest_date()
    if not d:
        raise HTTPException(404, "Chua co du lieu cham diem. Chay scripts/compute_scores.py")
    current = db().query("SELECT * FROM latest_scores WHERE trade_date=?", (d,))
    if not current.empty:
        factors = db().query("SELECT * FROM latest_factors WHERE trade_date=?", (d,))
        if factors.empty:
            raise HTTPException(503, "Chua co factors cho phien nay; chay scripts/compute_scores.py")
        cfg = deepcopy(yaml.safe_load((ROOT / "config" / "spec_v1.yaml").read_text(encoding="utf-8")))
        weights = {g: cfg["weights"][g] if value is None else value for g, value in {
            "momentum": w_momentum, "liquidity": w_liquidity,
            "foreign": w_foreign, "supply_demand": w_supply_demand,
        }.items()}
        if sum(weights.values()) <= 0:
            raise HTTPException(400, "Tong trong so phai > 0")
        cfg["weights"] = weights
        if min_value is not None:
            cfg["universe"]["min_avg_val"] = min_value
        if min_history is not None:
            cfg["universe"]["min_history"] = min_history
        current = score_spec_day(factors, cfg)
        if exchange and exchange.upper() != "ALL":
            current = current[current["exchange"].eq(exchange.upper())]
        current["score"] = current["composite"]
        current["rank"] = current["composite"].rank(ascending=False, method="min")
        current["s_momentum"] = current["G_momentum"]
        current["s_liquidity"] = current["G_liquidity"]
        current["s_foreign"] = current["G_foreign"]
        current["s_supply_demand"] = current["G_supply_demand"]
        for group in weights:
            current[f"c_{group}"] = current[f"G_{group}"].fillna(0) * weights[group]
        current["ret_20"] = current["mom_20"]
        current["excluded_reason"] = current["exclusion_reason"]
        if not include_excluded:
            current = current[current["rank"].notna()]
        return dict(date=d, weights=weights, n=int(current["rank"].notna().sum()), data=_rec(current.head(top)))
    long = db().query("SELECT symbol, trade_date, factor, value FROM factor_values WHERE trade_date=?", (d,))
    if long.empty:
        raise HTTPException(404, f"Khong co yeu to cho ngay {d}")
    wide = from_long(long)
    w = {g: v for g, v in zip(GROUPS, [w_momentum, w_liquidity, w_foreign, w_supply_demand])}
    base = _scoring_cfg().get("weights") or {g: 0.25 for g in GROUPS}
    weights = {g: (w[g] if w[g] is not None else base.get(g, 0.25)) for g in GROUPS}
    if sum(weights.values()) <= 0:
        raise HTTPException(400, "Tong trong so phai > 0")
    sc = score_date(wide, _scoring_cfg(), weights, min_value, min_history)
    uni = db().query("SELECT symbol, exchange, sector, status FROM universe WHERE index_code='ALL_MARKET'")
    if not uni.empty:
        sc = sc.merge(uni.drop_duplicates("symbol", keep="last"), on="symbol", how="left")
    # Lightweight EOD context for the dashboard KPI cards.
    px = db().query("SELECT symbol, trade_date, close, value FROM daily_stock WHERE source='ssi' ORDER BY symbol, trade_date")
    if not px.empty:
        px["close"] = pd.to_numeric(px["close"], errors="coerce")
        px["value"] = pd.to_numeric(px["value"], errors="coerce")
        px["ret_20"] = px.groupby("symbol")["close"].pct_change(20)
        px["avg_value_20d"] = px.groupby("symbol")["value"].transform(lambda s: s.rolling(20, min_periods=10).mean())
        latest_px = px[px["trade_date"].eq(d)][["symbol", "ret_20", "avg_value_20d"]]
        sc = sc.merge(latest_px, on="symbol", how="left")
    if exchange and exchange.upper() != "ALL":
        sc = sc[sc["exchange"].eq(exchange.upper())]
    if not include_excluded:
        sc = sc[sc["rank"].notna()]
    return dict(date=d, weights=weights, n=int(sc["rank"].notna().sum()), data=_rec(sc.head(top)))


@app.get("/stock/{symbol}")
def stock(symbol: str, days: int = Query(250, le=1000)):
    s = symbol.upper()
    px = db().query("SELECT trade_date, close, close_adj, volume, value, f_net_val, f_missing, source FROM daily_stock WHERE symbol=? ORDER BY trade_date DESC LIMIT ?", (s, days))
    if px.empty:
        raise HTTPException(404, f"Khong co du lieu cho {s}")
    sc = db().query("SELECT * FROM scores WHERE symbol=? ORDER BY trade_date DESC LIMIT ?", (s, days))
    if sc.empty:
        current = db().query("SELECT trade_date,composite AS score,explanation FROM latest_scores WHERE symbol=?", (s,))
        if not current.empty:
            current["rank"] = 1
            sc = current
    fv = db().query("SELECT factor, value FROM factor_values WHERE symbol=? AND trade_date=?", (s, px["trade_date"].iloc[0]))
    if fv.empty:
        latest = db().query("SELECT * FROM latest_factors WHERE symbol=?", (s,))
        if not latest.empty:
            names = ["mom_20", "rel_mom_20", "sharpe_20", "liq_value_20", "vol_surge_20", "amihud_20", "fnet_5", "fnet_10", "fbuy_days_10", "clv_5", "bp_5"]
            fv = pd.DataFrame({"factor": names, "value": [latest.iloc[0][name] for name in names]})
    return dict(symbol=s, prices=_rec(px.sort_values("trade_date")), scores=_rec(sc.sort_values("trade_date")), latest_factors=_rec(fv))


@app.get("/factors")
def factors():
    return [dict(factor=f, group=m["group"], group_vi=GROUP_VI[m["group"]], sign=m["sign"], description=m["vi"]) for f, m in FACTOR_META.items()]


@app.get("/validation")
def validation():
    report = ROOT / "reports" / "spec_v11_evaluation.json"
    if report.is_file():
        result = json.loads(report.read_text(encoding="utf-8"))
        return dict(spec_version="1.1", lock_tag=result["lock_tag"], data_sha256=result["data_sha256"],
                    ic_summary=[result["primary"]],
                    ic_daily=[{**row, "horizon": row.get("horizon", result["primary"]["horizon"])} for row in result["daily"]],
                    quantiles=None, rank_stability=None, weight_sensitivity=None)
    return dict(ic_summary=db().get_summary("ic_summary"), quantiles=db().get_summary("quantiles"), rank_stability=db().get_summary("rank_stability"),
                weight_sensitivity=db().get_summary("weight_sensitivity"), ic_daily=_rec(db().query("SELECT * FROM ic_daily ORDER BY trade_date")))


@app.get("/quality")
def quality():
    return dict(issues=_rec(db().query("SELECT kind, COUNT(*) n FROM quality_log GROUP BY kind ORDER BY n DESC")),
                collection=_rec(db().query("SELECT source, status, COUNT(*) n FROM collection_log GROUP BY source, status")),
                fallback_events=_rec(db().query("SELECT ts, job, symbol, source, status, detail FROM collection_log WHERE status IN ('fallback_used','error','failed') ORDER BY ts DESC LIMIT 100")))


@app.get("/methodology")
def methodology():
    if db().query("SELECT COUNT(*) AS n FROM latest_scores").iloc[0, 0]:
        return dict(method=[
            "SSI FastConnect v3 cung cap du lieu EOD HOSE, HNX, UPCOM; diem duoc tinh lai sau moi phien.",
            "SPEC v1.1: 11 yeu to trong 4 nhom dong luong, thanh khoan, dong tien ngoai, cung-cau.",
            "Loc thanh khoan, winsor 1/99%, z-score cat ngang va chia lai trong so khi thieu nhom.",
            "Gia close chua dieu chinh; ty le dong tien ngoai dung gia tri khop lenh cong thoa thuan neu co.",
            "Danh gia hoc thuat duoc khoa tai 17/11/2026; bang xep hang EOD tiep tuc cap nhat hang ngay."
        ], limitations=[
            "Gia chua dieu chinh theo quyen; cua so danh gia co bien dong vuot bien do duoc gan co va loai.",
            "Mot so ma thieu lich su hoac du lieu thoa thuan; khong phai khuyen nghi dau tu."
        ], config=dict(spec_version="1.1"), disclaimer=DISCLAIMER)
    return dict(
        method=["Thu du lieu EOD qua REST SSI (chinh), NEO (backup); luu JSON goc de tai lap",
                "12 yeu to trong 4 nhom; yeu to ngay t chi dung du lieu den het ngay t",
                "Cat cuc doan 1%/99%, z-score cat ngang tren tap ma du dieu kien, doi dau chi so 'cang thap cang tot'",
                "Diem nhom = TB yeu to; diem tong = tong co trong so (chia lai khi thieu nhom)",
                "Kiem chung: IC Spearman voi loi suat 1/5/10 phien sau, t-stat Newey-West, chia nhom phan vi, do on dinh, do nhay trong so"],
        limitations=["Lich su gioi han boi API; it phien thi IC kem tin cay", "Thieu/0 du lieu nuoc ngoai duoc coi la THIEU, khong phai 0",
                     "Nghia cua truong mua/ban (lenh dat hay khop) can xac minh", "Rổ lay tai mot thoi diem -> sai lech nguoi song sot",
                     "IC chong lan khi horizon > 1 phien", "Khong phai khuyen nghi dau tu; khong du bao gia"],
        config=dict(weights=S.get("scoring.weights"), universe=S.get("universe"), factors=S.get("factors")), disclaimer=DISCLAIMER)
