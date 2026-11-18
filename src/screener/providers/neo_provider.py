"""NEO API (VPBankS) - NGUON BACKUP. (Luu y: NEO la cua VPBankS, khac VPS.)

!!! KHUNG - PHAI DIEN TU TAI LIEU NEO (https://neoinvest.vpbanks.com.vn/neo-openapi/docs, muc market/stock-detail):
  - ENDPOINTS: duong dan REST cho lich su gia theo ngay, danh sach ma theo chi so, chi tiet ma.
  - Xac thuc JWT (Bearer), toi da 5 req/s/may khach, IP phai dang ky.
  - Chi doc du lieu. TUYET DOI khong goi API dat/sua/huy lenh (lenh qua NEO la lenh that).
Moi ham tra dong THO theo dinh dang NEO; ingest/normalize.NEO_ALIASES anh xa ve ten truong chung.
"""
from __future__ import annotations
import logging
import time
from datetime import date
from typing import Callable, List, Optional
import requests
from .base import DataProvider, ProviderError, RateLimiter

log = logging.getLogger("screener.neo")

# TODO: dien tu tai lieu NEO. De trong => provider bao loi ro rang, khong doan.
ENDPOINTS = {
    "daily_prices": "",        # vd "market/..." - lich su gia/khoi luong theo ngay cua 1 ma
    "index_components": "",
    "stock_detail": "",        # chi tiet ma (co the co room, so co phieu niem yet)
    "daily_index": "",
}


class NEOProvider(DataProvider):
    name = "neo"

    def __init__(self, base_url: str, access_token: str, max_rps: float = 4, timeout_s: float = 20, retries: int = 3,
                 session: Optional[requests.Session] = None, sleep: Callable[[float], None] = time.sleep,
                 endpoints: Optional[dict] = None):
        self.base, self.token = base_url.rstrip("/"), access_token
        self.timeout, self.retries = timeout_s, retries
        self.http = session or requests.Session()
        self.limiter = RateLimiter(max_rps)
        self._sleep = sleep
        self.endpoints = {**ENDPOINTS, **(endpoints or {})}

    def _call(self, key: str, params: dict) -> List[dict]:
        ep = self.endpoints.get(key)
        if not ep or not self.base or not self.token:
            raise ProviderError(f"NEO chua cau hinh endpoint '{key}' / base_url / token (xem neo_provider.py)")
        last: Optional[Exception] = None
        for attempt in range(1, self.retries + 1):
            try:
                self.limiter.wait()
                r = self.http.get(f"{self.base}/{ep.lstrip('/')}", params=params, headers={"Authorization": f"Bearer {self.token}"}, timeout=self.timeout)
                if r.status_code == 429 or r.status_code >= 500:
                    raise ProviderError(f"HTTP {r.status_code}")
                r.raise_for_status()
                body = r.json()
                # TODO: chinh theo cau truc phan hoi that cua NEO (khoa chua danh sach du lieu)
                data = body.get("data", body) if isinstance(body, dict) else body
                return data if isinstance(data, list) else [data]
            except (requests.RequestException, ValueError, ProviderError) as e:
                last = e
                log.warning("NEO %s lan %d/%d loi: %s", key, attempt, self.retries, e)
                if attempt < self.retries:
                    self._sleep(min(2 ** attempt, 20))
        raise ProviderError(f"NEO {key} that bai: {last}")

    def index_components(self, index_code: str) -> List[str]:
        rows = self._call("index_components", {"index": index_code})   # TODO ten tham so
        return sorted({str(r.get("symbol") or r.get("ticker")) for r in rows if r})   # TODO ten truong

    def securities_details(self, symbol: str) -> dict:
        rows = self._call("stock_detail", {"symbol": symbol})
        return rows[0] if rows else {}

    def daily_stock_price(self, symbol: str, from_date: date, to_date: date) -> List[dict]:
        return self._call("daily_prices", {"symbol": symbol, "from": from_date.isoformat(), "to": to_date.isoformat()})  # TODO

    def daily_index(self, index_id: str, from_date: date, to_date: date) -> List[dict]:
        return self._call("daily_index", {"index": index_id, "from": from_date.isoformat(), "to": to_date.isoformat()})
