"""Read-only SQLite handle for GET APIs, without schema migrations on connect."""
import sqlite3,threading
from pathlib import Path
import pandas as pd
class ReadOnlyDatabase:
 def __init__(self,path):
  self.path=str(path);self._lock=threading.Lock();self._c=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True,check_same_thread=False)
 def query(self,sql,params=()):
  with self._lock:return pd.read_sql_query(sql,self._c,params=params)
 def close(self):self._c.close()
