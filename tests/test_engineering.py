import json
import pytest
from fastapi.testclient import TestClient
from sentinel.app import create_app
from sentinel.engineering import cidr,route,iam,cost,backup

def test_cidr_counts_and_overlap():
    r=cidr('10.0.0.0/16\n10.0.1.0/24\n2001:db8::/64');assert r['rows'][1][-1]=='251';assert r['rows'][2][3]==str(2**64);assert len(r['notes'])==1

def test_cidr_rejects_noncanonical():
    with pytest.raises(ValueError):cidr('10.0.0.1/24')

def routes():return {'destination':'10.20.1.8','routes':[{'cidr':'0.0.0.0/0','target':'nat','state':'active'},{'cidr':'10.20.0.0/16','target':'tgw','state':'active'},{'cidr':'10.20.1.0/24','target':'none','state':'blackhole'}]}

def test_route_most_specific_blackhole():
    r=route(json.dumps(routes()));assert r['rows'][0]==['10.20.1.0/24','none','blackhole',24];assert 'blackhole' in r['summary']

def test_route_tie_no_false_winner():
    x=routes();x['routes'].append({'cidr':'10.20.1.0/24','target':'other','state':'active'});assert 'ambiguity' in route(json.dumps(x))['summary']

def test_iam_scope_review_not_evaluation():
    r=iam(json.dumps({'Statement':[{'Effect':'Allow','Action':'s3:*','Resource':'*','Condition':{}},{'Effect':'Deny','Action':'s3:DeleteBucket','Resource':'*'}]}));assert 'Action wildcard' in r['rows'][0][-1];assert 'Conditions present' in r['rows'][0][-1];assert 'Deny statement' in r['rows'][1][-1];assert 'No access decision' in r['summary']

def test_cost_decimal_aggregate_and_credits():
    r=cost('service,baseline,current,currency,metric\nEC2,10.1,20.3,USD,UnblendedCost\nEC2,1.1,2.2,USD,UnblendedCost\nCredit,-1,-2,USD,UnblendedCost');assert r['rows'][0]==['EC2','11.2','22.5','11.3','100.89%'];assert r['rows'][1][-1]=='N/A';assert '10.3' in r['summary']

@pytest.mark.parametrize('bad',['S3,1,2,INR,UnblendedCost','S3,1,2,USD,AmortizedCost','S3,NaN,2,USD,UnblendedCost','Total,1,2,USD,UnblendedCost','S3,0e999999,2,USD,UnblendedCost'])
def test_cost_rejects_incompatible(bad):
    with pytest.raises(ValueError):cost('service,baseline,current,currency,metric\nEC2,1,2,USD,UnblendedCost\n'+bad)

def test_backup_unknown_and_overdue():
    r=backup(json.dumps({'as_of':'2026-12-17T12:00:00Z','resources':[{'resource':'a','rpo_hours':24,'latest_completed_point':'2026-12-16T06:00:00Z'},{'resource':'b','rpo_hours':24,'latest_completed_point':None}]}));assert r['rows'][0][2]==30;assert 'Outside' in r['rows'][0][3];assert 'Unknown' in r['rows'][1];assert 'Does not prove' in r['limitation']

def test_backup_rejects_future_or_naive():
    for point in ('2026-12-18T06:00:00Z','2026-12-16T06:00:00'):
        with pytest.raises(ValueError):backup(json.dumps({'as_of':'2026-12-17T12:00:00Z','resources':[{'resource':'a','rpo_hours':24,'latest_completed_point':point}]}))

def test_api_auth_and_no_state_or_spend(tmp_path):
    with TestClient(create_app(tmp_path/'test.db','token'),base_url='http://127.0.0.1:8765',headers={'Authorization':'Bearer token'}) as c:
        body={'tool':'cidr','data':'10.0.0.0/24'};assert c.post('/api/engineering',json=body,headers={'Authorization':'Bearer wrong'}).status_code==401
        assert c.post('/api/engineering',json={'tool':'route','data':'{}'}).status_code==422
        r=c.post('/api/engineering',json=body);assert r.status_code==200;assert r.json()['aws_calls']==r.json()['ai_calls']==0
        assert c.get('/api/workspaces').json()==[];assert c.get('/api/budget').json()['reserved_or_spent_inr']==0
        assert c.get('/api/knowledge',params={'q':'subnet CIDR reserved'}).json()['total_topics']==52
