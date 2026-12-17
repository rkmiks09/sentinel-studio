"""Operator-run local backup: SQLite online backup, verified before publication.
No external transmission and no in-place restore. Metadata is still plaintext.
"""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import os
from pathlib import Path
import sqlite3
from uuid import uuid4


def default_dir():
    return Path(os.environ.get('LOCALAPPDATA',Path.home()/'.local/share'))/'SentinelStudioPreview'


def check_database(path):
    with closing(sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True,timeout=10)) as c:
        if c.execute('PRAGMA integrity_check').fetchall()!=[('ok',)]: raise ValueError('SQLite integrity check failed')
        if c.execute('PRAGMA foreign_key_check').fetchone(): raise ValueError('Foreign-key integrity check failed')
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='workspaces'").fetchone():raise ValueError('Not a Sentinel Studio database')


def snapshot(source, dest):
    source=Path(source).resolve(); dest=Path(dest).resolve()
    if source==dest or not source.is_file() or dest.exists(): raise ValueError('Source must exist and destination must be a fresh path')
    dest.parent.mkdir(parents=True,exist_ok=True)
    temp=dest.with_name('.'+dest.name+'.'+uuid4().hex+'.partial')
    try:
        with closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True,timeout=10)) as src,closing(sqlite3.connect(temp)) as dst:
            src.backup(dst);dst.commit()
        check_database(temp)
        # Exclusive publication, avoiding overwrites even if a destination appeared during copy.
        with dest.open('xb') as out:
            try:
                with temp.open('rb') as f:
                    while chunk:=f.read(1024*1024):out.write(chunk)
                out.flush();os.fsync(out.fileno())
            except Exception:
                out.close();dest.unlink(missing_ok=True);raise
        try:check_database(dest)
        except Exception:dest.unlink(missing_ok=True);raise
    finally:temp.unlink(missing_ok=True)
    return dest


def main():
    p=argparse.ArgumentParser(description='Local SQLite backup and isolated recovery verification. Never overwrites live data.')
    p.add_argument('--data-dir',type=Path,default=default_dir());p.add_argument('--output',type=Path);p.add_argument('--verify',type=Path)
    p.add_argument('--restore-test',type=Path,help='Copy a verified backup into a NEW isolated directory for a recovery drill');p.add_argument('--test-dir',type=Path)
    a=p.parse_args()
    if sum(bool(x) for x in (a.output,a.verify,a.restore_test))>1:p.error('Select one operation')
    if a.verify:check_database(a.verify);print('Backup integrity verified. Passphrase/decryption must still be tested.');return
    if a.restore_test:
        if not a.test_dir or a.test_dir.exists():p.error('Choose a new, nonexistent --test-dir')
        check_database(a.restore_test);dest=snapshot(a.restore_test,a.test_dir/'studio.sqlite3');print('Isolated recovery copy:',dest);print('Launch with: python -m sentinel --data-dir "'+str(a.test_dir)+'" --port 8766');return
    source=a.data_dir/'studio.sqlite3';output=a.output or a.data_dir/'backups'/('studio-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.sqlite3')
    print('Verified local backup:',snapshot(source,output));print('Protect backup like the original. Metadata is plaintext. Keep your vault passphrase separately.')

if __name__=='__main__':main()
