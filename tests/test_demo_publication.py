import base64
import hashlib
import importlib.util
import json
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import publish_demo_update as pub
from build_demo_bundle import build


@pytest.fixture
def market(tmp_path):
    data = tmp_path / 'data'
    data.mkdir()
    path = data / 'screener.db'
    with sqlite3.connect(path) as c:
        c.executescript((ROOT / 'src/screener/store/schema.sql').read_text(encoding='utf-8'))
        c.executemany("INSERT INTO symbols(ticker,status) VALUES (?, 'active')", [(f'S{i}',) for i in range(1000)])
        c.executemany("INSERT INTO daily_stock(symbol,trade_date,source,close) VALUES (?,?,'ssi',10)",
                      [(f'S{i}', day) for day in ['2026-11-27', '2026-11-30'] for i in range(800)])
        c.execute("INSERT INTO latest_scores(symbol,trade_date,eligible,composite) VALUES ('S1','2026-11-30',1,1)")
    return path


def test_gate_requires_current_scores_and_sufficient_coverage(market):
    assert pub.snapshot_status(market, '2026-11-30')['latest_rows'] == 800
    with sqlite3.connect(market) as c:
        c.execute("DELETE FROM daily_stock WHERE trade_date='2026-11-30' AND cast(substr(symbol,2) as integer)>=400")
    with pytest.raises(ValueError, match='coverage'):
        pub.snapshot_status(market, '2026-11-30')


def test_gate_rejects_stale_scores_and_wrong_target(market):
    with pytest.raises(ValueError, match='session'):
        pub.snapshot_status(market, '2026-12-01')
    with sqlite3.connect(market) as c:
        c.execute("UPDATE latest_scores SET trade_date='2026-11-27'")
    with pytest.raises(ValueError, match='Scores'):
        pub.snapshot_status(market, '2026-11-30')


def test_fingerprint_ignores_repeated_collection_but_detects_price_change(market):
    before = pub.content_fingerprint(market)
    with sqlite3.connect(market) as c:
        c.execute("UPDATE daily_stock SET collected_at='later',collection_mode='daily'")
    assert pub.content_fingerprint(market) == before
    with sqlite3.connect(market) as c:
        c.execute("UPDATE daily_stock SET close=11 WHERE symbol='S1'")
    assert pub.content_fingerprint(market) != before


@pytest.mark.parametrize('failure', [None, 'upload', 'digest', 'race'])
def test_pointer_is_published_only_after_verified_upload(market, monkeypatch, failure):
    root = market.parents[1]
    evidence = root / 'data/evidence.db'
    with sqlite3.connect(evidence) as c:
        c.execute('CREATE TABLE test_cases(id INTEGER)')
    monkeypatch.setattr(pub, 'ROOT', root)
    monkeypatch.setenv('SCREENER_DB', str(market))
    monkeypatch.setattr(pub, 'credentials', lambda: 'fixture')
    monkeypatch.setattr(pub, 'build', lambda out, source: build(out, source, evidence))
    events = []

    class Response:
        def __init__(self, data, status=200): self.data, self.status_code = data, status
        def json(self): return self.data

    class Session:
        def __init__(self): self.headers = {}; self.reads = 0
        def get(self, url, **kwargs):
            if url == pub.API: return Response({'private': True})
            self.reads += 1
            return Response({'sha': 'other' if failure == 'race' and self.reads > 1 else 'old',
                             'content': base64.b64encode(b'{"data_through":"2026-11-27"}').decode()})
        def post(self, url, **kwargs):
            if url.endswith('/releases'):
                events.append('release')
                return Response({'upload_url': 'https://uploads.github.com/repos/thanhnha39/stock_screener/releases/1/assets{?name}', 'html_url': 'private-release'})
            events.append('upload')
            if failure == 'upload': return Response({}, 503)
            digest = hashlib.sha256(kwargs['data'].read()).hexdigest()
            return Response({'url': pub.API + '/releases/assets/1', 'digest': 'sha256:' + ('0' * 64 if failure == 'digest' else digest)})
        def put(self, url, **kwargs):
            events.append('pointer')
            body = json.loads(base64.b64decode(kwargs['json']['content']))
            assert body['data_through'] == '2026-11-30'
            assert body['coverage_pct'] == 80
            assert 'fixture' not in json.dumps(body)
            return Response({'commit': {'sha': 'new'}})

    monkeypatch.setattr(pub.requests, 'Session', Session)
    if failure:
        with pytest.raises(RuntimeError): pub.publish('2026-11-30')
        assert 'pointer' not in events
    else:
        assert pub.publish('2026-11-30')['status'] == 'PUBLISHED'
        assert events == ['release', 'upload', 'pointer']


def test_isolated_database_never_auto_publishes(tmp_path, monkeypatch):
    monkeypatch.setattr(pub, 'publish', lambda *_: pytest.fail('Must not publish a test database'))
    pub.after_eod(tmp_path / 'test.db', '2026-11-30')


def test_publish_failure_does_not_fail_ingestion(market, monkeypatch):
    monkeypatch.setattr(pub, 'ROOT', market.parents[1])
    def fail(*_): raise RuntimeError('fixture')
    monkeypatch.setattr(pub, 'publish', fail)
    pub.after_eod(market, '2026-11-30')
