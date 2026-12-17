import json
import pytest
from datetime import date
from fastapi.testclient import TestClient
from sentinel import collector,council,agent_tools,budget,knowledge
from sentinel.app import create_app
from sentinel.inventory import assess
from test_studio import TOKEN,HEAD,BASE,scope,post
from test_council import unlock,make_case

def test_auto_structured_tool_and_provenance():
    rows=agent_tools.evaluate_evidence('Check routing',[{'kind':'note','id':'n1','text':'/tool cidr\n10.0.0.0/16\n10.0.1.0/24'}])
    assert rows[0]['agent']=='nexus' and rows[0]['evidence_id']=='n1'
    assert rows[0]['status']=='computed' and len(rows[0]['result']['notes'])==1
    assert rows[0]['result']['aws_calls']==0 and rows[0]['result']['ai_calls']==0

def test_no_tool_invented_from_prose():
    assert agent_tools.evaluate_evidence('Inspect CIDR and role',[])==[]
    assert agent_tools.evaluate_evidence('/tool iam\n{}',[])[0]['status']=='invalid_input'

def test_tool_deduplication_and_bound():
    h=[{'kind':'note','id':str(i),'text':'/tool cidr\n10.0.0.0/24'} for i in range(8)]
    assert len(agent_tools.evaluate_evidence('Check',h))==1

def test_local_result_persisted_and_isolated(tmp_path):
    with TestClient(create_app(tmp_path/'db',TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);p,i=make_case(c);post(c,p+'/'+i+'/note',{'text':'/tool cidr\n10.1.0.0/24'})
        r=c.get(p+'/'+i+'/local-plan').json();assert r['engineering_results'][0]['status']=='computed'
        assert r['engineering_results'][0]['result']['rows'][0][-1]=='251'
        w,a,_=scope(c);assert c.get(f'/api/workspaces/{w}/accounts/{a}/council/{i}/local-plan').status_code==404

def test_cost_preview_no_spend(tmp_path,monkeypatch):
    def never(*a):pytest.fail('No provider call allowed')
    monkeypatch.setattr(council,'provider',never)
    with TestClient(create_app(tmp_path/'db',TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);p,i=make_case(c);url=p+'/'+i+'/cost-preview'
        r=c.get(url).json();assert r['model']=='gpt-6.2-sol' and r['next_reservation_inr']>0 and r['provider_calls']==0
        assert c.get('/api/budget').json()['reserved_or_spent_inr']==0
        w,a,_=scope(c);assert c.get(f'/api/workspaces/{w}/accounts/{a}/council/{i}/cost-preview').status_code==404

def test_new_operations_blocked_in_strict_plan():
    p=collector.plan('ap-south-1');assert len(p['operations'])==11 and p['aws_calls']==0
    assert all('blocked' in x['pricing_status'] for x in p['operations'])
    assert any(x['iam_action']=='elasticloadbalancing:DescribeTargetGroups' for x in p['operations'])

def test_elb_pagination_and_redaction():
    class E:
        def describe_load_balancers(self,**kw):
            assert kw['PageSize']==100
            if 'Marker' in kw: return {'LoadBalancers':[]}
            return {'LoadBalancers':[{'LoadBalancerArn':'secret-arn','DNSName':'internal.example','VpcId':'vpc-secret','Scheme':'internal','Type':'application','State':{'Code':'active'}}],'NextMarker':'p2'}
    r=collector.collect({'elbv2':E()},['describe_load_balancers'],'ap-south-1',b'x'*32)
    assert r['audit'][0]['status']=='complete' and r['audit'][0]['attempted_calls']==2
    assert 'secret-arn' not in json.dumps(r) and 'internal.example' not in json.dumps(r)

def test_rds_and_backup_response_fields():
    class R:
        def describe_db_instances(self,**kw):
            assert kw=={'MaxRecords':100};return {'DBInstances':[{'DBInstanceArn':'private-arn','Endpoint':{'Address':'secret-db'},'StorageEncrypted':False,'PubliclyAccessible':True,'BackupRetentionPeriod':0}]}
    class B:
        def list_backup_plans(self,**kw):return {'BackupPlansList':[{'BackupPlanId':'secret-plan','BackupPlanName':'secret-name'}]}
        def list_backup_vaults(self,**kw):return {'BackupVaultList':[{'BackupVaultArn':'secret-vault','NumberOfRecoveryPoints':3,'Locked':True}]}
    r=collector.collect({'rds':R(),'backup':B()},['describe_db_instances','list_backup_plans','list_backup_vaults'],'ap-south-1')
    assert all(x['status']=='complete' for x in r['audit']) and 'secret-' not in json.dumps(r)
    assert {x['rule'] for x in assess(r)}=={'RDS_ENCRYPTION','RDS_PUBLIC_SETTING','RDS_RETENTION_ZERO'}

def test_repeat_token_not_complete():
    class E:
        def describe_target_groups(self,**kw):return {'TargetGroups':[],'NextMarker':'same'}
    r=collector.collect({'elbv2':E()},['describe_target_groups'],'ap-south-1');assert r['audit'][0]['attempted_calls']==2 and r['audit'][0]['status'].startswith('error:')

def test_knowledge_expansion_unique():
    assert len(knowledge.SEEDS)==52 and len({x[0] for x in knowledge.SEEDS})==52
    assert any(x['id']=='direct_connect' for x in knowledge.search('Direct Connect BGP virtual interface',10))
