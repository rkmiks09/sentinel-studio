import sqlite3
from fastapi.testclient import TestClient
from sentinel.app import create_app
from test_studio import TOKEN,HEAD,BASE,scope,post
from test_council import unlock

def make(c,w,a,question):
    p=f'/api/workspaces/{w}/accounts/{a}/council'
    return p+'/'+post(c,p,{'question':question})['id']

def test_resolution_memory_report_and_restart(tmp_path):
    db=tmp_path/'db';
    with TestClient(create_app(db,TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);w,a,_=scope(c);p=make(c,w,a,'Synthetic ALB target health failure');e=post(c,p+'/note',{'text':'FAKE target returned 404 on the health path'})['id'];body={'cause':'FAKE health path returned 404','action':'FAKE approved health path correction','outcome':'FAKE target became healthy','evidence_ids':[e],'attested':True};
        assert c.post(p+'/resolution',json={**body,'attested':False}).status_code==422
        assert c.post(p+'/resolution',json={**body,'evidence_ids':['unrelated']}).status_code==422
        assert 'root cause not established' in c.get(p+'/report').json()['status']; post(c,p+'/resolution',body)
        r=c.get(p+'/report').json(); assert r['operator_resolutions'][0]['cause']==body['cause'];assert 'independent review pending' in r['status'];assert not r['ai_findings_unverified'];assert r['evidence'][0]['id']==e
        p2=make(c,w,a,'ALB target health failure again'); assert c.get(p2+'/memory').json()['results'][0]['cause']==body['cause']
        other=post(c,f'/api/workspaces/{w}/accounts',{'alias':'Other'})['id'];p3=make(c,w,other,'ALB target health failure');assert c.get(p3+'/memory').json()['results']==[];assert c.post(p3+'/resolution',json=body).status_code==422
        w2,a2,_=scope(c,'Separate');p4=make(c,w2,a2,'ALB target health failure');assert c.get(p4+'/memory').json()['results']==[]
        assert c.get(p+'/report',headers={'Authorization':'Bearer wrong'}).status_code==401
        post(c,'/api/vault/lock',{});assert c.get(p+'/report').status_code==423;assert c.get(p2+'/memory').status_code==423
    with sqlite3.connect(db) as con:assert b'FAKE' not in con.execute('SELECT payload FROM resolutions').fetchone()[0]
    with TestClient(create_app(db,TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);assert c.get(p2+'/memory').json()['results'][0]['cause']==body['cause']

def test_report_excludes_raw_images_and_inventory(tmp_path):
    from test_council import image
    with TestClient(create_app(tmp_path/'db',TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);w,a,_=scope(c);p=make(c,w,a,'Synthetic backup check');post(c,p+'/evidence',{'label':'Fake screenshot','image_base64':image()});r=c.get(p+'/report').json();assert 'image_base64' not in str(r);assert r['evidence'][0]['sha256']

def test_dependency_map_scope_and_unknown_reference(tmp_path):
    from sentinel.inventory import dependencies
    package={'format':'sentinel-inventory-1','audit':[],'inventory':{'describe_instances':[{'id':'ref-ec2','subnet':'ref-missing','security_groups':['ref-sg']}],'describe_security_groups':[{'id':'ref-sg'}]}}
    with TestClient(create_app(tmp_path/'db',TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);w,a,_=scope(c);p=make(c,w,a,'Fake EC2 networking');post(c,p+'/inventory',{'package':package});g=c.get(p+'/dependencies').json();assert len(g['edges'])==2;assert next(x for x in g['nodes'] if x['id']=='ref-missing')['observed'] is False
        w2,a2,_=scope(c,'Other');q=make(c,w2,a2,'Fake EC2 networking');assert c.get(q+'/dependencies').json()['nodes']==[]
        assert c.get(q.rsplit('/',1)[0]+'/'+p.rsplit('/',1)[1]+'/dependencies').status_code==404
