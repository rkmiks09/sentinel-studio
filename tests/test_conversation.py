import sqlite3
from uuid import uuid4
from fastapi.testclient import TestClient
from sentinel.app import create_app
from test_studio import TOKEN,HEAD,BASE,scope,post
from test_council import unlock

def test_saved_turn_idempotency_restart_and_scope(tmp_path,monkeypatch):
    from sentinel import council
    def never(*a,**k):raise AssertionError('No paid request permitted')
    monkeypatch.setattr(council,'provider',never)
    db=tmp_path/'db'
    with TestClient(create_app(db,TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);w,a,_=scope(c);p=f'/api/workspaces/{w}/accounts/{a}/council';i=post(c,p,{'question':'EC2 instance not running'})['id'];d=p+'/'+i
        first=post(c,d+'/local-turn',{'request_id':str(uuid4())});assert not first['reused'];assert first['answer']['plan']['intent']['primary']=='ec2_state'
        body={'request_id':str(uuid4()),'observation':'It is stopped'};second=post(c,d+'/local-turn',body);assert 'StopInstances' in second['answer']['plan']['next_evidence']['request']
        repeat=post(c,d+'/local-turn',body);assert repeat['id']==second['id'] and repeat['reused']
        assert c.post(d+'/local-turn',json={**body,'observation':'changed'}).status_code==409
        assert [x['kind'] for x in c.get(d).json()['items']]==['local_turn','note','local_turn']
        assert c.get(d).json()['case']['attempts']==0 and c.get('/api/budget').json()['reserved_or_spent_inr']==0
        w2,a2,_=scope(c);d2=f'/api/workspaces/{w2}/accounts/{a2}/council/{i}';assert c.post(d2+'/local-turn',json=body).status_code==404;assert c.get(d2+'/report-printable').status_code==404
    with sqlite3.connect(db) as s:assert all(b'StopInstances' not in r[0] for r in s.execute('SELECT payload FROM council_items'))
    with TestClient(create_app(db,TOKEN),base_url=BASE,headers=HEAD) as c:
        assert c.get(d).status_code==423;unlock(c);assert c.get(d).json()['items'][-1]['answer']==second['answer'];assert len(c.get(d+'/report').json()['local_conversation'])==2

def test_report_escaping_and_alb_followup(tmp_path):
    with TestClient(create_app(tmp_path/'db',TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);w,a,_=scope(c);p=f'/api/workspaces/{w}/accounts/{a}/council';i=post(c,p,{'question':'ALB targets unhealthy <script>alert(1)</script>'})['id'];d=p+'/'+i
        r=post(c,d+'/local-turn',{'request_id':str(uuid4()),'observation':'Target.Timeout'});assert 'timeout' in r['answer']['plan']['next_evidence']['request'].lower();assert 'listening' in r['answer']['plan']['next_evidence']['request']
        html=c.get(d+'/report-printable').json()['html'];assert '<script>' not in html and '&lt;script&gt;' in html;assert 'DRAFT' in html and 'No attested resolution' in html and '@media print' in html
        assert c.get(d+'/report-printable',headers={'Authorization':'Bearer invalid'}).status_code==401

def test_screenshot_preview_scope_and_lock(tmp_path):
    from test_council import image
    with TestClient(create_app(tmp_path/'db',TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);w,a,_=scope(c);p=f'/api/workspaces/{w}/accounts/{a}/council';i=post(c,p,{'question':'ALB unhealthy targets'})['id'];d=p+'/'+i
        im=post(c,d+'/evidence',{'label':'Synthetic screenshot','image_base64':image()});url=d+'/evidence-preview/'+im['id']
        assert c.get(url).json()['sha256']==im['sha256'];assert 'image_base64' not in c.get(d).json()['items'][0]
        j=post(c,p,{'question':'Other synthetic case'})['id'];assert c.get(p+'/'+j+'/evidence-preview/'+im['id']).status_code==404
        post(c,'/api/vault/lock',{});assert c.get(url).status_code==423
