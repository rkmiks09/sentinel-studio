import argparse, os, secrets, threading, webbrowser, socket
from pathlib import Path
import uvicorn
from .app import create_app
from .backup import default_dir
from .instance_lock import exclusive_data_dir

def main():
    p=argparse.ArgumentParser(); p.add_argument('--port',type=int,default=8765); p.add_argument('--no-browser',action='store_true'); p.add_argument('--data-dir',type=Path,default=default_dir()); a=p.parse_args()
    if not 1024<=a.port<=65535: p.error('Port must be 1024–65535')
    with socket.socket() as sock:
        try: sock.bind(('127.0.0.1',a.port))
        except OSError: p.error(f'Port {a.port} already in use. Stop the verified prior Sentinel process or choose --port 8766.')
    data=a.data_dir.resolve(); data.mkdir(mode=0o700,parents=True,exist_ok=True)
    try:
        with exclusive_data_dir(data):
            token=secrets.token_urlsafe(32); url=f'http://127.0.0.1:{a.port}/#{token}'
            print('SENTINEL STUDIO | OPERATIONS INTELLIGENCE v1.0.0-rc.1',flush=True)
            print('Synthetic / redacted test data only. No AWS access. AI disabled unless explicitly configured.',flush=True)
            print('Open this private session URL if browser does not launch:',url,flush=True)
            if not a.no_browser: threading.Timer(1.5,lambda:webbrowser.open(url)).start()
            uvicorn.run(create_app(data/'studio.sqlite3',token,a.port),host='127.0.0.1',port=a.port,access_log=False)
    except RuntimeError as exc:
        p.error(str(exc))
if __name__=='__main__': main()
