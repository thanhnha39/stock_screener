"""Publish a verified EOD snapshot, then commit only its pointer to main.

No live database writes, financial parameter changes or locked-report reruns.
Git credentials stay on the collector computer. Render needs read access only.
"""
import argparse
import base64
import hashlib
import json
import logging
import os
import sqlite3
import statistics
import subprocess
import uuid
from contextlib import closing
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
from dotenv import load_dotenv

from build_demo_bundle import build, ROOT
from render_demo_start import extract_verified

API = 'https://api.github.com/repos/thanhnha39/stock_screener'
CONFIG_PATH = '/contents/config/render_demo.json'
LOG = logging.getLogger('demo_publish')


def snapshot_status(path, expected_date):
    """Publication gates are operational checks, not changes to scoring rules."""
    with closing(sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True)) as c:
        latest = c.execute("SELECT MAX(trade_date) FROM daily_stock WHERE source='ssi'").fetchone()[0]
        present = c.execute("SELECT COUNT(*) FROM daily_stock WHERE source='ssi' AND trade_date=?", (expected_date,)).fetchone()[0]
        active = c.execute("SELECT COUNT(*) FROM symbols WHERE lower(status)='active'").fetchone()[0]
        score_date = c.execute('SELECT MIN(trade_date),MAX(trade_date) FROM latest_scores').fetchone()
        eligible = c.execute('SELECT COUNT(*) FROM latest_scores WHERE eligible=1 AND composite IS NOT NULL AND trade_date=?', (expected_date,)).fetchone()[0]
        recent = [r[0] for r in c.execute("SELECT COUNT(*) n FROM daily_stock WHERE source='ssi' AND trade_date<? GROUP BY trade_date HAVING n>=500 ORDER BY trade_date DESC LIMIT 5", (expected_date,))]
        normal = statistics.median(recent) if recent else present
        if latest != expected_date:
            raise ValueError('Expected EOD session does not match latest stored session')
        if active == 0 or present < 500 or present / active < .50 or present < .90 * normal:
            raise ValueError('EOD coverage below publication gate: 500 rows, 50% active and 90% recent median required')
        if score_date != (expected_date, expected_date) or eligible == 0:
            raise ValueError('Scores have not been published for the target session')
        if c.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
            raise ValueError('SQLite integrity check failed')
        return dict(data_through=latest, latest_rows=present, active_symbols=active,
                    coverage_pct=round(100 * present / active, 2), recent_median_rows=normal,
                    eligible=eligible)


def content_fingerprint(path):
    """Ignore repeated collection timestamps/logs; detect changed market/features."""
    digest = hashlib.sha256()
    with closing(sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True)) as c:
        for table in ('daily_stock', 'index_daily', 'symbols', 'latest_scores', 'latest_factors', 'historical_factors'):
            info = c.execute('PRAGMA table_info(' + table + ')').fetchall()
            columns = [r[1] for r in info if r[1] not in ('collected_at', 'collection_mode', 'asof_date')]
            order = [r[1] for r in sorted(info, key=lambda r: r[5]) if r[5]] or columns
            fields = ','.join('"' + col + '"' for col in columns)
            ordering = ','.join('"' + col + '"' for col in order)
            digest.update(table.encode())
            for row in c.execute('SELECT ' + fields + ' FROM ' + table + ' ORDER BY ' + ordering):
                digest.update(json.dumps(row, ensure_ascii=False, separators=(',', ':')).encode())
                digest.update(b'\n')
    return digest.hexdigest()


def credentials():
    explicit = os.getenv('DEMO_PUBLISH_TOKEN', '').strip()
    if explicit:
        return explicit
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GCM_INTERACTIVE='Never')
    result = subprocess.run(['git', '-c', 'safe.directory=' + ROOT.as_posix(), 'credential', 'fill'],
                            input='protocol=https\nhost=github.com\n\n', text=True,
                            capture_output=True, cwd=ROOT, env=env, timeout=30)
    fields = dict(line.split('=', 1) for line in result.stdout.splitlines() if '=' in line)
    if result.returncode or not fields.get('password'):
        raise RuntimeError('No noninteractive GitHub write credential; configure DEMO_PUBLISH_TOKEN locally')
    return fields['password']


def checked(response):
    if response.status_code not in (200, 201):
        # Never include request URLs, headers, raw response bodies or credentials.
        raise RuntimeError('GitHub publication request failed (HTTP %s)' % response.status_code)
    return response.json()


