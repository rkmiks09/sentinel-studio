import json,sqlite3
from datetime import date
import pytest,httpx
from fastapi.testclient import TestClient
from sentinel.app import create_app
from sentinel import budget,collector,knowledge,knowledge_sync,council
from test_studio import TOKEN,HEAD,BASE,scope,post
from test_council import unlock,make_case

def test_offline_knowledge_and_case(tmp_path):
    with TestClient(create_app(tmp_path/'db',TOKEN),base_url=BASE,headers=HEAD) as c:
        assert c.get('/api/knowledge?q=ALB+unhealthy+targets').json()['results'][0]['id']=='alb'
        assert c.get('/api/knowledge?q=zxqvw').json()['results']==[]
        unlock(c);p,i=make_case(c);assert c.get(p+'/'+i+'/local-plan').json()['results']
        w,a,_=scope(c);assert c.get(f'/api/workspaces/{w}/accounts/{a}/council/{i}/local-plan').status_code==404

def test_budget_blocks_before_provider(tmp_path,monkeypatch):
    monkeypatch.setenv('SENTINEL_ENABLE_AI','1');monkeypatch.setenv('SENTINEL_OPENAI_API_KEY','fake');monkeypatch.setattr(budget,'MONTHLY_PAISE',0)
    def never(*a):pytest.fail('Provider should not run')
    monkeypatch.setattr(council,'provider',never)
    with TestClient(create_app(tmp_path/'db',TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);p,i=make_case(c);assert c.post(p+'/'+i+'/step',json={'approve_external':True}).status_code==409
        assert c.get(p+'/'+i).json()['case']['attempts']==0

def test_budget_usage_and_model_routing(tmp_path,monkeypatch):
    monkeypatch.setenv('SENTINEL_ENABLE_AI','1');monkeypatch.setenv('SENTINEL_OPENAI_API_KEY','fake');models=[]
    def fake(messages,model):
        models.append(model);assert 'local_references' in str(messages);return 'Test finding','nexus',{'prompt_tokens':1000,'completion_tokens':500}
    monkeypatch.setattr(council,'provider',fake)
    db=tmp_path/'db'
    with TestClient(create_app(db,TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);p,i=make_case(c);post(c,p+'/'+i+'/step',{'approve_external':True});post(c,p+'/'+i+'/step',{'approve_external':True});assert models==['gpt-6.2-sol','gpt-6.1-terra'];assert c.get('/api/budget').json()['reserved_or_spent_inr']>0
    with sqlite3.connect(db) as c:assert c.execute("SELECT COUNT(*) FROM api_spend WHERE state='estimated_usage'").fetchone()[0]==2

def test_collector_fail_closed_and_pagination():
    assert collector.plan('ap-south-1')['aws_calls']==0
    with pytest.raises(ValueError):collector.reviewed({},'ap-south-1')
    with pytest.raises(ValueError):collector.reviewed({'region':'ap-south-1','authorized':True,'execution_environment_reviewed':True,'review_date':date.today().isoformat(),'operations':{'get_secret_value':{'no_additional_charge_confirmed':True,'pricing_evidence':'pretend evidence for test only'}}},'ap-south-1')
    class Client:
        def describe_instances(self,**args):
            assert args['MaxResults']==100
            if 'NextToken' in args:return {'Reservations':[]}
            return {'Reservations':[{'Instances':[{'InstanceId':'i-sensitive','InstanceType':'t3.micro','Tags':[{'Value':'private name'}],'PublicIpAddress':'1.2.3.4'}]}],'NextToken':'page2'}
    r=collector.collect(Client(),['describe_instances'],'ap-south-1');text=json.dumps(r);assert 'i-sensitive' not in text and 'private name' not in text and '1.2.3.4' not in text
    assert r['audit'][0]['attempted_calls']==2 and r['audit'][0]['status']=='complete'

def test_inventory_encrypted_and_scoped(tmp_path):
    db=tmp_path/'db';package={'format':'sentinel-inventory-1','audit':[],'inventory':{'describe_instances':[{'id':'private-test-inventory'}]}}
    with TestClient(create_app(db,TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);p,i=make_case(c);r=post(c,p+'/'+i+'/inventory',{'package':package});assert r['summary']['describe_instances']==1
        d=c.get(p+'/'+i).json();assert 'private-test-inventory' not in str(d);assert d['items'][0]['kind']=='inventory'
        assert c.post(p+'/'+i+'/inventory',json={'package':package}).status_code==409
        w,a,_=scope(c);assert c.get(f'/api/workspaces/{w}/accounts/{a}/council/{i}').status_code==404
    with sqlite3.connect(db) as c:assert b'private-test-inventory' not in c.execute('SELECT payload FROM council_items').fetchone()[0]

def test_public_cache_mock(tmp_path):
    text='<html><body><script>SECRET SCRIPT</script><main>'+('ALB unhealthy target health networking application. '*30)+'</main></body></html>'
    def response(req):assert req.url.host=='docs.aws.amazon.com';return httpx.Response(200,headers={'content-type':'text/html'},text=text)
    with httpx.Client(transport=httpx.MockTransport(response)) as c:
        p=tmp_path/'public.db';assert knowledge_sync.cache(c,p,['alb'])==(['alb'],[])
        res=knowledge.search('ALB unhealthy target networking',10,p);assert any(x['id']=='alb-cached' for x in res);assert 'SECRET SCRIPT' not in str(res)

def test_local_inventory_checks():
    from sentinel.inventory import assess
    from pathlib import Path
    sample=json.loads((Path(__file__).parents[1]/'samples/synthetic-inventory.json').read_text())
    findings=assess(sample);assert {f['rule'] for f in findings}=={'EBS_ENCRYPTION','EBS_UNATTACHED','EC2_PUBLIC_IP','SG_WORLD_ADMIN'}
