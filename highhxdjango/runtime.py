import json, sqlite3
from pathlib import Path
from contextlib import closing
from django.conf import settings
LIMITS={'RATE_LIMIT':(0,1000000,0),'RATE_WINDOW':(1,3600,60),'SLOW_SQL_MS':(1,60000,100),'RETENTION_SECONDS':(60,2678400,604800),'HISTORY_MAX_EVENTS':(100,1000000,100000),'APDEX_MS':(1,60000,300)}
def connection():
    path=getattr(settings,'HIGHHXDJANGO',{}).get('RUNTIME_PATH',Path(getattr(settings, 'BASE_DIR', Path.cwd()))/'highhxdjango-settings.sqlite3')
    db=sqlite3.connect(str(path),timeout=5); db.execute('CREATE TABLE IF NOT EXISTS config (key TEXT PRIMARY KEY,value INTEGER)'); return db
def read_settings():
    with closing(connection()) as db: return dict(db.execute('SELECT key,value FROM config'))
def write_settings(data):
    with closing(connection()) as db,db: db.executemany('INSERT OR REPLACE INTO config VALUES (?,?)',data.items())
