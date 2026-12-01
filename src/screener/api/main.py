"""Backend FastAPI (chi DOC tu SQLite). Chay: uvicorn screener.api.main:app --port 8000"""
from __future__ import annotations
import json
import os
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
from ..audit.readonly import ReadOnlyDatabase
from ..timeutil import today_vn

S = Settings.load()
app = FastAPI(title=S.get("project.name"), version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=[origin.strip() for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if origin.strip()], allow_methods=["GET"], allow_headers=["*"])
DISCLAIMER = S.get("project.disclaimer")


@lru_cache(maxsize=1)
def db() -> Database:
    return ReadOnlyDatabase(S.db_path)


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
                sources=_rec(src), latest_scored_date=_latest_date(), disclaimer=DISCLAIMER,
                data_version=os.getenv('SCREENER_DEMO_VERSION') or str(last_data['c']),
                publication=json.loads(os.environ.get('SCREENER_DEMO_COVERAGE', 'null')))


@app.get("/universe")
def universe():
    return _rec(db().query("SELECT * FROM universe ORDER BY asof_date DESC, symbol"))


@app.get("/quotes")
def quotes(date: Optional[str] = None):
    """Read price context for the ranking page without changing any factors."""
    day = date or _latest_date()
    dates = db().query("""
        SELECT trade_date FROM latest_scores
        UNION SELECT trade_date FROM historical_factors WHERE row_present=1
        UNION SELECT trade_date FROM scores
        ORDER BY trade_date DESC
    """)
    prices = db().query("""
        SELECT symbol, close, previous_close FROM (
            SELECT symbol, trade_date, close,
                   LAG(close) OVER (PARTITION BY symbol ORDER BY trade_date) AS previous_close
            FROM daily_stock WHERE source='ssi' AND trade_date <= ?
        ) WHERE trade_date = ?
    """, (day, day))
    return dict(dates=dates["trade_date"].tolist(), data=_rec(prices))


@app.get("/market")
def market(days: int = Query(60, ge=1, le=250), date: Optional[str] = None):
    """Return recent EOD index observations for the market dashboard."""
    data = db().query(
        """
        SELECT index_id, trade_date, index_value, change, ratio_change,
               total_match_val, advances, declines, no_changes, ceilings, floors, source
        FROM (
            SELECT index_id, trade_date, index_value, change, ratio_change,
                   total_match_val, advances, declines, no_changes, ceilings, floors, source,
                   ROW_NUMBER() OVER (
                       PARTITION BY index_id ORDER BY trade_date DESC
                   ) AS row_number
            FROM index_daily
            WHERE (? IS NULL OR trade_date <= ?)
        )
        WHERE row_number <= ?
        ORDER BY index_id, trade_date
        """,
        (date, date, days),
    )
    return _rec(data)


@app.get("/rank")
def rank(date: Optional[str] = None, top: int = Query(50, le=2000), w_momentum: Optional[float] = None, w_liquidity: Optional[float] = None,
         w_foreign: Optional[float] = None, w_supply_demand: Optional[float] = None, min_value: Optional[float] = None,
         min_history: Optional[int] = None, exchange: Optional[str] = None, sector: Optional[str] = None,
         include_excluded: bool = False):
    """Xep hang theo ngay; trong so/bo loc tuy chinh -> tinh lai tren cat ngang cua ngay do (khong doi du lieu goc)."""
    d = date or _latest_date()
    if not d:
        raise HTTPException(404, "Chua co du lieu cham diem. Chay scripts/compute_scores.py")
    current = db().query("SELECT * FROM latest_scores WHERE trade_date=?", (d,))
    if not current.empty:
        factors = db().query("SELECT * FROM latest_factors WHERE trade_date=?", (d,))
        if factors.empty:
            raise HTTPException(503, "Chua co factors cho phien nay; chay scripts/compute_scores.py")
    else:
        factors = db().query("SELECT * FROM historical_factors WHERE trade_date=?", (d,))
    if not factors.empty:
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
        if sector:
            current = current[current["sector"].eq(sector)]
        current["score"] = current["composite"]
        current["rank"] = current["composite"].rank(ascending=False, method="min")
        current["s_momentum"] = current["G_momentum"]
        current["s_liquidity"] = current["G_liquidity"]
        current["s_foreign"] = current["G_foreign"]
        current["s_supply_demand"] = current["G_supply_demand"]
        available_weight = sum(current[f"G_{group}"].notna() * weights[group] for group in weights)
        for group in weights:
            current[f"c_{group}"] = (current[f"G_{group}"].fillna(0) * weights[group]).div(available_weight.replace(0, float("nan")))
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
        sc = sc[sc["exchange"].eq(exchange.upper())] if "exchange" in sc else sc.iloc[0:0]
    if sector:
        sc = sc[sc["sector"].eq(sector)] if "sector" in sc else sc.iloc[0:0]
    if not include_excluded:
        sc = sc[sc["rank"].notna()]
    return dict(date=d, weights=weights, n=int(sc["rank"].notna().sum()), data=_rec(sc.head(top)))


