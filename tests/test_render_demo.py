import hashlib
import importlib.util
import json
import sqlite3
import zipfile
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location('render_demo_start', Path(__file__).parents[1] / 'scripts/render_demo_start.py')
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)


@pytest.mark.parametrize('status', [401, 403, 404, 503])
def test_safe_download_error_is_actionable(status, monkeypatch, capsys):
    def fail():
        raise demo.download_error(status)
    monkeypatch.setattr(demo, 'prepare', fail)
    assert demo.main() == 1
    output = capsys.readouterr().err
    assert 'GitHub HTTP ' + str(status) in output
    assert 'Bearer' not in output


def test_unknown_transport_error_does_not_expose_token(monkeypatch, capsys):
    def fail():
        raise RuntimeError('sensitive fixture credential')
    monkeypatch.setattr(demo, 'prepare', fail)
    assert demo.main() == 1
    assert 'sensitive fixture credential' not in capsys.readouterr().err


def bundle(tmp_path, corrupt=False, extra=None):
    files = {}
    for name, table in [('market.db', 'daily_stock'), ('evidence.db', 'test_cases')]:
        p = tmp_path / name
        with sqlite3.connect(p) as c:
            c.execute('CREATE TABLE ' + table + '(id INTEGER)')
        files[name] = p.read_bytes()
    manifest = {'files': {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}}
    if corrupt:
        manifest['files']['market.db'] = '0' * 64
    path = tmp_path / 'demo.zip'
    with zipfile.ZipFile(path, 'w') as z:
        for name, data in files.items():
            z.writestr(name, data)
        z.writestr('manifest.json', json.dumps(manifest))
        if extra:
            z.writestr(extra, 'forbidden')
    out = tmp_path / 'out'
    out.mkdir()
    return path, out


def test_extracts_verified_sqlite_files(tmp_path):
    archive, out = bundle(tmp_path)
    demo.extract_verified(archive, out)
    assert (out / 'market.db').exists() and (out / 'evidence.db').exists()


def test_rejects_changed_database(tmp_path):
    archive, out = bundle(tmp_path, corrupt=True)
    with pytest.raises(ValueError, match='checksum'):
        demo.extract_verified(archive, out)


@pytest.mark.parametrize('extra', ['../escape.db', '.env', 'unexpected.db'])
def test_rejects_unexpected_or_escaping_archive_entries(tmp_path, extra):
    archive, out = bundle(tmp_path, extra=extra)
    with pytest.raises(ValueError, match='contents'):
        demo.extract_verified(archive, out)


def test_rejects_oversized_database(tmp_path, monkeypatch):
    archive, out = bundle(tmp_path)
    monkeypatch.setattr(demo, 'MAX_DATABASE', 1)
    with pytest.raises(ValueError, match='too large'):
        demo.extract_verified(archive, out)


def test_download_verifies_bundle_and_overrides_persistent_disk_paths(tmp_path, monkeypatch):
    import requests
    archive, _ = bundle(tmp_path)
    data = archive.read_bytes()
    # Enrich the fixture manifest with the non-financial deployment summary.
    with zipfile.ZipFile(archive) as z:
        entries = {name: z.read(name) for name in z.namelist()}
    manifest = json.loads(entries['manifest.json'])
    manifest['market'] = {'rows': 1, 'last_date': '2026-11-27'}
    entries['manifest.json'] = json.dumps(manifest).encode()
    with zipfile.ZipFile(archive, 'w') as z:
        for name, content in entries.items():
            z.writestr(name, content)
    data = archive.read_bytes()
    config = tmp_path / 'config'
    config.mkdir()
    (config / 'render_demo.json').write_text(json.dumps({
        'asset_api_url': 'https://api.github.com/repos/example/demo/releases/assets/1',
        'sha256': hashlib.sha256(data).hexdigest(),
    }))
    monkeypatch.setattr(demo, 'ROOT', tmp_path)
    monkeypatch.setenv('SCREENER_DEMO_DIR', str(tmp_path / 'runtime'))
    monkeypatch.setenv('DEMO_GITHUB_TOKEN', 'fixture-read-token')
    monkeypatch.setenv('SCREENER_DB', '/var/data/screener.db')
    monkeypatch.setenv('SCREENER_AUDIT_DB', '/var/data/evidence.db')
    calls = []

    class Response:
        status_code = 200
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def iter_content(self, size): yield data

    def get(url, **kwargs):
        calls.append((url, kwargs))
        return Response()

    monkeypatch.setattr(requests, 'get', get)
    demo.prepare()
    import os
    assert os.environ['SCREENER_DB'].endswith('market.db')
    assert Path(os.environ['SCREENER_DB']).exists()
    assert 'DEMO_GITHUB_TOKEN' not in os.environ
    assert calls[0][1]['headers']['Authorization'] == 'Bearer fixture-read-token'
    assert 'fixture-read-token' not in calls[0][0]
