"""RC1 regression coverage. No paid AI, cloud, or live microphone calls."""
import base64, io, sqlite3, uuid
from pathlib import Path
import pytest
from PIL import Image
from fastapi.testclient import TestClient
from sentinel import council,secure_backup
from sentinel.app import create_app
from sentinel.instance_lock import exclusive_data_dir
from test_studio import TOKEN,HEAD,BASE,scope,post
from test_council import unlock,make_case

def pic(color):
    b=io.BytesIO(); Image.new('RGB',(32,32),color).save(b,'PNG'); return base64.b64encode(b.getvalue()).decode()

def client(tmp):return TestClient(create_app(tmp/'db',TOKEN),base_url=BASE,headers=HEAD)

def test_four_distinct_screenshots_and_scope(tmp_path):
    with client(tmp_path) as c:
        unlock(c);p,i=make_case(c);d=p+'/'+i
        ids=[]
        for color in ('blue','green','red','yellow'):
            r=post(c,d+'/evidence',{'label':'Synthetic image','image_base64':pic(color)});ids.append(r['id'])
        assert len(set(ids))==4
        assert c.post(d+'/evidence',json={'label':'extra','image_base64':pic('black')}).status_code==409
        assert all('image_base64' not in x for x in c.get(d).json()['items'])
        assert all(c.get(d+'/evidence-preview/'+j).status_code==200 for j in ids)
        w,a,_=scope(c);d2=f'/api/workspaces/{w}/accounts/{a}/council/{i}';assert c.get(d2+'/evidence-preview/'+ids[0]).status_code==404
        post(c,'/api/vault/lock',{});assert c.get(d+'/evidence-preview/'+ids[0]).status_code==423

def test_model_handoffs_vision_and_round_cap(tmp_path,monkeypatch):
    calls=[]
    def fake(messages,model):
        calls.append(messages);return f'Synthetic finding {len(calls)}', ['nexus','guardian','done'][(len(calls)-1)%3],{'prompt_tokens':100,'completion_tokens':30,'total_tokens':130}
    monkeypatch.setattr(council,'provider',fake);monkeypatch.setenv('SENTINEL_ENABLE_AI','1');monkeypatch.setenv('SENTINEL_OPENAI_API_KEY','not-real')
    with client(tmp_path) as c:
        unlock(c);p,i=make_case(c);d=p+'/'+i
        for color in ('blue','red'):post(c,d+'/evidence',{'label':'Synthetic','image_base64':pic(color)})
        for round_number in range(3):
            start=len(calls);preview=c.get(d+'/cost-preview?include_image=true').json();assert preview['next_reservation_inr']>0
            a=post(c,d+'/step',{'approve_external':True,'include_image':True});assert a['sender']=='atlas' and a['receiver']=='nexus'
            assert sum(x['type']=='image_url' for x in calls[start][1]['content'])==2
            b=post(c,d+'/step',{'approve_external':True});assert b['sender']=='nexus' and b['receiver']=='guardian';assert f'Synthetic finding {start+1}' in str(calls[start+1]);assert 'image_url' not in str(calls[start+1])
            g=post(c,d+'/step',{'approve_external':True});assert g['sender']=='guardian' and g['status']=='completed'
            if round_number<2:
                r=post(c,d+'/reopen',{'observation':'Additional dummy target-health observation'});assert r['provider_calls']==0 and r['attempts']==0
        assert len(calls)==9
        assert c.post(d+'/reopen',json={'observation':'another synthetic observation'}).status_code==409
        assert len([x for x in c.get(d).json()['items'] if x['kind']=='ai'])==9
        assert c.get('/api/budget').json()['reserved_or_spent_inr']>0

