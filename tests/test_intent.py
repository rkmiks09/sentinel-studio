import pytest
from fastapi.testclient import TestClient
from sentinel.app import create_app
from sentinel.intent import route
from sentinel.playbooks import investigation_plan
from test_studio import TOKEN,HEAD,BASE,scope,post
from test_council import unlock

@pytest.mark.parametrize('question,topic',[
 ('AWS EC2 instance is not running.','ec2_state'),
 ('EC2 instance is running but ALB targets are unhealthy','alb'),
 ('EC2 disk full','ebs'),
 ('EFS cost is increasing','cost'),
 ('EC2 instance cannot start','ec2_launch'),
 ('InsufficientInstanceCapacity when starting EC2','ec2_launch'),
 ('EC2 instance stuck in stopping','ec2_stopping'),
 ('EC2 system status check failed','ec2_status'),
 ('Session Manager TargetNotConnected on EC2','ssm'),
 ('AWS Backup job failed KMS access denied','backup'),
 ('EC2 server band hai','ec2_state'),
 ('TGW attachment propagation issue','tgw'),
 ('unrelated obscure problem',''),
])
def test_explicit_routes(question,topic):
    plan,refs=investigation_plan(question)
    assert (plan['intent']['primary'] or '')==topic
    assert plan['diagnosis'].endswith('not established.')
    if topic:assert refs[0]['id']==topic
    else:assert not plan['steps'] and plan['next_evidence']['agent']=='Atlas'

def test_state_followup_no_storage_noise():
    p,_=investigation_plan('AWS EC2 instance is not running.',['It is stopped'])
    assert p['intent']['reported_state']=='stopped'
    assert p['steps'][0]['action']=='Identify exact EC2 lifecycle state'
    assert 'Volumes' not in p['steps'][0]['navigation']
    assert 'StopInstances' in p['next_evidence']['request']
    p,_=investigation_plan('EC2 instance not running',['It is running'])
    assert p['intent']['primary']=='ec2'

def test_same_case_plan_report_and_no_paid_calls(tmp_path,monkeypatch):
    from sentinel import council
    def forbidden(*a,**k):pytest.fail('Unexpected provider call')
    monkeypatch.setattr(council,'provider',forbidden)
    with TestClient(create_app(tmp_path/'db',TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);w,a,_=scope(c);p=f'/api/workspaces/{w}/accounts/{a}/council';i=post(c,p,{'question':'AWS EC2 instance is not running.'})['id'];d=p+'/'+i
        post(c,d+'/note',{'text':'It is stopped'})
        plan=c.get(d+'/local-plan').json()['plan']
        assert plan['intent']['reported_state']=='stopped'
        assert c.get(d+'/report').json()['local_plan']==plan
        assert c.get(d).json()['case']['attempts']==0
        assert c.get('/api/budget').json()['reserved_or_spent_inr']==0
        w2,a2,_=scope(c);assert c.get(f'/api/workspaces/{w2}/accounts/{a2}/council/{i}/local-plan').status_code==404