@app.get("/stock/{symbol}")
def stock(symbol: str, days: int = Query(250, le=1000), date: Optional[str] = None):
    s = symbol.upper()
    px = db().query("""SELECT trade_date, open, high, low, close, close_adj, ref_price,
                          volume, value, f_net_val, f_missing, source FROM (
        SELECT *, ROW_NUMBER() OVER (PARTITION BY trade_date ORDER BY CASE source WHEN 'ssi' THEN 0 ELSE 1 END) AS priority
        FROM daily_stock WHERE symbol=? AND source <> 'ssi_index' AND (? IS NULL OR trade_date <= ?)
    ) WHERE priority=1 ORDER BY trade_date DESC LIMIT ?""", (s, date, date, days))
    if px.empty:
        raise HTTPException(404, f"Khong co du lieu cho {s}")
    sc = db().query("SELECT * FROM scores WHERE symbol=? AND (? IS NULL OR trade_date <= ?) ORDER BY trade_date DESC LIMIT ?", (s, date, date, days))
    if sc.empty:
        current = db().query("SELECT trade_date,composite AS score,explanation FROM latest_scores WHERE symbol=? AND (? IS NULL OR trade_date <= ?)", (s, date, date))
        if not current.empty:
            current["rank"] = 1
            sc = current
    fv = db().query("SELECT factor, value FROM factor_values WHERE symbol=? AND trade_date=?", (s, px["trade_date"].iloc[0]))
    if fv.empty:
        latest = db().query("SELECT * FROM latest_factors WHERE symbol=? AND trade_date=?", (s, px["trade_date"].iloc[0]))
        if latest.empty:
            latest = db().query("SELECT * FROM historical_factors WHERE symbol=? AND trade_date=?", (s, px["trade_date"].iloc[0]))
        if not latest.empty:
            names = ["mom_20", "rel_mom_20", "sharpe_20", "liq_value_20", "vol_surge_20", "amihud_20", "fnet_5", "fnet_10", "fbuy_days_10", "clv_5", "bp_5"]
            fv = pd.DataFrame({"factor": names, "value": [latest.iloc[0][name] for name in names]})
    metadata = db().query("SELECT exchange FROM symbols WHERE ticker=?", (s,))
    exchange = metadata.iloc[0]["exchange"] if not metadata.empty else None
    return dict(symbol=s, exchange=exchange, prices=_rec(px.sort_values("trade_date")), scores=_rec(sc.sort_values("trade_date")), latest_factors=_rec(fv))


@app.get("/factors")
def factors():
    return [dict(factor=f, group=m["group"], group_vi=GROUP_VI[m["group"]], sign=m["sign"], description=m["vi"]) for f, m in FACTOR_META.items()]


