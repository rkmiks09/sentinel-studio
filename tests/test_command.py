from fastapi.testclient import TestClient
from sentinel.app import create_app
from sentinel.knowledge import paragraph_chunks,search
from sentinel.playbooks import structured
from test_studio import TOKEN,HEAD,BASE,scope,post
from test_council import unlock,make_case

def test_health_metrics_authenticated(tmp_path):
    with TestClient(create_app(tmp_path/'db',TOKEN),base_url=BASE,headers=HEAD) as c:
        assert c.get('/api/system-health',headers={'Authorization':'Bearer wrong'}).status_code==401
        d=c.get('/api/system-health').json()
        assert d['gpu_percent'] is None and d['uptime_seconds']>=0
        if d['available']:
            assert 0<=d['cpu_percent']<=100 and 0<=d['memory_percent']<=100 and d['process_rss_mib']>0
        assert c.get('/api/health').json()['version']=='1.0.0-rc.1'
        assert c.get('/static/command.js').status_code==200

def test_structured_offline_case(tmp_path,monkeypatch):
    from sentinel import council
    def never(*a): raise AssertionError('No paid call permitted')
    monkeypatch.setattr(council,'provider',never)
    with TestClient(create_app(tmp_path/'db',TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);w,a,_=scope(c);p=f'/api/workspaces/{w}/accounts/{a}/council';i=post(c,p,{'question':'ALB unhealthy targets EC2 website down'})['id']
        d=c.get(p+'/'+i+'/local-plan').json();assert 'not established' in d['plan']['diagnosis'];assert len(d['plan']['steps'])>=5
        assert all(x['reference'].startswith('https://docs.aws.amazon.com/') for x in d['plan']['steps'])
        assert c.get(p+'/'+i).json()['case']['attempts']==0
        w2,a2,_=scope(c);assert c.get(f'/api/workspaces/{w2}/accounts/{a2}/council/{i}/local-plan').status_code==404

def test_chunks_and_empty_plan():
    chunks=paragraph_chunks('First sentence. Second sentence.\n'+'word '*400)
    assert chunks[0]=='First sentence. Second sentence.'
    assert chunks[1].endswith('[excerpt]') and all(len(x)<=900 for x in chunks)
    assert not structured([])['steps']

def test_no_duplicate_cached_playbook():
    results=search('ALB unhealthy target')
    row=next(x for x in results if x['id']=='alb')
    p=structured([row,{**row,'id':'alb-cached'}]);assert len(p['steps'])==5
