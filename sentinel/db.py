import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import uuid4

def uid(): return str(uuid4())
def now(): return datetime.now(timezone.utc).isoformat()

SCHEMA = '''
CREATE TABLE IF NOT EXISTS workspaces(id TEXT PRIMARY KEY, alias TEXT NOT NULL, archived INTEGER NOT NULL DEFAULT 0 CHECK(archived IN (0,1)), created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS accounts(id TEXT PRIMARY KEY, workspace_id TEXT NOT NULL REFERENCES workspaces(id), alias TEXT NOT NULL, environment TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE(workspace_id,id));
CREATE TABLE IF NOT EXISTS investigations(id TEXT PRIMARY KEY, workspace_id TEXT NOT NULL, account_id TEXT NOT NULL, title TEXT NOT NULL, scenario TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE(workspace_id,account_id,id), FOREIGN KEY(workspace_id,account_id) REFERENCES accounts(workspace_id,id));
CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT NOT NULL UNIQUE, workspace_id TEXT NOT NULL, account_id TEXT NOT NULL, investigation_id TEXT NOT NULL, sender TEXT NOT NULL, receiver TEXT NOT NULL, message TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind='synthetic'), created_at TEXT NOT NULL, FOREIGN KEY(workspace_id,account_id,investigation_id) REFERENCES investigations(workspace_id,account_id,id));
CREATE INDEX IF NOT EXISTS events_scope ON events(workspace_id,account_id,investigation_id,seq);
CREATE TABLE IF NOT EXISTS schema_version(version INTEGER PRIMARY KEY);
INSERT OR IGNORE INTO schema_version VALUES(1);
'''
class DB:
    def __init__(self,path): self.path=path
    @contextmanager
    def connect(self):
        c=sqlite3.connect(self.path,timeout=10)
        c.row_factory=sqlite3.Row
        c.execute('PRAGMA foreign_keys=ON')
        try:
            with c: yield c
        finally: c.close()
    def init(self):
        with self.connect() as c:
            c.execute('PRAGMA journal_mode=WAL')
            c.executescript(SCHEMA)
