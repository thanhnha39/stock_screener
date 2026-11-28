"""Thu thap: backfill lich su (mot lan) va cap nhat cuoi phien (hang ngay). Moi lan goi: luu JSON goc -> chuan hoa -> kiem tra -> luu."""
from __future__ import annotations
import json
import logging
from datetime import date, timedelta
from typing import Iterable, List, Optional
import pandas as pd
from ..providers.base import ProviderError
from ..providers.chain import ProviderChain
from ..quality.checks import check_daily
from ..store.db import Database
from ..timeutil import now_vn
from .normalize import normalize_index_row, normalize_stock_row

log = logging.getLogger("screener.collector")


class Collector:
    def __init__(self, db: Database, chain: ProviderChain, foreign_zero_missing: bool = True):
        self.db, self.chain, self.fzm = db, chain, foreign_zero_missing

    # ---------- ghi nhat ky ----------
    def _log(self, job, symbol, source, status, n, detail=""):
        self.db.insert("collection_log", [dict(ts=now_vn().isoformat(timespec="seconds"), job=job, symbol=symbol, source=source, status=status, n_rows=n, detail=detail[:500])])

    def _flush_chain_events(self, job, symbol):
        for e in self.chain.events:
            self._log(job, symbol, e["source"], e["status"], 0, e["detail"])
        self.chain.events.clear()

    # ---------- universe ----------
    def build_universe(self, index_code: str, fallback: Optional[List[str]] = None,
                       exchanges: Optional[Iterable[str]] = None) -> List[str]:
        if index_code.upper() in {"ALL_MARKET", "ALL_MARKETS", "VN_ALL"}:
            return self.build_market_universe(exchanges or ("HOSE", "HNX", "UPCOM"), fallback)
        asof = now_vn().date().isoformat()
        try:
            src, syms = self.chain.call("index_components", index_code)
        except ProviderError as e:
            if not fallback:
                raise
            log.error("Khong lay duoc %s (%s) -> dung danh sach du phong trong cau hinh", index_code, e)
            src, syms = "config", list(fallback)
        self._flush_chain_events("universe", index_code)
        rows = []
        for s in syms:
            shares = None
            try:
                _, info = self.chain.call("securities_details", s, expect_rows=False)
                shares = float(info.get("ListedShare")) if isinstance(info, dict) and info.get("ListedShare") not in (None, "") else None
            except (ProviderError, ValueError, TypeError):
                pass
            rows.append(dict(index_code=index_code, symbol=s, exchange=None, sector=None, status="active",
                             asof_date=asof, listed_shares=shares, source=src))
        self.db.upsert("universe", rows)
        self._flush_chain_events("universe", index_code)
        return list(syms)

    def build_market_universe(self, exchanges: Iterable[str], fallback: Optional[List[str]] = None) -> List[str]:
        """Build the complete listed-stock universe by querying each exchange."""
        asof = now_vn().date().isoformat()
        rows = []
        symbols = []
        errors = []
        for exchange in exchanges:
            market = str(exchange).upper()
            try:
                src, items = self.chain.call("securities", market)
            except (ProviderError, NotImplementedError) as e:
                self._flush_chain_events("universe", market)
                errors.append(f"{market}: {e}")
                continue
            self._flush_chain_events("universe", market)
            for item in items:
                if isinstance(item, str):
                    symbol, sector, status, shares = item.upper(), None, "active", None
                    stock_type, last_trading_date = "Stock", None
                else:
                    lower = {str(k).lower(): v for k, v in item.items()}
                    symbol = str(lower.get("symbol") or lower.get("stocksymbol") or lower.get("ticker") or "").upper()
                    sector = lower.get("sector") or lower.get("industry") or lower.get("industryname") or lower.get("icbname")
                    stock_type = str(lower.get("stocktype") or lower.get("securitytype") or "Stock")
                    last_trading_date = lower.get("lasttradingdate") or lower.get("delistingdate")
                    status = str(lower.get("status") or lower.get("tradingstatus") or "active")
                    raw_shares = lower.get("listedshare") or lower.get("listedshares") or lower.get("listedsharesno")
                    try:
                        shares = float(raw_shares) if raw_shares not in (None, "") else None
                    except (TypeError, ValueError):
                        shares = None
                if not symbol or len(symbol) != 3 or not symbol.isalpha():
                    continue
                # securitiesByBoard also contains warrants/bonds. The screener
                # universe is common stocks only, and a past lastTradingDate is
                # treated as no longer active.
                if stock_type.strip().lower() not in {"stock", "equity", "commonstock"}:
                    continue
                if last_trading_date:
                    parsed_last = str(last_trading_date)[:10].replace("/", "-")
                    if parsed_last and parsed_last <= asof:
                        status = "inactive"
                if status.strip().lower() in {"inactive", "delisted", "suspended", "halted", "stopped"}:
                    continue
                symbols.append(symbol)
                rows.append(dict(index_code="ALL_MARKET", symbol=symbol, exchange=market, sector=sector,
                                 status=status, asof_date=asof, listed_shares=shares, source=src))
        if errors and rows:
            raise ProviderError("Universe chua day du, loi khi lay: " + " | ".join(errors))
        if not rows:
            if not fallback:
                raise ProviderError("Khong lay duoc danh sach HOSE/HNX/UPCOM: " + " | ".join(errors))
            rows = [dict(index_code="ALL_MARKET", symbol=s.upper(), exchange=None, sector=None, status="active",
                         asof_date=asof, listed_shares=None, source="config") for s in fallback]
            symbols = [r["symbol"] for r in rows]
        self.db.upsert("universe", rows)
        self._flush_chain_events("universe", "ALL_MARKET")
        return sorted(set(symbols))

    # ---------- 1 ma ----------
    def fetch_symbol(self, symbol: str, d_from: date, d_to: date, mode: str, *, missing_only: bool = False) -> int:
        try:
            src, raw = self.chain.call("daily_stock_price", symbol, d_from, d_to, expect_rows=(mode == "backfill"))
        except ProviderError as e:
            self._log(mode, symbol, "-", "failed", 0, str(e))
            self._flush_chain_events(mode, symbol)
            return 0
        self._flush_chain_events(mode, symbol)
        ts = now_vn().isoformat(timespec="seconds")
        self.db.insert("raw_responses", [dict(source=src, endpoint="data/securitiesSummary", symbol=symbol, from_date=d_from.isoformat(), to_date=d_to.isoformat(), fetched_at=ts, n_rows=len(raw), payload=json.dumps(raw, ensure_ascii=False))])
        rows = [r for r in (normalize_stock_row(x, src, mode, ts, self.fzm) for x in raw) if r]
        if rows:
            clean, issues = check_daily(pd.DataFrame(rows))
            if len(issues):
                self.db.insert("quality_log", [dict(ts=ts, **i) for i in issues.to_dict("records")])
            if missing_only:
                existing = set(self.db.query(
                    "SELECT trade_date FROM daily_stock WHERE symbol=? AND source=? AND trade_date BETWEEN ? AND ?",
                    (symbol, src, d_from.isoformat(), d_to.isoformat()),
                )["trade_date"].astype(str))
                clean = clean.loc[~clean["trade_date"].astype(str).isin(existing)]
            self.db.upsert("daily_stock", clean.astype(object).where(clean.notna(), None).to_dict("records"))
            n = len(clean)
        else:
            n = 0
        status = "ok" if n else "empty"
        detail = ""
        if mode == "daily" and n:
            latest = max(clean["trade_date"].astype(str))
            target = d_to.isoformat()
            if target not in set(clean["trade_date"].astype(str)):
                status = "stale"
                detail = f"target={target}; latest={latest}; historical_rows={n}"
        self._log(mode, symbol, src, status, n, detail)
        return n

    def fetch_index(self, index_id: str, d_from: date, d_to: date, mode: str) -> int:
        try:
            src, raw = self.chain.call("daily_index", index_id, d_from, d_to, expect_rows=(mode == "backfill"))
        except ProviderError as e:
            self._log(mode, index_id, "-", "failed", 0, str(e))
            return 0
        self._flush_chain_events(mode, index_id)
        ts = now_vn().isoformat(timespec="seconds")
        self.db.insert("raw_responses", [dict(source=src, endpoint="DailyIndex", symbol=index_id, from_date=d_from.isoformat(), to_date=d_to.isoformat(), fetched_at=ts, n_rows=len(raw), payload=json.dumps(raw, ensure_ascii=False))])
        rows = [r for r in (normalize_index_row(x, index_id, src, mode, ts) for x in raw) if r]
        self.db.upsert("index_daily", rows)
        # Mirror index close into daily_stock for assignment/reporting formats
        # that expect all market series in one table. load_panel excludes these
        # synthetic symbols from stock scoring via the universe join.
        mirror = []
        for row in rows:
            value = row.get("index_value")
            mirror.append(dict(
                symbol=row["index_id"], trade_date=row["trade_date"], source=f"{src}_index",
                ref_price=None, ceiling_price=None, floor_price=None,
                open=value, high=value, low=value, close=value, close_adj=None, avg_price=value,
                volume=row.get("total_match_vol"), value=row.get("total_match_val"),
                deal_vol=None, deal_val=None, f_buy_vol=None, f_sell_vol=None,
                f_buy_val=None, f_sell_val=None, f_net_vol=None, f_net_val=None, f_room=None,
                buy_trades=None, buy_trade_vol=None, sell_trades=None, sell_trade_vol=None,
                total_traded_vol=row.get("total_match_vol"), total_traded_val=row.get("total_match_val"),
                f_missing=1, collection_mode=mode, collected_at=ts,
            ))
        self.db.upsert("daily_stock", mirror)
        self._log(mode, index_id, src, "ok" if rows else "empty", len(rows))
        return len(rows)

    # ---------- job ----------
    def backfill(self, symbols: Iterable[str], days: int, index_ids: Iterable[str] = ("VNINDEX", "VN30")) -> dict:
        d_to = now_vn().date()
        d_from = d_to - timedelta(days=days)
        res = {s: self.fetch_symbol(s, d_from, d_to, "backfill") for s in symbols}
        for i in index_ids:
            res[f"index:{i}"] = self.fetch_index(i, d_from, d_to, "backfill")
        return res

    def daily_update(self, symbols: Iterable[str], index_ids: Iterable[str] = ("VNINDEX", "VN30"),
                     recovery_calendar_days: int = 10) -> dict:
        """Cap nhat EOD va tu phuc hoi khoang trong gan day.

        Moi ma duoc tai lai co chong lan mot cua so ngay lich truoc ngay cuoi
        cung da luu. Upsert theo khoa giu job idempotent va bu duoc ngay bi lo.
        """
        if recovery_calendar_days < 1:
            raise ValueError("recovery_calendar_days phai >= 1")
        d_to = now_vn().date()
        res = {}
        for s in symbols:
            last = self.db.query("SELECT MAX(trade_date) m FROM daily_stock WHERE symbol=?", (s,)).iloc[0, 0]
            d_from = (date.fromisoformat(last) - timedelta(days=recovery_calendar_days)) if last else d_to - timedelta(days=recovery_calendar_days * 2)
            res[s] = self.fetch_symbol(s, d_from, d_to, "daily")
        for i in index_ids:
            res[f"index:{i}"] = self.fetch_index(i, d_to - timedelta(days=10), d_to, "daily")
        return res
