"""OS-backed, non-destructive single-server lock for one local data directory."""
from contextlib import contextmanager
import os

@contextmanager
def exclusive_data_dir(path):
    lock_path=path/'studio.server.lock'
    with lock_path.open('a+b') as f:
        if f.seek(0,os.SEEK_END)==0:
            f.write(b'\x00'); f.flush()
        f.seek(0)
        if os.name=='nt':
            import msvcrt
            try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            except OSError:raise RuntimeError('Another Sentinel server is using this data directory. Stop that server first or use a separate --data-dir.') from None
        else:
            import fcntl
            try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except OSError:raise RuntimeError('Another Sentinel server is using this data directory. Stop that server first or use a separate --data-dir.') from None
        try:yield
        finally:
            if os.name=='nt':
                f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
            else:fcntl.flock(f,fcntl.LOCK_UN)
