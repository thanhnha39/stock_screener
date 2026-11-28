import sqlite3
import pytest
from screener.audit.readonly import ReadOnlyDatabase
from screener.audit.guards import LockedMarketDatabase
from screener.store.db import Database

@pytest.mark.tc(id='TC-DATA-RO-01',group='Dữ liệu',title='Read-only API handle cannot write',expected='SQLite rejects writes while SELECT succeeds')
def test_readonly_handle_refuses_writes(tmp_path):
 p=tmp_path/'read.db';c=sqlite3.connect(p);c.execute('CREATE TABLE sample(x)');c.execute('INSERT INTO sample VALUES(1)');c.commit();c.close()
 db=ReadOnlyDatabase(p);assert db.query('SELECT x FROM sample').iloc[0,0]==1
 with pytest.raises(Exception):db.query('DELETE FROM sample')
 db.close()

@pytest.mark.tc(id='TC-DATA-RO-02',group='Dữ liệu',title='Operational ingestion blocks pre-cutoff overwrites',expected='Keep old close, allow new session, record auxiliary warning')
def test_operational_guard_on_fixture(tmp_path,monkeypatch):
 monkeypatch.setenv('SCREENER_AUDIT_DB',str(tmp_path/'evidence.db'));p=tmp_path/'market.db'
 db=Database(p);db.upsert('daily_stock',[dict(symbol='FPT',source='ssi',trade_date='2026-11-17',close=10.)]);db.close()
 guarded=LockedMarketDatabase(p);assert guarded.upsert('daily_stock',[dict(symbol='FPT',source='ssi',trade_date='2026-11-17',close=11.)])==0
 assert guarded.query('SELECT close FROM daily_stock').iloc[0,0]==10.
 assert guarded.upsert('daily_stock',[dict(symbol='FPT',source='ssi',trade_date='2026-11-18',close=12.)])==1
 guarded.close()
 with sqlite3.connect(tmp_path/'evidence.db') as c:assert c.execute('SELECT mode FROM data_change_log').fetchone()[0]=='production'