def test_memory_requires_explicit_opt_in(tmp_path,monkeypatch):
    calls=[]
    monkeypatch.setattr(council,'provider',lambda m,model:(calls.append(m) or ('Synthetic analysis','nexus',{'total_tokens':20})))
    monkeypatch.setenv('SENTINEL_ENABLE_AI','1');monkeypatch.setenv('SENTINEL_OPENAI_API_KEY','not-real')
    with client(tmp_path) as c:
        unlock(c);p,i=make_case(c);d=p+'/'+i
        e=post(c,d+'/note',{'text':'Synthetic evidence from previous ALB issue'})['id']
        post(c,d+'/resolution',{'cause':'ALB path mismatch DUMMY_MEMORY','action':'Tested synthetic configuration','outcome':'Dummy health restored','evidence_ids':[e],'attested':True})
        j=post(c,p,{'question':'EC2 ALB health check fails'})['id'];d2=p+'/'+j
        post(c,d2+'/step',{'approve_external':True});assert 'DUMMY_MEMORY' not in str(calls[-1])
        post(c,d2+'/step',{'approve_external':True,'include_memory':True});assert 'DUMMY_MEMORY' in str(calls[-1]);assert 'operator_attested_not_independently_verified' in str(calls[-1])
        w,a,_=scope(c);p2=f'/api/workspaces/{w}/accounts/{a}/council';k=post(c,p2,{'question':'EC2 ALB health check fails'})['id'];post(c,p2+'/'+k+'/step',{'approve_external':True,'include_memory':True});assert 'DUMMY_MEMORY' not in str(calls[-1])

def test_obvious_key_blocks_before_spend(tmp_path,monkeypatch):
    monkeypatch.setenv('SENTINEL_ENABLE_AI','1');monkeypatch.setenv('SENTINEL_OPENAI_API_KEY','not-real');monkeypatch.setattr(council,'provider',lambda *args:pytest.fail('must not call'))
    with client(tmp_path) as c:
        unlock(c);p,i=make_case(c);d=p+'/'+i
        post(c,d+'/note',{'text':'Synthetic format sample AKIA'+'X'*16})
        r=c.post(d+'/step',json={'approve_external':True});assert r.status_code==422;assert 'AKIA' not in r.text
        assert c.get(d).json()['case']['attempts']==0;assert c.get('/api/budget').json()['reserved_or_spent_inr']==0

def test_idle_lock(tmp_path,monkeypatch):
    t=[100.0];monkeypatch.setattr(council.time,'monotonic',lambda:t[0])
    with client(tmp_path) as c:
        unlock(c);p,i=make_case(c);t[0]+=1801
        assert not c.get('/api/vault').json()['unlocked'];assert c.get(p+'/'+i).status_code==423

def test_single_instance_lock(tmp_path):
    with exclusive_data_dir(tmp_path):
        with pytest.raises(RuntimeError):
            with exclusive_data_dir(tmp_path):pass
    with exclusive_data_dir(tmp_path):pass

def test_encrypted_backup_tamper_and_recovery(tmp_path):
    source=tmp_path/'source';source.mkdir();db=source/'studio.sqlite3'
    with TestClient(create_app(db,TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);p,i=make_case(c);post(c,p+'/'+i+'/note',{'text':'Synthetic backup proof'})
    pw='backup-password-for-test';out=secure_backup.backup(source,tmp_path/'vault.sbackup',pw)
    assert b'SQLite format' not in out.read_bytes()
    with pytest.raises(ValueError):secure_backup.restore_test(out,tmp_path/'wrong','incorrect-password')
    assert not (tmp_path/'wrong').exists()
    damaged=tmp_path/'damaged.sbackup';damaged.write_bytes(out.read_bytes()[:-1])
    with pytest.raises(ValueError):secure_backup.restore_test(damaged,tmp_path/'damaged','backup-password-for-test')
    restored=secure_backup.restore_test(out,tmp_path/'restore',pw)
    with TestClient(create_app(restored,TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);assert c.get(p+'/'+i).json()['items'][0]['text']=='Synthetic backup proof'