@app.get("/validation")
def validation():
    report = ROOT / "reports" / "spec_v11_evaluation.json"
    if report.is_file():
        result = json.loads(report.read_text(encoding="utf-8"))
        lock_path = ROOT / "config" / "spec_v1_1.lock.json"
        lock = json.loads(lock_path.read_text(encoding="utf-8")) if lock_path.is_file() else {}
        # Keep the locked primary report authoritative, but expose supplementary
        # outputs only when they were actually persisted by the validation run.
        # This prevents the frontend from filling missing evidence with guesses.
        import hashlib
        supplementary = dict.fromkeys(("quantiles","rank_stability","weight_sensitivity","groups","correlation","bootstrap","nonoverlap"))
        supplement_path = ROOT / "reports" / "spec_v11_supplementary.json"
        if supplement_path.is_file():
            saved = json.loads(supplement_path.read_text(encoding="utf-8"))
            if saved.get("primary_report_sha256") == hashlib.sha256(report.read_bytes()).hexdigest():
                supplementary.update({k:saved.get(k) for k in supplementary})
        return dict(spec_version="1.1", lock_tag=result["lock_tag"], data_sha256=result["data_sha256"],
                    run=result.get("run"),
                    evidence=dict(locked_at=lock.get("locked_at"), git_commit=lock.get("git_commit"),
                                  data=lock.get("data"), evaluation=lock.get("evaluation")),
                    ic_summary=[result["primary"]],
                    ic_daily=[{**row, "horizon": row.get("horizon", result["primary"]["horizon"])} for row in result["daily"]],
                    quantiles=supplementary["quantiles"], rank_stability=supplementary["rank_stability"],
                    weight_sensitivity=supplementary["weight_sensitivity"], supplementary=supplementary)
    return dict(ic_summary=db().get_summary("ic_summary"), quantiles=db().get_summary("quantiles"), rank_stability=db().get_summary("rank_stability"),
                weight_sensitivity=db().get_summary("weight_sensitivity"), ic_daily=_rec(db().query("SELECT * FROM ic_daily ORDER BY trade_date")))


@app.get("/validation/supplementary")
def validation_supplementary():
    """Only expose supplementary outputs explicitly bound to the saved primary report."""
    import hashlib
    primary = ROOT / "reports" / "spec_v11_evaluation.json"
    supplement = ROOT / "reports" / "spec_v11_supplementary.json"
    if not primary.is_file() or not supplement.is_file():
        return dict(status="not_available", quantiles=None, groups=None, stability=None, sensitivity=None)
    data = json.loads(supplement.read_text(encoding="utf-8"))
    if data.get("primary_report_sha256") != hashlib.sha256(primary.read_bytes()).hexdigest():
        raise HTTPException(409, "Supplementary output does not match the recorded primary report")
    return dict(status="available", **{key: data.get(key) for key in ("quantiles", "groups", "stability", "sensitivity")})


@app.get("/validation/diagnostics")
def validation_diagnostics():
    """Separate exploratory outputs; never replace locked primary statistics."""
    import hashlib
    path = ROOT / "reports" / "validation_exploratory_diagnostics.json"
    if not path.is_file():
        raise HTTPException(404, "Exploratory diagnostics have not been computed")
    data = json.loads(path.read_text(encoding="utf-8"))
    primary = ROOT / "reports" / "spec_v11_evaluation.json"
    if data.get("primary_report_sha256") != hashlib.sha256(primary.read_bytes()).hexdigest():
        raise HTTPException(409, "Diagnostics refer to a different primary report")
    return data


@app.get("/quality")
def quality():
    return dict(issues=_rec(db().query("SELECT kind, COUNT(*) n FROM quality_log GROUP BY kind ORDER BY n DESC")),
                collection=_rec(db().query("SELECT source, status, COUNT(*) n FROM collection_log GROUP BY source, status")),
                fallback_events=_rec(db().query("SELECT ts, job, symbol, source, status, detail FROM collection_log WHERE status IN ('fallback_used','error','failed') ORDER BY ts DESC LIMIT 100")))


