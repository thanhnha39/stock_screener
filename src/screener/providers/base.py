from __future__ import annotations
import time
from abc import ABC, abstractmethod
from datetime import date
from typing import Callable, List


class ProviderError(Exception):
    """Loi nguon du lieu (mang, xac thuc, dinh dang, status != Success)."""


class RateLimiter:
    """Gioi han toi da `max_rps` yeu cau/giay (NEO: 5 req/s). Dong ho & sleep co the thay de kiem thu."""

    def __init__(self, max_rps: float, clock: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep):
        self.min_interval = 1.0 / max_rps if max_rps > 0 else 0.0
        self.clock, self.sleep = clock, sleep
        self._last = None

    def wait(self) -> None:
        now = self.clock()
        if self._last is not None:
            gap = self.min_interval - (now - self._last)
            if gap > 0:
                self.sleep(gap)
                now = self.clock()
        self._last = now


class DataProvider(ABC):
    """Giao dien chung cho SSI va NEO. Tra ve dong THO (dict) theo dinh dang goc cua nguon;
    viec chuan hoa ve ten truong chung nam o ingest/normalize.py."""
    name: str = "provider"

    @abstractmethod
    def index_components(self, index_code: str) -> List[str]: ...

    def securities(self, market: str) -> List[dict]:
        """Return the listed securities for one market/exchange when supported."""
        raise NotImplementedError

    @abstractmethod
    def securities_details(self, symbol: str) -> dict: ...

    @abstractmethod
    def daily_stock_price(self, symbol: str, from_date: date, to_date: date) -> List[dict]: ...

    @abstractmethod
    def daily_index(self, index_id: str, from_date: date, to_date: date) -> List[dict]: ...
