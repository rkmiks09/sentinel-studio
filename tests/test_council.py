import base64, io, sqlite3
from PIL import Image
from fastapi.testclient import TestClient
from sentinel.app import create_app
import sentinel.council as council
from test_studio import TOKEN,HEAD,BASE,scope,post

PASS='unique-test-vault-password'
QUESTION='FAKE confidential case: EC2 instance fails health check'
def make_case(c):
    w,a,_=scope(c); p=f'/api/workspaces/{w}/accounts/{a}/council'; r=post(c,p,{'question':QUESTION});return p,r['id']
def unlock(c): return post(c,'/api/vault/unlock',{'passphrase':PASS})
def image():
    b=io.BytesIO();Image.new('RGB',(30,30),'blue').save(b,format='PNG');return base64.b64encode(b.getvalue()).decode()

def test_encryption_persistence_and_scope(tmp_path):
    db=tmp_path/'test.db'
    with TestClient(create_app(db,TOKEN),base_url=BASE,headers=HEAD) as c:
        w,a,_=scope(c);p=f'/api/workspaces/{w}/accounts/{a}/council';assert c.get(p).status_code==423;unlock(c);p,i=make_case(c)
        post(c,p+'/'+i+'/note',{'text':'FAKE_SECRET_NOTE'});post(c,p+'/'+i+'/evidence',{'label':'FAKE_SCREENSHOT','image_base64':image()})
        data=c.get(p+'/'+i).json();assert data['case']['question']==QUESTION;assert len(data['items'])==2;assert 'image_base64' not in data['items'][1]
        w2,a2,_=scope(c);p2=f'/api/workspaces/{w2}/accounts/{a2}/council';assert c.get(p2+'/'+i).status_code==404;assert c.get(p2).json()==[]
        post(c,'/api/vault/lock',{});assert c.get(p+'/'+i).status_code==423
    with sqlite3.connect(db) as s:
        assert QUESTION.encode() not in s.execute('SELECT payload FROM council_cases').fetchone()[0];assert all(b'FAKE_' not in r[0] for r in s.execute('SELECT payload FROM council_items'))
    with TestClient(create_app(db,TOKEN),base_url=BASE,headers=HEAD) as c:
        assert c.get(p+'/'+i).status_code==423;assert c.post('/api/vault/unlock',json={'passphrase':'different-passphrase-123'}).status_code==403;unlock(c);assert c.get(p+'/'+i).json()['case']['question']==QUESTION

def test_approval_and_dynamic_message_routing(tmp_path,monkeypatch):
    monkeypatch.delenv('SENTINEL_ENABLE_AI',raising=False);monkeypatch.delenv('SENTINEL_OPENAI_API_KEY',raising=False)
    calls=[]
    def fake(messages,model):
        calls.append(messages);return 'Synthetic provider test response', ['nexus','done','done'][len(calls)-1],{'total_tokens':20}
    monkeypatch.setattr(council,'provider',fake)
    with TestClient(create_app(tmp_path/'db',TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);p,i=make_case(c);p+='/'+i;post(c,p+'/evidence',{'label':'test','image_base64':image()})
        assert c.post(p+'/step',json={'approve_external':True}).status_code==409;assert not calls
        monkeypatch.setenv('SENTINEL_ENABLE_AI','1');monkeypatch.setenv('SENTINEL_OPENAI_API_KEY','fake-no-network');assert c.post(p+'/step',json={'approve_external':False}).status_code==422;assert not calls
        r=post(c,p+'/step',{'approve_external':True});assert r['sender']=='atlas' and r['receiver']=='nexus';assert 'image_url' not in str(calls[0]);r=post(c,p+'/step',{'approve_external':True,'include_image':True});assert r['sender']=='nexus' and r['receiver']=='guardian';assert 'image_url' in str(calls[1]);assert 'Synthetic provider test response' in str(calls[1]);r=post(c,p+'/step',{'approve_external':True});assert r['sender']=='guardian' and r['status']=='completed';assert c.post(p+'/step',json={'approve_external':True}).status_code==409;assert len(calls)==3

def test_image_and_limits(tmp_path,monkeypatch):
    monkeypatch.setenv('SENTINEL_ENABLE_AI','1');monkeypatch.setenv('SENTINEL_OPENAI_API_KEY','fake');
    def fail(*args):raise council.HTTPException(502,'mock failure')
    monkeypatch.setattr(council,'provider',fail)
    with TestClient(create_app(tmp_path/'db',TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);p,i=make_case(c);p+='/'+i;assert c.post(p+'/evidence',json={'label':'x','image_base64':'bad'}).status_code==422
        post(c,p+'/evidence',{'label':'test','image_base64':image()});assert c.post(p+'/evidence',json={'label':'x','image_base64':image()}).status_code==409
        for _ in range(4): assert c.post(p+'/step',json={'approve_external':True}).status_code==502
        assert c.get(p).json()['case']['attempts']==4;assert c.post(p+'/step',json={'approve_external':True}).status_code==409

def test_migrates_old_database(tmp_path):
    from sentinel.db import DB
    db=tmp_path/'old.db';DB(db).init()
    with sqlite3.connect(db) as s:s.execute("INSERT INTO workspaces VALUES('old','Old alias',0,'now')")
    with TestClient(create_app(db,TOKEN),base_url=BASE,headers=HEAD) as c:
        assert c.get('/api/workspaces').json()[0]['id']=='old';unlock(c);assert c.get('/api/vault').json()['unlocked']
