import json
import pytest
from datetime import datetime,timezone
from fastapi.testclient import TestClient
from sentinel import collector, drift
from sentinel.app import create_app
from test_studio import BASE,HEAD,TOKEN,scope,post
from test_council import unlock

A='ref-'+'a'*16;B='ref-'+'b'*16;C='ref-'+'c'*16

def packet(time,rows,status='complete',namespace='1'*32,region='ap-south-1'):
    return {'format':'sentinel-inventory-1','region':region,'collected_at':time,'identity_namespace':namespace,'mode':'synthetic-test-no-aws-calls','audit':[{'operation':'describe_instances','attempted_calls':0,'status':status,'count':len(rows)}],'inventory':{'describe_instances':rows}}

def pair():
    return packet('2026-12-16T00:00:00Z',[{'id':A,'state':'running','security_groups':[B,C]},{'id':B,'state':'running'}]),packet('2026-12-17T00:00:00Z',[{'id':A,'state':'stopped','security_groups':[C,B]},{'id':C,'state':'running'}])

def test_compare_observations():
    a,b=pair();d=drift.compare(a,b);assert d['counts']=={'newly_observed':1,'not_observed':1,'changed':1};assert len(d['compared_operations'])==1;assert len(d['skipped_operations'])==10;assert next(x for x in d['changes'] if x['kind']=='changed')['fields']==['state'];assert 'does not prove deletion' in d['warning']

@pytest.mark.parametrize('problem',['namespace','region','time','legacy'])
def test_incompatible(problem):
    a,b=pair()
    if problem=='namespace':b['identity_namespace']='2'*32
    if problem=='region':b['region']='us-east-1'
    if problem=='time':b['collected_at']=a['collected_at']
    if problem=='legacy':b.pop('identity_namespace')
    with pytest.raises(ValueError):drift.compare(a,b)

@pytest.mark.parametrize('problem',['partial','count','duplicate'])
def test_no_false_missing_observation(problem):
    a,b=pair()
    if problem=='partial':b['audit'][0]['status']='partial'
    if problem=='count':b['audit'][0]['count']=999
    if problem=='duplicate':b['inventory']['describe_instances'].append(b['inventory']['describe_instances'][0]);b['audit'][0]['count']=3
    d=drift.compare(a,b);assert sum(d['counts'].values())==0;assert 'describe_instances' in d['skipped_operations']

def test_stable_key_is_local_and_non_overwriting(tmp_path):
    p=tmp_path/'key';collector.create_key(p);k=collector.load_key(p);assert len(k)==32
    with pytest.raises(FileExistsError):collector.create_key(p)
    class Client:
        def describe_instances(self,**kwargs):return {'Reservations':[{'Instances':[{'InstanceId':'i-fake-private','State':{'Name':'running'}}]}]}
    def run(key):return collector.collect(Client(),['describe_instances'],'ap-south-1',key)
    a,b=run(k),run(k);assert a['identity_namespace']==b['identity_namespace'];assert a['inventory']==b['inventory'];assert run(None)['identity_namespace'] is None
    assert run(b'9'*32)['identity_namespace']!=a['identity_namespace'];assert 'i-fake-private' not in json.dumps(a);assert k.hex() not in json.dumps(a)

def test_drift_account_scope(tmp_path):
    db=tmp_path/'db'
    with TestClient(create_app(db,TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);w,a,_=scope(c);p=f'/api/workspaces/{w}/accounts/{a}/council'
        old,new=pair();i=post(c,p,{'question':'Fake baseline'})['id'];j=post(c,p,{'question':'Fake current'})['id'];x=post(c,p+'/'+i+'/inventory',{'package':old})['id'];y=post(c,p+'/'+j+'/inventory',{'package':new})['id']
        r=c.get(p+'/'+j+'/snapshots').json();assert {v['id'] for v in r['snapshots']}=={x,y};assert 'inventory' not in r['snapshots'][0]
        assert c.get(p+'/'+j+'/drift',params={'baseline':x,'current':y}).json()['counts']['changed']==1
        other=post(c,f'/api/workspaces/{w}/accounts',{'alias':'Other'})['id'];q=f'/api/workspaces/{w}/accounts/{other}/council';z=post(c,q,{'question':'Other test case'})['id'];assert not c.get(q+'/'+z+'/snapshots').json()['snapshots'];assert c.get(q+'/'+z+'/drift',params={'baseline':x,'current':y}).status_code==404
        post(c,'/api/vault/lock',{});assert c.get(p+'/'+j+'/snapshots').status_code==423
