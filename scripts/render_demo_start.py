"""Fetch the pinned private demo asset, verify it, then start the read-only API."""
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import zipfile
from contextlib import closing
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
MAX_DOWNLOAD = 150 * 1024 * 1024
MAX_DATABASE = 400 * 1024 * 1024


class DemoSetupError(RuntimeError):
    """Only fixed, credential-free diagnostic messages may use this exception."""


def download_error(status):
    hints = {
        401: 'Token invalid, expired or revoked; update DEMO_GITHUB_TOKEN.',
        403: 'GitHub denied access or rate limited the request; check Contents: Read-only permission.',
        404: 'Private asset not accessible; select stock_screener repository and Contents: Read-only.',
    }
    return DemoSetupError('GitHub HTTP %s. %s' %
                          (status, hints.get(status, 'Retry the deployment later.')))


def extract_verified(archive, target):
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        if len(names) != 3 or set(names) != {'market.db', 'evidence.db', 'manifest.json'}:
            raise ValueError('Unexpected demo archive contents')
        if z.getinfo('manifest.json').file_size > 65536:
            raise ValueError('Manifest too large')
        manifest = json.loads(z.read('manifest.json'))
        for name, table in [('market.db', 'daily_stock'), ('evidence.db', 'test_cases')]:
            if z.getinfo(name).file_size > MAX_DATABASE:
                raise ValueError('Database too large')
            dest = target / name
            with z.open(name) as src, dest.open('wb') as out:
                shutil.copyfileobj(src, out)
            if hashlib.sha256(dest.read_bytes()).hexdigest() != manifest['files'][name]:
                raise ValueError('Database checksum mismatch')
            with closing(sqlite3.connect(dest.resolve().as_uri() + '?mode=ro', uri=True)) as c:
                if c.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
                    raise ValueError('Database integrity check failed')
                c.execute('SELECT 1 FROM ' + table + ' LIMIT 1').fetchone()
        return manifest


def prepare():
    import requests
    pinned = json.loads((ROOT / 'config/render_demo.json').read_text(encoding='utf-8'))
    url = pinned['asset_api_url']
    if urlparse(url).scheme != 'https' or urlparse(url).hostname != 'api.github.com':
        raise ValueError('Demo asset must use the GitHub HTTPS API')
    token = os.environ.get('DEMO_GITHUB_TOKEN', '').strip()
    if not token:
        raise DemoSetupError('Missing DEMO_GITHUB_TOKEN in Render Environment. Add it to stock-screener-api and save.')
    base = Path(os.environ.get('SCREENER_DEMO_DIR', '/tmp/stock-screener-demo'))
    base.mkdir(parents=True, exist_ok=True)
    # Download is authenticated only to GitHub; never put the token in a URL/log.
    headers = {'Authorization': 'Bearer ' + token, 'Accept': 'application/octet-stream',
               'X-GitHub-Api-Version': '2022-11-28'}
    with tempfile.TemporaryDirectory(dir=base) as temp:
        staging = Path(temp)
        archive = staging / 'demo.zip'
        with requests.get(url, headers=headers, timeout=(15, 120), stream=True) as r:
            if r.status_code != 200:
                raise download_error(r.status_code)
            size = 0
            digest = hashlib.sha256()
            with archive.open('wb') as out:
                for chunk in r.iter_content(1024 * 1024):
                    size += len(chunk)
                    if size > MAX_DOWNLOAD:
                        raise ValueError('Demo download exceeds size limit')
                    digest.update(chunk)
                    out.write(chunk)
        if digest.hexdigest() != pinned['sha256']:
            raise ValueError('Demo archive checksum mismatch')
        manifest = extract_verified(archive, staging)
        for name in ('market.db', 'evidence.db'):
            os.replace(staging / name, base / name)
    # Override former /var/data settings: Render Free has no persistent disk.
    os.environ['SCREENER_DB'] = str(base / 'market.db')
    os.environ['SCREENER_AUDIT_DB'] = str(base / 'evidence.db')
    os.environ['SCREENER_DEMO_MODE'] = '1'
    os.environ['SCREENER_DEMO_VERSION'] = pinned.get('version', pinned['sha256'])
    if all(key in pinned for key in ('latest_rows', 'active_symbols', 'coverage_pct')):
        os.environ['SCREENER_DEMO_COVERAGE'] = json.dumps({
            'rows': pinned['latest_rows'], 'active_symbols': pinned['active_symbols'],
            'coverage_pct': pinned['coverage_pct'],
        })
    os.environ.pop('DEMO_GITHUB_TOKEN', None)
    print('Verified EOD demo through %s (%s rows)' %
          (manifest['market']['last_date'], manifest['market']['rows']), flush=True)
    return manifest


def main():
    try:
        prepare()
    except DemoSetupError as exc:
        print('Demo bootstrap failed: ' + str(exc), file=sys.stderr, flush=True)
        return 1
    except Exception as exc:
        # Do not print transport exception text: it can contain request metadata.
        print('Demo bootstrap failed: ' + type(exc).__name__, file=sys.stderr)
        return 1
    return subprocess.call([sys.executable, '-m', 'uvicorn', 'screener.api.main:app',
                            '--host', '0.0.0.0', '--port', os.environ.get('PORT', '10000')])


if __name__ == '__main__':
    raise SystemExit(main())
