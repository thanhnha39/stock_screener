"""ProviderChain: nguon chinh va nguon du phong co circuit breaker."""
from __future__ import annotations
import logging
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Sequence, Tuple
from .base import DataProvider, ProviderError

log = logging.getLogger("screener.chain")


@dataclass
class _Breaker:
    failures: int = 0
    open_until: float = 0.0


class ProviderChain:
    def __init__(self, providers: Sequence[DataProvider], breaker_failures: int = 3, breaker_cooldown_s: float = 300,
                 clock: Callable[[], float] = time.monotonic):
        assert providers, "Can it nhat 1 provider"
        self.providers = list(providers)
        self.n_fail, self.cooldown, self.clock = breaker_failures, breaker_cooldown_s, clock
        self.breakers: Dict[str, _Breaker] = {p.name: _Breaker() for p in providers}
        self.events: List[dict] = []          # nhat ky chuyen nguon, ghi vao collection_log

    def _usable(self, p: DataProvider) -> bool:
        return self.clock() >= self.breakers[p.name].open_until

    def _fail(self, p: DataProvider, why: str) -> None:
        b = self.breakers[p.name]
        b.failures += 1
        self.events.append(dict(source=p.name, status="error", detail=why))
        if b.failures >= self.n_fail:
            b.open_until = self.clock() + self.cooldown
            b.failures = 0
            log.error("Cau dao MO cho nguon %s trong %.0fs (%s)", p.name, self.cooldown, why)

    def call(self, method: str, *args, expect_rows: bool = True) -> Tuple[str, list]:
        """Tra (ten_nguon, ket_qua). expect_rows=True: ket qua rong tu nguon chinh bi nghi ngo -> thu nguon du phong.
        Neu moi nguon deu rong ma khong loi: tra rong (co the la ngay nghi le), khong phai loi."""
        errors, empty_from = [], None
        for p in self.providers:
            if not self._usable(p):
                errors.append(f"{p.name}: cau dao dang mo")
                continue
            try:
                res = getattr(p, method)(*args)
            except ProviderError as e:
                self._fail(p, str(e)); errors.append(f"{p.name}: {e}")
                continue
            except NotImplementedError as e:
                errors.append(f"{p.name}: chua cai dat ({e})")
                continue
            self.breakers[p.name].failures = 0
            if expect_rows and not res:
                empty_from = empty_from or p.name
                self.events.append(dict(source=p.name, status="empty", detail=f"{method}{args}"))
                continue
            if p is not self.providers[0]:
                self.events.append(dict(source=p.name, status="fallback_used", detail=f"{method}{args}"))
            return p.name, res
        if empty_from:                       # khong nguon nao loi nhung deu rong
            return empty_from, []
        raise ProviderError("Tat ca nguon that bai: " + " | ".join(errors))
