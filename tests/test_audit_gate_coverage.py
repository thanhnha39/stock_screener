import importlib.util,sys,json
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import lock_spec
from screener.store.db import Database

@pytest.mark.tc(id='TC-LOCK-AUDIT-01',group='Khóa',title='Build lock in isolated fixture and verify fingerprint',expected='Temporary lock matches only temporary data; real lock untouched')
def test_lock_cli_on_isolated_database(tmp_path,monkeypatch):
 root=Path(__file__).resolve().parents[1];(tmp_path/'config').mkdir();(tmp_path/'config/spec_v1.yaml').write_bytes((root/'config/spec_v1.yaml').read_bytes())
 db=Database(tmp_path/'fixture.db');db.upsert('daily_stock',[dict(symbol='FPT',trade_date='2026-11-17',source='ssi',close=20000.)]);db.close()
 monkeypatch.chdir(tmp_path);monkeypatch.setenv('SCREENER_DB',str(tmp_path/'fixture.db'));monkeypatch.setenv('SCREENER_LOCK_ASOF','2026-11-17')
 lock_spec.main();saved=json.loads((tmp_path/'config/spec_v1_1.lock.json').read_text());assert saved['data']['rows']==1
 assert lock_spec.require_lock(verify_repository=False)['data']['sha256']==saved['data']['sha256']

@pytest.mark.tc(id='TC-LOCK-AUDIT-02',group='Khóa',title='Lock builder refuses absent DB or missing required config',expected='Failure before producing a lock')
def test_lock_cli_refuses_invalid_inputs(tmp_path,monkeypatch):
 root=Path(__file__).resolve().parents[1];(tmp_path/'config').mkdir();path=tmp_path/'config/spec_v1.yaml';path.write_bytes((root/'config/spec_v1.yaml').read_bytes());monkeypatch.chdir(tmp_path);monkeypatch.setenv('SCREENER_DB',str(tmp_path/'absent.db'))
 with pytest.raises(SystemExit):lock_spec.main()
 import yaml
 cfg=yaml.safe_load(path.read_text());cfg['evaluation']['attrition']=None;path.write_text(yaml.safe_dump(cfg))
 with pytest.raises(SystemExit):lock_spec.main()
