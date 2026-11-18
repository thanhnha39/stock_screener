import pytest
import requests
from datetime import date
from screener.providers.base import DataProvider, ProviderError, RateLimiter
from screener.providers.chain import ProviderChain
from screener.providers.neo_provider import NEOProvider
from screener.providers.ssi_provider import SSIProvider


class Resp:
    def __init__(self, body, code=200):
        self._b, self.status_code = body, code
    def json(self):
        return self._b


class FakeSession:
    """Gia lap HTTP: queue cac phan hoi theo thu tu goi."""
    def __init__(self, gets, token="TKN"):
        self.gets, self.posts, self.calls, self.token = list(gets), 0, [], token
    def post(self, url, json=None, headers=None, timeout=None):
        self.posts += 1
        self.last_post = (url, json)
        return Resp({"status": 200, "data": {"accessToken": f"{self.token}{self.posts}"}})
    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append((url, dict(params), headers["Authorization"]))
        r = self.gets.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def ssi(sess, **kw):
    return SSIProvider("id", "secret", session=sess, sleep=lambda s: None, limiter=RateLimiter(1000), **kw)


def ok(rows):
    return Resp({"status": "Success", "data": rows})


def test_ssi_paging_and_params():
    sess = FakeSession([ok([{"a": i} for i in range(3)]), ok([{"a": 9}])])
    p = ssi(sess, page_size=3)
    rows = p.daily_stock_price("VCB", date(2024, 1, 2), date(2024, 3, 4))
    assert len(rows) == 4 and sess.calls[0][1]["from"] == "2024/01/02" and sess.calls[0][1]["pageIndex"] == 1 and sess.calls[1][1]["pageIndex"] == 2
    assert sess.calls[0][0].endswith("/api/v3/data/securitiesSummary") and sess.calls[0][2] == "Bearer TKN1"
    assert sess.last_post[1] == {"apiKey": "id", "apiSecret": "secret"}


def test_ssi_version_configurable():
    sess = FakeSession([ok([])])
    ssi(sess, api_version="v3").daily_index("VNINDEX", date(2024, 1, 2), date(2024, 1, 3))
    assert "/api/v3/data/securitiesSummary" in sess.calls[0][0]


def test_ssi_lists_all_market_securities():
    sess = FakeSession([ok([{"Symbol": "VCB", "Market": "HOSE"}])])
    rows = ssi(sess, api_version="v3").securities("HOSE")
    assert rows == [{"Symbol": "VCB", "Market": "HOSE"}]
    assert sess.calls[0][0].endswith("/api/v3/data/securitiesByBoard")
    assert sess.calls[0][1]["board"] == "HOSE"


def test_ssi_retry_on_5xx_then_success_and_401_refresh():
    sess = FakeSession([Resp({}, 500), Resp({}, 401), ok([{"x": 1}])])
    rows = ssi(sess, retries=4).daily_stock_price("VCB", date(2024, 1, 2), date(2024, 1, 3))
    assert rows == [{"x": 1}] and sess.posts == 2          # token duoc lam moi sau 401


def test_ssi_error_status_and_exhausted_retries():
    sess = FakeSession([Resp({"status": "Error", "message": "x"})] * 3)
    with pytest.raises(ProviderError):
        ssi(sess, retries=3).daily_stock_price("VCB", date(2024, 1, 2), date(2024, 1, 3))
    with pytest.raises(ProviderError):
        SSIProvider("", "", session=FakeSession([])).daily_stock_price("VCB", date(2024, 1, 2), date(2024, 1, 3))


def test_ssi_index_components_flatten():
    body = [{"symbol": "ACB", "board": "HOSE"}, {"symbol": "BCM", "board": "HOSE"}]
    assert ssi(FakeSession([ok(body)])).index_components("VN100") == ["ACB", "BCM"]


def test_rate_limiter_spacing():
    t = [0.0]; slept = []
    rl = RateLimiter(5, clock=lambda: t[0], sleep=lambda s: (slept.append(s), t.__setitem__(0, t[0] + s)))
    rl.wait(); rl.wait()
    assert abs(slept[0] - 0.2) < 1e-9


def test_neo_requires_config_and_never_places_orders():
    n = NEOProvider("", "")
    with pytest.raises(ProviderError):
        n.daily_stock_price("VCB", date(2024, 1, 2), date(2024, 1, 3))
    assert not any(hasattr(n, a) for a in ("place_order", "cancel_order", "modify_order"))


class Fake(DataProvider):
    def __init__(self, name, result=None, exc=None):
        self.name, self.result, self.exc, self.n = name, result, exc, 0
    def index_components(self, i): return self.result
    def securities_details(self, s): return {}
    def daily_stock_price(self, s, a, b):
        self.n += 1
        if self.exc: raise self.exc
        return self.result
    def daily_index(self, i, a, b): return self.result


D = (date(2024, 1, 2), date(2024, 1, 3))


def test_chain_primary_ok_never_calls_backup():
    a, b = Fake("ssi", [1]), Fake("neo", [2])
    assert ProviderChain([a, b]).call("daily_stock_price", "X", *D) == ("ssi", [1]) and b.n == 0


def test_chain_fallback_on_error_and_on_suspicious_empty():
    ch = ProviderChain([Fake("ssi", exc=ProviderError("down")), Fake("neo", [2])])
    assert ch.call("daily_stock_price", "X", *D) == ("neo", [2])
    assert any(e["status"] == "fallback_used" for e in ch.events)
    ch2 = ProviderChain([Fake("ssi", []), Fake("neo", [3])])
    assert ch2.call("daily_stock_price", "X", *D, expect_rows=True)[0] == "neo"
    ch3 = ProviderChain([Fake("ssi", []), Fake("neo", [3])])
    assert ch3.call("daily_stock_price", "X", *D, expect_rows=False) == ("ssi", [])       # rong hop le (ngay nghi) -> khong sang backup


def test_chain_both_fail_raises_and_both_empty_is_not_error():
    with pytest.raises(ProviderError):
        ProviderChain([Fake("ssi", exc=ProviderError("a")), Fake("neo", exc=ProviderError("b"))]).call("daily_stock_price", "X", *D)
    assert ProviderChain([Fake("ssi", []), Fake("neo", [])]).call("daily_stock_price", "X", *D) == ("ssi", [])


def test_chain_circuit_breaker_skips_primary_then_recovers():
    t = [0.0]
    a, b = Fake("ssi", exc=ProviderError("down")), Fake("neo", [2])
    ch = ProviderChain([a, b], breaker_failures=2, breaker_cooldown_s=100, clock=lambda: t[0])
    for _ in range(3):
        ch.call("daily_stock_price", "X", *D)
    assert a.n == 2                                   # sau 2 loi, nguon chinh bi tam bo qua
    t[0] = 200; a.exc, a.result = None, [1]
    assert ch.call("daily_stock_price", "X", *D)[0] == "ssi"   # het cooldown -> thu lai nguon chinh
