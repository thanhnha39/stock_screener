"""SSI FastConnect Data (REST) - NGUON CHINH.
Endpoints SSI FastConnect API v3: auth/token, data/securitiesByBoard, data/securitiesSummary, data/ohlc.
Phan trang dung pageIndex/pageSize theo tai lieu v3. Token Bearer.
api_version cau hinh duoc; du an nay dung FastConnect API v3.
"""
from __future__ import annotations
import logging
import time
from datetime import date
from typing import Callable, List, Optional
import requests
from .base import DataProvider, ProviderError, RateLimiter

log = logging.getLogger("screener.ssi")


class SSIProvider(DataProvider):
    name = "ssi"

    def __init__(self, api_key: str, api_secret: str, base_url: str = "https://api.ssi.com.vn",
                 api_version: str = "v3", max_rps: float = 2, page_size: int = 1000, max_pages: int = 10,
                 timeout_s: float = 20, retries: int = 3, session: Optional[requests.Session] = None,
                 limiter: Optional[RateLimiter] = None, sleep: Callable[[float], None] = time.sleep):
        self.api_key, self.api_secret = api_key, api_secret
        self.api_base = base_url.rstrip("/") + f"/api/{api_version}/"
        self.base = self.api_base + "data/"
        self.page_size, self.max_pages, self.timeout, self.retries = page_size, max_pages, timeout_s, retries
        self.http = session or requests.Session()
        self.limiter = limiter or RateLimiter(max_rps)
        self._sleep = sleep
        self._token: Optional[str] = None

    # ---------- xac thuc ----------
    def _auth(self) -> str:
        if not self.api_key or not self.api_secret:
            raise ProviderError("Thieu SSI_API_KEY/SSI_API_SECRET")
        self.limiter.wait()
        try:
            r = self.http.post(self.api_base + "auth/token", headers={"Content-Type": "application/json"},
                               json={"apiKey": self.api_key, "apiSecret": self.api_secret}, timeout=self.timeout)
            body = r.json()
        except (requests.RequestException, ValueError) as e:
            raise ProviderError(f"Khong lay duoc token: {e}") from e
        tok = body.get("accessToken") or (body.get("data") or {}).get("accessToken")
        if not tok:
            raise ProviderError(f"Token rong: status={body.get('status')} msg={body.get('message')}")
        self._token = tok
        return tok

    # ---------- GET co retry ----------
    def _get(self, path: str, params: dict) -> dict:
        last: Optional[Exception] = None
        refreshed = False
        for attempt in range(1, self.retries + 1):
            try:
                tok = self._token or self._auth()
                self.limiter.wait()
                r = self.http.get(self.base + path, params=params,
                                  headers={"Content-Type": "application/json", "Accept-Language": "vi",
                                           "Authorization": f"Bearer {tok}"}, timeout=self.timeout)
                if r.status_code == 401 and not refreshed:
                    refreshed, self._token = True, None
                    continue
                if r.status_code == 429 or r.status_code >= 500:
                    raise ProviderError(f"HTTP {r.status_code}")
                body = r.json()
                if isinstance(body, dict):
                    code = str(body.get("code", ""))
                    status = str(body.get("status", "")).strip().lower()
                    if code.startswith(("4", "5")) or (status and status not in ("success", "ok", "200")):
                        raise ProviderError(
                            f"code={body.get('code')} status={body.get('status')} "
                            f"message={body.get('msg') or body.get('message')}"
                        )
                return body
            except (requests.RequestException, ValueError, ProviderError) as e:
                last = e
                log.warning("SSI %s lan %d/%d loi: %s", path, attempt, self.retries, e)
                if attempt < self.retries:
                    self._sleep(min(2 ** attempt, 20))
        raise ProviderError(f"SSI {path} that bai sau {self.retries} lan: {last}")

    def _paged(self, path: str, params: dict, page_param: str = "pageIndex") -> List[dict]:
        out: List[dict] = []
        for page in range(1, self.max_pages + 1):
            body = self._get(path, {**params, page_param: page, "pageSize": self.page_size})
            if isinstance(body, list):
                return body
            data = body.get("data") or []
            out.extend(data)
            page_count = body.get("pagesCount") or body.get("pageCount")
            if len(data) < self.page_size or (page_count and page >= int(page_count)):
                return out
        log.warning("SSI %s: cham max_pages=%d -> co the bi cat bot du lieu; hay chia nho khoang ngay", path, self.max_pages)
        return out

    # ---------- API ----------
    def index_components(self, index_code: str) -> List[str]:
        body = self._get("securitiesByBoard", {"index": index_code})
        rows = body if isinstance(body, list) else list(body.get("data") or [])
        return sorted({str(r.get("symbol", "")).upper() for r in rows if r.get("symbol")})

    def securities(self, market: str) -> List[dict]:
        """List all securities on HOSE/HNX/UPCOM via the v3 market endpoint."""
        rows = self._get("securitiesByBoard", {"board": market.upper()})
        return rows if isinstance(rows, list) else list(rows.get("data") or [])

    def securities_details(self, symbol: str) -> dict:
        rows = self._get("securitiesByBoard", {"symbol": symbol.upper()})
        return rows[0] if isinstance(rows, list) and rows else {}

    def daily_stock_price(self, symbol: str, from_date: date, to_date: date) -> List[dict]:
        params = {"symbol": symbol.upper(), "from": from_date.strftime("%Y/%m/%d"), "to": to_date.strftime("%Y/%m/%d")}
        return self._paged("securitiesSummary", params)

    def daily_index(self, index_id: str, from_date: date, to_date: date) -> List[dict]:
        params = {"index": index_id.upper(), "from": from_date.strftime("%Y/%m/%d"), "to": to_date.strftime("%Y/%m/%d")}
        return self._paged("securitiesSummary", params)

    def daily_ohlc(self, symbol: str, from_date: date, to_date: date) -> List[dict]:
        """Lay du lieu nen OHLCV 1 ngay theo tai lieu SSI FastConnect v3."""
        params = {
            "symbol": symbol.upper(),
            "from": from_date.strftime("%Y/%m/%d 00:00:00"),
            "to": to_date.strftime("%Y/%m/%d 23:59:59"),
            "timeFrame": "1d",
        }
        return self._paged("ohlc", params)
