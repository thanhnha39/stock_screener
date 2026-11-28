"""Auxiliary audit storage; never writes to the market database."""
from __future__ import annotations
import json,os,sqlite3,uuid
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
ROOT=Path(__file__).resolve().parents[3]

def now():return datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).isoformat()
def path():return Path(os.getenv('SCREENER_AUDIT_DB') or ROOT/'data/audit/evidence.db')
SCHEMA='''
CREATE TABLE IF NOT EXISTS fault_test_runs(run_id TEXT,scenario_id TEXT,description TEXT,injected_fault TEXT,expected TEXT,observed TEXT,status TEXT,source_used TEXT,switched INTEGER,rows_written INTEGER,duration_ms REAL,mode TEXT,created_at TEXT);
CREATE TABLE IF NOT EXISTS crosscheck_prices(run_id TEXT,scope TEXT,symbol TEXT,trade_date TEXT,ssi_close REAL,other_close REAL,diff_bps REAL,within_threshold INTEGER,threshold_bps REAL,unit_note TEXT,created_at TEXT);
CREATE TABLE IF NOT EXISTS test_cases(run_id TEXT,tc_id TEXT,group_name TEXT,title TEXT,expected TEXT,nodeid TEXT,status TEXT,duration_s REAL,created_at TEXT);
CREATE TABLE IF NOT EXISTS quality_runs(run_id TEXT PRIMARY KEY,created_at TEXT,status TEXT,summary TEXT);
CREATE TABLE IF NOT EXISTS coverage_modules(run_id TEXT,module TEXT,stmts INTEGER,miss INTEGER,cover_pct REAL);
CREATE TABLE IF NOT EXISTS data_change_log(ts TEXT,symbol TEXT,trade_date TEXT,source TEXT,change_type TEXT,old_hash TEXT,new_hash TEXT,mode TEXT);
'''
def connect():
 p=path();p.parent.mkdir(parents=True,exist_ok=True);c=sqlite3.connect(p,timeout=30);c.executescript(SCHEMA);return c

def write(table,row):
 if table not in ('fault_test_runs','crosscheck_prices','test_cases','quality_runs','coverage_modules','data_change_log'):raise ValueError('Unknown evidence table')
 with connect() as c:c.execute(f"INSERT INTO {table}({','.join(row)}) VALUES({','.join('?' for _ in row)})",tuple(row.values()))

def read(table):
 if table not in ('fault_test_runs','crosscheck_prices','test_cases','quality_runs','coverage_modules','data_change_log','audit_checks'):raise ValueError('Unknown evidence table')
 if not path().exists():return []
 with sqlite3.connect(path().resolve().as_uri()+'?mode=ro',uri=True) as c:
  c.row_factory=sqlite3.Row
  if not c.execute("SELECT 1 FROM sqlite_master WHERE name=?",(table,)).fetchone():return []
  return [dict(r) for r in c.execute('SELECT * FROM '+table)]

def load(name):
 p=ROOT/'reports'/name
 return json.loads(p.read_text(encoding='utf-8-sig')) if p.exists() else None

def envelope(data,run_id=None):return dict(run_id=run_id or 'audit-current',generated_at=now(),data=data)