@app.get("/data-sources")
def data_sources():
    """Read stored ingestion evidence; never probe providers or expose raw logs/secrets."""
    d = db()
    counts = d.query("SELECT exchange,COUNT(*) AS universe_count FROM symbols WHERE lower(status)='active' GROUP BY exchange")
    panel = d.query("""SELECT p.*,s.exchange FROM (
        SELECT *,ROW_NUMBER() OVER(PARTITION BY symbol,trade_date ORDER BY CASE source WHEN 'ssi' THEN 0 ELSE 1 END) priority
        FROM daily_stock WHERE source IN ('ssi','neo')
    ) p JOIN symbols s ON s.ticker=p.symbol WHERE priority=1""")
    cov = panel.groupby(["trade_date","exchange"]).agg(present=("symbol","nunique"), foreign_missing=("f_missing",lambda x:int(x.fillna(1).sum()))).reset_index() if not panel.empty else pd.DataFrame(columns=["trade_date","exchange","present","foreign_missing"])
    cov = cov.merge(counts,on="exchange",how="left")
    rates = panel.groupby("exchange").agg(rows=("symbol","size"),missing=("f_missing",lambda x:int(x.fillna(1).sum()))).reset_index() if not panel.empty else pd.DataFrame()
    stats = dict(rows=len(panel), sessions=int(panel.trade_date.nunique()) if len(panel) else 0,
                 first_date=panel.trade_date.min() if len(panel) else None,
                 last_date=panel.trade_date.max() if len(panel) else None,
                 no_history=int(d.query("SELECT COUNT(*) n FROM symbols s WHERE NOT EXISTS(SELECT 1 FROM daily_stock p WHERE p.symbol=s.ticker AND p.source IN ('ssi','neo'))").iloc[0,0]),
                 deal_rows=int(panel.deal_val.notna().sum()) if len(panel) else 0,
                 adjusted_rows=int((panel.close_adj.notna() & panel.close_adj.gt(0)).sum()) if len(panel) else 0)
    daily = d.query("""SELECT substr(collected_at,1,10) collected_date,collection_mode,source,
        COUNT(DISTINCT symbol) symbols,COUNT(*) rows FROM daily_stock
        WHERE source IN ('ssi','neo') GROUP BY 1,2,3 ORDER BY 1 DESC LIMIT 12""")
    logs = d.query("""SELECT substr(ts,1,10) day,source,job,status,COUNT(*) requests,SUM(n_rows) rows,MAX(ts) latest_at
        FROM collection_log GROUP BY 1,2,3,4 ORDER BY 1 DESC,latest_at DESC LIMIT 30""")
    issues = d.query("SELECT kind,detail,COUNT(*) events,COUNT(DISTINCT symbol||'|'||trade_date) observations FROM quality_log GROUP BY kind,detail ORDER BY events DESC")
    fallback = d.query("SELECT ts,job,symbol,source,status FROM collection_log WHERE status='fallback_used' ORDER BY ts DESC LIMIT 20")
    incidents = d.query("SELECT trade_date,missing_share,incident,top_count FROM foreign_incident_days ORDER BY trade_date DESC")
    return dict(health=health(),stats=stats,universe=_rec(counts),coverage=_rec(cov),foreign_missing=_rec(rates),
                collection=_rec(daily),logs=_rec(logs),issues=_rec(issues),fallback=_rec(fallback),incidents=_rec(incidents),
                cross_source=None,primary=S.get("sources.primary"),backup=S.get("sources.backup"))


@app.get("/methodology/details")
def methodology_details():
    from ..factors.spec_v1 import SPEC_FACTOR_META
    cfg = yaml.safe_load((ROOT / "config" / "spec_v1.yaml").read_text(encoding="utf-8"))
    lock_path = ROOT / "config" / "spec_v1_1.lock.json"
    lock = json.loads(lock_path.read_text(encoding="utf-8")) if lock_path.is_file() else {}
    return dict(spec_version=str(cfg["spec_version"]), universe=cfg["universe"],
                standardize=cfg["standardize"], weights=cfg["weights"], foreign=cfg["foreign"],
                min_obs=cfg["min_obs"], labels=cfg["labels"], compatibility=cfg["compatibility"],
                factors=[dict(key=k,group=g,sign=s) for k,(g,s) in SPEC_FACTOR_META.items()],
                lock=dict(tag=lock.get("tag"),commit=lock.get("git_commit"),locked_at=lock.get("locked_at")),
                implementation=dict(group_restandardized=False,relative_momentum_active=True,
                                    incident_mask_applied_in_operational_factors=False,trend_filter_applied=False))