def read_pointer(session):
    record = checked(session.get(API + CONFIG_PATH, params={'ref': 'main'}, timeout=30))
    return record, json.loads(base64.b64decode(record['content']))


def publish(expected_date=None, dry_run=False):
    load_dotenv(ROOT / '.env')
    path = Path(os.getenv('SCREENER_DB') or ROOT / 'data/screener.db').resolve()
    if path != (ROOT / 'data/screener.db').resolve():
        raise ValueError('Automatic publication is restricted to the operational database, never a test/audit copy')
    if expected_date is None:
        with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as c:
            expected_date = c.execute("SELECT MAX(trade_date) FROM daily_stock WHERE source='ssi'").fetchone()[0]
    date.fromisoformat(expected_date)
    status = snapshot_status(path, expected_date)
    fingerprint = content_fingerprint(path)
    if dry_run:
        return dict(status='READY', source_fingerprint=fingerprint, **status)
    session = requests.Session()
    session.headers.update({'Authorization': 'Bearer ' + credentials(),
                            'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28'})
    repo = checked(session.get(API, timeout=30))
    if repo.get('private') is not True:
        raise RuntimeError('Refuse upload: repository must remain private')
    pointer, previous = read_pointer(session)
    if previous.get('data_through', '') > expected_date:
        raise ValueError('Refuse publication of an older session')
    if previous.get('source_fingerprint') == fingerprint:
        return dict(status='UNCHANGED', **status)
    version = 'demo-eod-' + datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).strftime('%Y%m%dT%H%M%S') + '-' + uuid.uuid4().hex[:6]
    out = ROOT / 'data/render-publications' / version
    result = build(out, path)
    snapshot = out / 'market.db'
    # Check the copied DB again: the collector may have updated while copying.
    status = snapshot_status(snapshot, expected_date)
    fingerprint = content_fingerprint(snapshot)
    verified = out / 'verified'
    verified.mkdir()
    extract_verified(out / 'demo-data.zip', verified)
    release = checked(session.post(API + '/releases', json={
        'tag_name': version, 'target_commitish': 'main', 'name': 'EOD demo ' + expected_date,
        'prerelease': True, 'draft': False,
        'body': 'Sanitized operational EOD snapshot; locked evaluation unchanged.\n' + json.dumps(status),
    }, timeout=30))
    upload_url = release['upload_url'].split('{')[0]
    if not upload_url.startswith('https://uploads.github.com/repos/thanhnha39/stock_screener/'):
        raise ValueError('Unexpected upload destination')
    with (out / 'demo-data.zip').open('rb') as stream:
        asset = checked(session.post(upload_url, params={'name': 'demo-data.zip'},
                                     headers={'Content-Type': 'application/zip'}, data=stream, timeout=180))
    digest = asset.get('digest')
    if digest != 'sha256:' + result['bundle_sha256']:
        raise RuntimeError('Uploaded asset digest does not match; pointer was not changed')
    # Optimistic concurrency: never overwrite another publisher/configuration edit.
    fresh, current = read_pointer(session)
    if fresh['sha'] != pointer['sha']:
        raise RuntimeError('Publication pointer changed concurrently; keep current version and retry later')
    updated = dict(asset_api_url=asset['url'], sha256=result['bundle_sha256'], version=version,
                   rows=result['market']['rows'], source_fingerprint=fingerprint, **status)
    content = base64.b64encode((json.dumps(updated, indent=2) + '\n').encode()).decode()
    commit = checked(session.put(API + CONFIG_PATH, json={
        'message': 'Publish verified EOD demo for ' + expected_date,
        'content': content, 'sha': fresh['sha'], 'branch': 'main',
    }, timeout=30))
    record = dict(status='PUBLISHED', version=version, commit=commit['commit']['sha'],
                  release=release['html_url'], **status)
    (out / 'publication.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
    return record


def after_eod(db_path, expected_date):
    """Publishing failure must not discard successfully collected local data."""
    if os.getenv('SCREENER_AUTO_PUBLISH_DEMO', '1') == '0':
        return
    if Path(db_path).resolve() != (ROOT / 'data/screener.db').resolve():
        return
    try:
        LOG.info('Online publication: %s', json.dumps(publish(expected_date)))
    except Exception as exc:
        LOG.error('Online publication not completed (%s); local EOD retained. Run publish_demo_update.py --dry-run for coverage.', type(exc).__name__)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--expected-date')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    try:
        print(json.dumps(publish(args.expected_date, args.dry_run), indent=2))
    except Exception as exc:
        print('Publication failed: ' + type(exc).__name__)
        raise SystemExit(1)
