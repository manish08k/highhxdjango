"""Bounded, shared event history; Redis or SQLite WAL."""
import json, sqlite3, time
from pathlib import Path
from contextlib import closing
from django.conf import settings
from .conf import option

def connect():
    db = sqlite3.connect(str(option('HISTORY_PATH', Path(getattr(settings, 'BASE_DIR', Path.cwd()))/'highhxdjango-history.sqlite3')), timeout=10)
    db.execute('PRAGMA journal_mode=WAL')
    db.execute('CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, ts REAL, payload TEXT)')
    db.execute('CREATE INDEX IF NOT EXISTS events_ts ON events(ts)')
    return db

def redis_client():
    import redis
    return redis.Redis.from_url(option('REDIS_URL'), socket_timeout=2, socket_connect_timeout=2)

def record(event):
    now=time.time(); event=dict(event, ts=now); payload=json.dumps(event)
    cap=max(1,int(option('HISTORY_MAX_EVENTS',100000)))
    if option('REDIS_URL'):
        with redis_client() as r:
            with r.pipeline() as p:
                p.lpush('highhxdjango:v5:events:'+str(option('PROJECT_ID','default')),payload); p.ltrim('highhxdjango:v5:events:'+str(option('PROJECT_ID','default')),0,cap-1); p.execute()
    else:
        with closing(connect()) as db, db:
            db.execute('DELETE FROM events WHERE ts < ?', (now-max(60,int(option('RETENTION_SECONDS',604800))),))
            db.execute('INSERT INTO events(ts,payload) VALUES (?,?)',(now,payload))
            db.execute('DELETE FROM events WHERE id <= (SELECT max(id) FROM events)-?',(cap,))

def read(start=0,end=None):
    end=time.time() if end is None else end
    if option('REDIS_URL'):
        with redis_client() as r: rows=[json.loads(x) for x in r.lrange('highhxdjango:v5:events:'+str(option('PROJECT_ID','default')),0,-1)]
        return [x for x in rows if start<=x['ts']<=end]
    with closing(connect()) as db:
        return [json.loads(x[0]) for x in db.execute('SELECT payload FROM events WHERE ts BETWEEN ? AND ? ORDER BY id DESC',(start,end))]
