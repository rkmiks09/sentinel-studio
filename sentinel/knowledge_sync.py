"""Opt-in public documentation cache; no AWS credentials, AI or customer input.
Downloads only fixed official AWS documentation pages, one at a time. Review
AWS terms before caching; never redistribute the downloaded content.
"""
import argparse, re, os, sqlite3
from pathlib import Path
from html.parser import HTMLParser
from datetime import datetime,timezone
import httpx
from .knowledge import SEEDS,BASE
MAX_BYTES=1_500_000
SCHEMA='CREATE TABLE IF NOT EXISTS public_docs(id TEXT PRIMARY KEY,title TEXT NOT NULL,url TEXT NOT NULL,fetched_at TEXT NOT NULL,body TEXT NOT NULL)'
class Extract(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.skip=[];self.parts=[]
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style','nav','header','footer','noscript','svg','aside'): self.skip.append(tag)
        elif not self.skip and tag in ('p','div','li','h1','h2','h3','h4','br','tr'):self.parts.append('\n')
    def handle_endtag(self,tag):
        if self.skip and self.skip[-1]==tag:self.skip.pop()
        elif not self.skip and tag in ('p','div','li','h1','h2','h3','h4','tr'):self.parts.append('\n')
    def handle_data(self,data):
        if not self.skip:self.parts.append(data)
    def result(self):return '\n'.join(s for x in ''.join(self.parts).splitlines() if (s:=' '.join(x.split())))[:180000]

def cache(client,db_path,topics):
    db_path=Path(db_path);db_path.parent.mkdir(parents=True,exist_ok=True)
    ok=[];failed=[]
    with sqlite3.connect(db_path,timeout=15) as db:
        db.execute(SCHEMA)
        for i,title,path,_ in SEEDS:
            if i not in topics:continue
            url=BASE+path
            try:
                with client.stream('GET',url,headers={'User-Agent':'SentinelStudio-PublicDocs/0.4'}) as r:
                    r.raise_for_status()
                    if not r.headers.get('content-type','').lower().startswith('text/html'):raise ValueError('Expected HTML')
                    raw=bytearray()
                    for chunk in r.iter_bytes():
                        raw.extend(chunk)
                        if len(raw)>MAX_BYTES:raise ValueError('Too large')
                parser=Extract();parser.feed(raw.decode('utf-8',errors='replace'));body=parser.result()
                if len(body)<400:raise ValueError('Insufficient text')
                db.execute('INSERT OR REPLACE INTO public_docs VALUES(?,?,?,?,?)',(i,title,url,datetime.now(timezone.utc).isoformat(),body));db.commit();ok.append(i)
            except (httpx.HTTPError,ValueError,UnicodeError) as e:failed.append((i,type(e).__name__))
    return ok,failed

def main():
    p=argparse.ArgumentParser();p.add_argument('--topics',nargs='+',choices=[x[0] for x in SEEDS],default=None);p.add_argument('--all',action='store_true');p.add_argument('--accept-public-docs-cache',action='store_true');a=p.parse_args()
    if not a.accept_public_docs_cache:p.error('Review AWS documentation terms and explicitly authorize public-document caching. No network request made.')
    topics=[x[0] for x in SEEDS] if a.all else a.topics or ['alb','ec2','vpc','backup','iam','cost']
    dest=Path(os.environ.get('LOCALAPPDATA',Path.home()/'.local/share'))/'SentinelStudioPreview'/'public_knowledge.sqlite3'
    with httpx.Client(timeout=20,follow_redirects=False,trust_env=False) as c:ok,failed=cache(c,dest,topics)
    print('Cached:',', '.join(ok) or 'none');print('Skipped/failed:',failed);print('Local public cache:',dest)
if __name__=='__main__':main()
