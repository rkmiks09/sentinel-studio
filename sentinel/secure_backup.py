"""Authenticated, chunked encrypted backup for local use. Never restores in place.
The live SQLite metadata is still plaintext. Temporary snapshots are created on
local storage; use an encrypted volume when required. No key or passphrase stored.
"""
import argparse, getpass, os, struct, tempfile
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from cryptography.exceptions import InvalidTag
from .backup import snapshot, check_database, default_dir

MAGIC=b'SENTINEL-BACKUP-1\x00'; CHUNK=1_048_576; HEADER_LEN=len(MAGIC)+20

def key(passphrase,salt):
    if len(passphrase)<12:raise ValueError('Use a unique backup passphrase of at least 12 characters')
    return Scrypt(salt=salt,length=32,n=2**15,r=8,p=1).derive(passphrase.encode('utf-8'))

def encrypt(src,dst,passphrase):
    src,dst=Path(src),Path(dst)
    header=MAGIC+os.urandom(20); aes=AESGCM(key(passphrase,header[len(MAGIC):len(MAGIC)+16]));prefix=header[-4:]
    # Exclusive output; on failure delete only the incomplete file we created.
    with src.open('rb') as inp, dst.open('xb') as out:
        try:
            out.write(header);i=0
            while True:
                data=inp.read(CHUNK); counter=i.to_bytes(8,'big');final=not data
                frame=aes.encrypt(prefix+counter,data,header+counter+bytes([final]));out.write(struct.pack('>I',len(frame)));out.write(frame)
                if final:break
                i+=1
            out.flush();os.fsync(out.fileno())
        except BaseException:
            out.close();dst.unlink(missing_ok=True);raise
    return dst

def decrypt(src,dst,passphrase):
    src,dst=Path(src),Path(dst)
    with src.open('rb') as inp:
        header=inp.read(HEADER_LEN)
        if len(header)!=HEADER_LEN or not header.startswith(MAGIC):raise ValueError('Not a supported encrypted Sentinel backup')
        aes=AESGCM(key(passphrase,header[len(MAGIC):len(MAGIC)+16]));prefix=header[-4:]
        with dst.open('xb') as out:
            try:
                i=0
                while True:
                    length=inp.read(4)
                    if len(length)!=4:raise ValueError('Backup incomplete')
                    n=struct.unpack('>I',length)[0]
                    if not 16<=n<=CHUNK+16:raise ValueError('Invalid backup frame')
                    frame=inp.read(n)
                    if len(frame)!=n:raise ValueError('Backup incomplete')
                    final=n==16;counter=i.to_bytes(8,'big')
                    try:data=aes.decrypt(prefix+counter,frame,header+counter+bytes([final]))
                    except InvalidTag:raise ValueError('Incorrect backup passphrase or damaged backup') from None
                    if final:
                        if inp.read(1):raise ValueError('Unexpected data after backup end')
                        break
                    out.write(data);i+=1
                out.flush();os.fsync(out.fileno())
            except BaseException:
                out.close();dst.unlink(missing_ok=True);raise
    return dst

def backup(data_dir,output,passphrase):
    data_dir=Path(data_dir); output=Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.sentinel-backup-',dir=data_dir) as d:
        temp=Path(d)/'verified.sqlite3';snapshot(data_dir/'studio.sqlite3',temp)
        return encrypt(temp,output,passphrase)

def restore_test(source,new_dir,passphrase):
    new_dir=Path(new_dir);new_dir.mkdir(parents=True,exist_ok=False);dest=new_dir/'studio.sqlite3'
    try:
        decrypt(source,dest,passphrase);check_database(dest)
    except BaseException:
        dest.unlink(missing_ok=True);new_dir.rmdir();raise
    return dest

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data-dir',type=Path,default=default_dir());p.add_argument('--output',type=Path);p.add_argument('--restore-test',type=Path);p.add_argument('--test-dir',type=Path);a=p.parse_args()
    if bool(a.output)==bool(a.restore_test) or (a.restore_test and not a.test_dir):p.error('Choose --output PATH or --restore-test PATH --test-dir NEW_DIRECTORY')
    password=getpass.getpass('Backup passphrase (12+ characters, separate from vault): ')
    try:
        if a.output:
            if password!=getpass.getpass('Confirm backup passphrase: '):p.error('Passphrases do not match')
            print('Encrypted backup written:',backup(a.data_dir,a.output,password))
        else:print('Isolated recovery copy verified:',restore_test(a.restore_test,a.test_dir,password),'\nThe original vault passphrase is also required to unlock records.')
    except (ValueError,OSError) as e:p.error(str(e))
if __name__=='__main__':main()
