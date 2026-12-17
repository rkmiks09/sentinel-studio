from pathlib import Path
from typing import Literal
import secrets
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict
from .db import DB, uid, now
from .agents import REGISTRY, SCENARIOS
from .council import register as register_council
from .knowledge import register as register_knowledge
from .system_health import health_snapshot
from .voice import register as register_voice
from .engineering import register as register_engineering

class Strict(BaseModel): model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
class Alias(Strict): alias:str=Field(min_length=1,max_length=80)
class WorkspacePatch(Strict): alias:str|None=Field(default=None,min_length=1,max_length=80); archived:bool|None=None
class Account( Alias ): environment:Literal['dev','test','uat','prod','other']='other'
class Investigation(Strict): title:str=Field(min_length=1,max_length=160); scenario:Literal['availability','cost','backup','security']

def create_app(db_path, token, port=8765):
    db=DB(db_path); db.init()
    app=FastAPI(title='Sentinel Studio preview',docs_url=None,redoc_url=None,openapi_url=None)
    host=f'127.0.0.1:{port}'; origin=f'http://{host}'
    static=Path(__file__).parent/'static'
    @app.exception_handler(RequestValidationError)
    async def safe_validation_error(req,exc):
        return JSONResponse({'detail':'Invalid request fields or values. Check input limits.'},status_code=422)
    @app.middleware('http')
    async def perimeter(req:Request,call_next):
        if req.headers.get('host') != host or req.headers.get('origin') not in (None,origin):
            return JSONResponse({'detail':'Local origin required'},status_code=403)
        if req.url.path.startswith('/api/') and not secrets.compare_digest(req.headers.get('authorization','').encode(),f'Bearer {token}'.encode()):
            return JSONResponse({'detail':'Local session required'},status_code=401)
        if req.url.path.startswith('/api/') and req.method in ('POST','PATCH','PUT'):
            if not req.headers.get('content-type','').startswith('application/json'):
                return JSONResponse({'detail':'JSON required'},status_code=415)
            try: n=int(req.headers.get('content-length','0'))
            except ValueError: n=-1
            limit=1_100_000 if req.url.path=='/api/voice/transcribe' else 2_800_000 if req.url.path.endswith('/evidence') else 1_000_000 if req.url.path.endswith('/inventory') else 65536 if req.url.path=='/api/engineering' else 16384
            if n<0 or n>limit: return JSONResponse({'detail':'Invalid request size'},status_code=413)
            chunks=[]; received=0
            async for chunk in req.stream():
                received+=len(chunk)
                if received>limit: return JSONResponse({'detail':'Request too large'},status_code=413)
                chunks.append(chunk)
            req._body=b''.join(chunks)  # cached request body replayed by Starlette middleware
        response=await call_next(req)
        response.headers.update({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','Cross-Origin-Resource-Policy':'same-origin','Cross-Origin-Opener-Policy':'same-origin','X-Frame-Options':'DENY','Permissions-Policy':'microphone=(self), camera=(), geolocation=()','Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"})
        return response
    def auth(req:Request):
        if not secrets.compare_digest(req.headers.get('authorization','').encode(),f'Bearer {token}'.encode()): raise HTTPException(401,'Local session required')
    def workspace(c,w,active=False):
        r=c.execute('SELECT * FROM workspaces WHERE id=?',(w,)).fetchone()
        if not r: raise HTTPException(404,'Workspace not found')
        if active and r['archived']: raise HTTPException(409,'Workspace archived')
        return r
    def account(c,w,a,active=False):
        workspace(c,w,active)
        r=c.execute('SELECT * FROM accounts WHERE workspace_id=? AND id=?',(w,a)).fetchone()
        if not r: raise HTTPException(404,'Account not found in workspace')
        return r
    def inv(c,w,a,i,active=False):
        account(c,w,a,active)
        r=c.execute('SELECT * FROM investigations WHERE workspace_id=? AND account_id=? AND id=?',(w,a,i)).fetchone()
        if not r: raise HTTPException(404,'Investigation not found in account')
        return r
    protected=[Depends(auth)]
    @app.get('/')
    def home(): return FileResponse(static/'index.html')
    @app.get('/api/health',dependencies=protected)
    def health(): return {'status':'ok','version':'1.0.0-rc.1','mode':'synthetic_only','aws_calls':False,'ai_calls':False,'council':'optional_explicit_approval'}
    @app.get('/api/system-health',dependencies=protected)
    def system_health(): return health_snapshot()
    @app.get('/api/agents',dependencies=protected)
    def agents(): return list(REGISTRY.values())
    @app.get('/api/workspaces',dependencies=protected)
    def workspaces():
        with db.connect() as c: return [dict(r) for r in c.execute('SELECT * FROM workspaces ORDER BY created_at')]
    @app.post('/api/workspaces',dependencies=protected,status_code=201)
    def create_workspace(body:Alias):
        i=uid()
        with db.connect() as c:
            c.execute('INSERT INTO workspaces(id,alias,created_at) VALUES(?,?,?)',(i,body.alias,now()))
            return dict(workspace(c,i))
    @app.patch('/api/workspaces/{w}',dependencies=protected)
    def patch_workspace(w:str,body:WorkspacePatch):
        with db.connect() as c:
            workspace(c,w)
            if body.alias is not None: c.execute('UPDATE workspaces SET alias=? WHERE id=?',(body.alias,w))
            if body.archived is not None: c.execute('UPDATE workspaces SET archived=? WHERE id=?',(int(body.archived),w))
            return dict(workspace(c,w))
    @app.get('/api/workspaces/{w}/accounts',dependencies=protected)
    def accounts(w:str):
        with db.connect() as c:
            workspace(c,w); return [dict(r) for r in c.execute('SELECT * FROM accounts WHERE workspace_id=? ORDER BY created_at',(w,))]
    @app.post('/api/workspaces/{w}/accounts',dependencies=protected,status_code=201)
    def create_account(w:str,body:Account):
        a=uid()
        with db.connect() as c:
            workspace(c,w,True); c.execute('INSERT INTO accounts VALUES(?,?,?,?,?)',(a,w,body.alias,body.environment,now())); return dict(account(c,w,a))
    @app.get('/api/workspaces/{w}/accounts/{a}/investigations',dependencies=protected)
    def investigations(w:str,a:str):
        with db.connect() as c:
            account(c,w,a); return [dict(r) for r in c.execute('SELECT * FROM investigations WHERE workspace_id=? AND account_id=? ORDER BY created_at DESC',(w,a))]
    @app.post('/api/workspaces/{w}/accounts/{a}/investigations',dependencies=protected,status_code=201)
    def create_investigation(w:str,a:str,body:Investigation):
        i=uid()
        with db.connect() as c:
            account(c,w,a,True); c.execute('INSERT INTO investigations VALUES(?,?,?,?,?,?,?)',(i,w,a,body.title,body.scenario,'ready',now())); return dict(inv(c,w,a,i))
    @app.get('/api/workspaces/{w}/accounts/{a}/investigations/{i}/events',dependencies=protected)
    def events(w:str,a:str,i:str):
        with db.connect() as c:
            r=inv(c,w,a,i); return {'investigation':dict(r),'events':[dict(e) for e in c.execute('SELECT * FROM events WHERE workspace_id=? AND account_id=? AND investigation_id=? ORDER BY seq',(w,a,i))]}
    @app.post('/api/workspaces/{w}/accounts/{a}/investigations/{i}/step',dependencies=protected)
    def step(w:str,a:str,i:str):
        with db.connect() as c:
            c.execute('BEGIN IMMEDIATE'); r=inv(c,w,a,i,True)
            n=c.execute('SELECT COUNT(*) FROM events WHERE workspace_id=? AND account_id=? AND investigation_id=?',(w,a,i)).fetchone()[0]
            script=SCENARIOS[r['scenario']]
            if r['status'] not in ('ready','running') or n>=len(script): return {'status':r['status'],'event':None}
            s,t,m=script[n]; eid=uid(); ts=now(); state='completed' if n+1==len(script) else 'running'
            c.execute('INSERT INTO events(id,workspace_id,account_id,investigation_id,sender,receiver,message,kind,created_at) VALUES(?,?,?,?,?,?,?,?,?)',(eid,w,a,i,s,t,m,'synthetic',ts))
            c.execute('UPDATE investigations SET status=? WHERE id=?',(state,i))
            return {'status':state,'event':{'id':eid,'sender':s,'receiver':t,'message':m,'kind':'synthetic','created_at':ts}}
    @app.post('/api/workspaces/{w}/accounts/{a}/investigations/{i}/cancel',dependencies=protected)
    def cancel(w:str,a:str,i:str):
        with db.connect() as c:
            c.execute('BEGIN IMMEDIATE'); r=inv(c,w,a,i,True)
            if r['status'] in ('ready','running'): c.execute('UPDATE investigations SET status=? WHERE id=?',('cancelled',i))
            return dict(inv(c,w,a,i))
    register_council(app,db,protected,account)
    register_knowledge(app,protected,db)
    register_voice(app,protected)
    register_engineering(app,protected)
    app.mount('/static',StaticFiles(directory=static),name='static')
    return app
