"""Create a sanitized, static demo bundle without modifying operational databases."""
import hashlib
import json
import re
import sqlite3
import zipfile
from contextlib import closing
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data' / 'render-demo'


def copy_database(source, destination):
    with closing(sqlite3.connect(source.resolve().as_uri() + '?mode=ro', uri=True)) as src:
        with closing(sqlite3.connect(destination)) as dst:
            src.backup(dst)


def build(output_dir=None, source_market=None, source_evidence=None):
    out = Path(output_dir or OUT)
    out.mkdir(parents=True, exist_ok=True)
    bundle = out / 'demo-data.zip'
    if bundle.exists():
        raise RuntimeError('Bundle already exists; use a new version instead of overwriting it')
    market, evidence = out / 'market.db', out / 'evidence.db'
    copy_database(Path(source_market or ROOT / 'data/screener.db'), market)
    copy_database(Path(source_evidence or ROOT / 'data/audit/evidence.db'), evidence)
    with closing(sqlite3.connect(market)) as c:
        # Raw provider payloads are unnecessary for the public demonstration.
        c.execute('DELETE FROM raw_responses')
        # Preserve collection status/counts, remove free-text transport details.
        c.execute("UPDATE collection_log SET detail='Transport details omitted in demo export'")
        c.commit()
        c.execute('VACUUM')
        summary = dict(zip(('rows', 'first_date', 'last_date'), c.execute(
            "SELECT COUNT(*),MIN(trade_date),MAX(trade_date) FROM daily_stock WHERE source='ssi'"
        ).fetchone()))
    with closing(sqlite3.connect(evidence)) as c:
        c.execute('VACUUM')
    from dotenv import dotenv_values
    secrets = [str(v).encode() for k, v in dotenv_values(ROOT / '.env').items()
               if v and len(str(v)) >= 12 and re.search('token|secret|password|api.?key', k, re.I)]
    pattern = rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|github_pat_[A-Za-z0-9_]{30,}|gh[pousr]_[A-Za-z0-9]{30,}|eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}'
    for p in (market, evidence):
        data = p.read_bytes()
        if any(secret in data for secret in secrets) or re.search(pattern, data):
            raise RuntimeError('Credential scan failed; do not publish this bundle')
    manifest = dict(version=1, created_at=datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).isoformat(),
                    mode='static_academic_demo', market=summary,
                    redactions=['raw_responses removed', 'collection_log.detail redacted'],
                    files={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (market, evidence)})
    with zipfile.ZipFile(bundle, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in (market, evidence):
            z.write(p, p.name)
        z.writestr('manifest.json', json.dumps(manifest, ensure_ascii=False, indent=2))
    result = dict(**manifest, bundle_sha256=hashlib.sha256(bundle.read_bytes()).hexdigest(),
                  compressed_bytes=bundle.stat().st_size)
    (out / 'manifest.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    return result


if __name__ == '__main__':
    print(json.dumps(build(), ensure_ascii=False, indent=2))