@app.get("/methodology")
def methodology():
    if db().query("SELECT COUNT(*) AS n FROM latest_scores").iloc[0, 0]:
        return dict(method=[
            "SSI FastConnect v3 cung cấp dữ liệu EOD HOSE, HNX, UPCOM; điểm được tính lại sau mỗi phiên.",
            "SPEC v1.1: 11 yếu tố trong 4 nhóm động lượng, thanh khoản, dòng tiền nước ngoài, cung – cầu.",
            "Lọc thanh khoản, winsor 1/99%, z-score cắt ngang và chia lại trọng số khi thiếu nhóm.",
            "Giá đóng cửa chưa điều chỉnh; tỷ lệ dòng tiền nước ngoài dùng giá trị khớp lệnh cộng thỏa thuận nếu có.",
            "Đánh giá học thuật được khóa tại 17/11/2026; bảng xếp hạng EOD tiếp tục cập nhật hàng ngày."
        ], limitations=[
            "Giá chưa điều chỉnh theo quyền; cửa sổ đánh giá có biến động vượt biên độ được gắn cờ và loại.",
            "Một số mã thiếu lịch sử hoặc dữ liệu thỏa thuận; không phải khuyến nghị đầu tư."
        ], config=dict(spec_version="1.1"), disclaimer=DISCLAIMER)
    return dict(
        method=["Thu thập dữ liệu EOD qua REST SSI (chính), NEO (dự phòng); lưu JSON gốc để tái lập",
                "12 yếu tố trong 4 nhóm; yếu tố ngày t chỉ dùng dữ liệu đến hết ngày t",
                "Cắt cực đoan 1%/99%, z-score cắt ngang trên tập mã đủ điều kiện, đổi dấu chỉ số “càng thấp càng tốt”",
                "Điểm nhóm = trung bình yếu tố; điểm tổng = tổng có trọng số (chia lại khi thiếu nhóm)",
                "Kiểm chứng: IC Spearman với lợi suất 1/5/10 phiên sau, t-stat Newey–West, chia nhóm phân vị, độ ổn định, độ nhạy trọng số"],
        limitations=["Lịch sử giới hạn bởi API; ít phiên thì IC kém tin cậy", "Thiếu/0 dữ liệu nước ngoài được coi là THIẾU, không phải 0",
                     "Nghĩa của trường mua/bán (lệnh đặt hay khớp) cần xác minh", "Rổ lấy tại một thời điểm -> sai lệch người sống sót",
                     "IC chồng lấn khi horizon > 1 phiên", "Không phải khuyến nghị đầu tư; không dự báo giá"],
        config=dict(weights=S.get("scoring.weights"), universe=S.get("universe"), factors=S.get("factors")), disclaimer=DISCLAIMER)


@app.get("/market-summary")
def market_summary(date: Optional[str] = None):
    """SPEC cross-section, always before UI filters or pagination."""
    from .market_summary import summarize
    result = rank(date=date, top=2000, include_excluded=True)
    day = result["date"]
    dates = db().query("""SELECT trade_date FROM latest_scores
        UNION SELECT trade_date FROM historical_factors WHERE row_present=1
        UNION SELECT trade_date FROM scores ORDER BY trade_date DESC""")["trade_date"].tolist()
    prior = next((d for d in dates if d < day), None)
    previous = rank(date=prior, top=2000, include_excluded=True)["data"] if prior else None
    cfg = yaml.safe_load((ROOT / "config" / "spec_v1.yaml").read_text(encoding="utf-8"))
    return dict(date=day, dates=dates, previous_date=prior, weights=result["weights"],
                limits=cfg["universe"], disclaimer=DISCLAIMER, **summarize(result["data"], previous))


# Audit routes only read prebuilt evidence; they never run evaluations.
from ..audit.routes import router as audit_router
app.include_router(audit_router)
