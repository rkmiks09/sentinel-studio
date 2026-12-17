import sqlite3
import pytest
from fastapi.testclient import TestClient
from sentinel.app import create_app
from sentinel.db import DB

TOKEN='synthetic-test-token'
HEAD={'Authorization':'Bearer '+TOKEN}
BASE='http://127.0.0.1:8765'
@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path/'studio.db',TOKEN),base_url=BASE,headers=HEAD) as c: yield c

def post(c,path,body):
    r=c.post(path,json=body); assert r.status_code in (200,201),r.text; return r.json()
def scope(c,alias='Example'):
    w=post(c,'/api/workspaces',{'alias':alias})['id']; a=post(c,f'/api/workspaces/{w}/accounts',{'alias':'Test','environment':'test'})['id']; return w,a,f'/api/workspaces/{w}/accounts/{a}/investigations'
def investigation(c,path,scenario='availability'):
    i=post(c,path,{'title':'Test','scenario':scenario})['id']; return path+'/'+i

def test_health_and_registry(client):
    h=client.get('/api/health').json(); assert h['mode']=='synthetic_only' and not h['aws_calls'] and not h['ai_calls']; agents=client.get('/api/agents').json(); assert len(agents)==27 and len({a['id'] for a in agents})==27

def test_auth_and_origin(client):
    assert client.get('/api/workspaces',headers={'Authorization':'Bearer wrong'}).status_code==401
    assert client.get('/api/workspaces',headers={'Origin':'https://untrusted.example'}).status_code==403
    assert client.get('/api/workspaces',headers={'Host':'evil.example'}).status_code==403
    assert 'frame-ancestors' in client.get('/').headers['content-security-policy']

def test_create_rename_archive_restore(client):
    w,a,p=scope(client); r=client.patch(f'/api/workspaces/{w}',json={'alias':'Renamed'}); assert r.json()['alias']=='Renamed' and r.json()['id']==w
    assert client.patch(f'/api/workspaces/{w}',json={'archived':True}).json()['archived']==1
    assert client.post(f'/api/workspaces/{w}/accounts',json={'alias':'New'}).status_code==409
    assert client.patch(f'/api/workspaces/{w}',json={'archived':False}).json()['archived']==0
    assert len(client.get(f'/api/workspaces/{w}/accounts').json())==1

def test_account_isolation(client):
    w,a,p=scope(client,'A'); w2,a2,p2=scope(client,'B'); r=investigation(client,p)
    assert client.get(f'/api/workspaces/{w2}/accounts/{a}/investigations').status_code==404
    assert client.get(p2+'/'+r.rsplit('/',1)[1]+'/events').status_code==404
    assert client.post(p2+'/'+r.rsplit('/',1)[1]+'/step',json={}).status_code==404
    assert client.get(p2).json()==[]
    a3=post(client,f'/api/workspaces/{w}/accounts',{'alias':'Other'})['id']; assert client.get(f'/api/workspaces/{w}/accounts/{a3}/investigations').json()==[]

@pytest.mark.parametrize('scenario',['availability','cost','backup','security'])
def test_protocol_bounded_and_persisted(client,scenario):
    _,_,p=scope(client); r=investigation(client,p,scenario)
    for _ in range(6): assert post(client,r+'/step',{})['event']['kind']=='synthetic'
    assert post(client,r+'/step',{})['event'] is None
    result=client.get(r+'/events').json(); assert result['investigation']['status']=='completed'; assert len(result['events'])==6
    assert all(e['workspace_id'] and e['account_id'] and e['investigation_id'] and e['kind']=='synthetic' for e in result['events'])

def test_cancel(client):
    _,_,p=scope(client); r=investigation(client,p); post(client,r+'/step',{}); assert post(client,r+'/cancel',{})['status']=='cancelled'; assert post(client,r+'/step',{})['event'] is None; assert len(client.get(r+'/events').json()['events'])==1

def test_input(client):
    assert client.post('/api/workspaces',json={'alias':' '}).status_code==422
    assert client.post('/api/workspaces',json={'alias':'x','secret':'bad'}).status_code==422
    assert client.post('/api/workspaces',json={'alias':'a'*17000}).status_code==413
    assert client.post('/api/workspaces',content='x').status_code==415

def test_restart(tmp_path):
    path=tmp_path/'persistent.db'
    with TestClient(create_app(path,TOKEN),base_url=BASE,headers=HEAD) as c:
        w,a,p=scope(c); r=investigation(c,p); post(c,r+'/step',{})
    with TestClient(create_app(path,TOKEN),base_url=BASE,headers=HEAD) as c:
        assert c.get('/api/workspaces').json()[0]['id']==w
        assert len(c.get(r+'/events').json()['events'])==1
        post(c,r+'/step',{}); assert len(c.get(r+'/events').json()['events'])==2

def test_database_foreign_keys(tmp_path):
    db=DB(tmp_path/'db'); db.init()
    with pytest.raises(sqlite3.IntegrityError):
        with db.connect() as c: c.execute("INSERT INTO accounts VALUES('a','missing','test','test','now')")

def test_static_assets(client):
    for p in ('/','/static/app.js','/static/style.css'): assert client.get(p).status_code==200
