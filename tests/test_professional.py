import base64, json, struct, sqlite3
from types import SimpleNamespace
import pytest
from fastapi.testclient import TestClient
from sentinel.app import create_app
from sentinel import voice_whisper, backup, council
from test_studio import BASE,HEAD,TOKEN,scope,post
from test_council import unlock,PASS


def test_voice_signal_metrics():
    assert voice_whisper.signal_metrics(b'\0'*32000)['peak_dbfs']==-120
    raw=struct.pack('<hh',1000,-1000)*8000
    m=voice_whisper.signal_metrics(raw)
    assert m['seconds']==1 and m['active_seconds']==1 and -31<m['peak_dbfs']<-29

@pytest.mark.parametrize('error,fragment',[('silent','No microphone signal'),('quiet','too quiet'),('no_speech','no reliable speech')])
def test_voice_diagnostic_categories(monkeypatch,error,fragment):
    monkeypatch.setattr(voice_whisper,'local_ready',lambda:True)
    monkeypatch.setattr(voice_whisper.subprocess,'run',lambda *a,**k:SimpleNamespace(returncode=0,stdout=json.dumps({'error':error}).encode()))
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as e:voice_whisper.transcribe_local(b'\0'*32000,'en')
    assert e.value.status_code==422 and fragment in e.value.detail and 'dBFS' in e.value.detail


def test_backup_encrypted_recovery(tmp_path):
    source=tmp_path/'db';dest=tmp_path/'backup.db'; restored=tmp_path/'test'/'db'
    with TestClient(create_app(source,TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);w,a,_=scope(c);p=f'/api/workspaces/{w}/accounts/{a}/council';i=post(c,p,{'question':'FAKE backup recovery confidential content'})['id'];post(c,p+'/'+i+'/note',{'text':'FAKE encrypted evidence'})
        backup.snapshot(source,dest)
    backup.check_database(dest);backup.snapshot(dest,restored)
    with pytest.raises(ValueError):backup.snapshot(source,dest)
    with TestClient(create_app(restored,TOKEN),base_url=BASE,headers=HEAD) as c:
        assert c.get(p+'/'+i).status_code==423;unlock(c);assert c.get(p+'/'+i).json()['items'][0]['text']=='FAKE encrypted evidence'
    assert b'FAKE encrypted evidence' not in dest.read_bytes()


def test_local_followup_and_memory(tmp_path):
    with TestClient(create_app(tmp_path/'db',TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);w,a,_=scope(c);p=f'/api/workspaces/{w}/accounts/{a}/council';i=post(c,p,{'question':'FAKE ALB unhealthy targets'})['id'];e=post(c,p+'/'+i+'/note',{'text':'FAKE evidence path failed'})['id'];post(c,p+'/'+i+'/resolution',{'cause':'FAKE health path failure','action':'FAKE approved correction','outcome':'FAKE healthy targets','evidence_ids':[e],'attested':True})
        j=post(c,p,{'question':'ALB unhealthy targets'})['id'];post(c,p+'/'+j+'/note',{'text':'Additional fake observation: EFS mount timeout'});r=c.get(p+'/'+j+'/local-plan').json();assert r['related_resolutions'][0]['case_id']==i;assert r['related_resolutions'][0]['verification']=='operator_attested_not_independently_verified';assert any('EFS' in x['title'] for x in r['results'])
        assert c.get(p+'/'+i+'/local-plan').json()['related_resolutions']==[]
        a2=post(c,f'/api/workspaces/{w}/accounts',{'alias':'Other'})['id'];p2=f'/api/workspaces/{w}/accounts/{a2}/council';k=post(c,p2,{'question':'ALB unhealthy targets'})['id'];assert c.get(p2+'/'+k+'/local-plan').json()['related_resolutions']==[]
        assert c.get('/api/budget').json()['reserved_or_spent_inr']==0


def test_validation_no_sensitive_echo_and_stream_limit(tmp_path):
    with TestClient(create_app(tmp_path/'db',TOKEN),base_url=BASE,headers=HEAD) as c:
        bad=c.post('/api/vault/unlock',json={'passphrase':'PRIVATE'});assert bad.status_code==422 and 'PRIVATE' not in bad.text
        big=c.post('/api/workspaces',headers={'Content-Type':'application/json'},content=(x for x in [b'{"alias":"',b'a'*20000,b'"}']));assert big.status_code==413
        assert c.get('/').headers['permissions-policy']=='microphone=(self), camera=(), geolocation=()'


def test_vault_unlock_throttle(tmp_path):
    with TestClient(create_app(tmp_path/'db',TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);post(c,'/api/vault/lock',{})
        for _ in range(5):assert c.post('/api/vault/unlock',json={'passphrase':'incorrect-password'}).status_code==403
        assert c.post('/api/vault/unlock',json={'passphrase':PASS}).status_code==429


def test_voice_worker_vad_fallback_mock(monkeypatch,capsys):
    import sys, io
    np=pytest.importorskip('numpy')
    raw=struct.pack('<hh',400,-400)*8000
    monkeypatch.setattr(sys,'stdin',SimpleNamespace(buffer=io.BytesIO(raw)))
    calls=[]
    class Model:
        def __init__(self,*args,**kwargs): assert kwargs['local_files_only'] is True
        def transcribe(self,audio,**kwargs):
            calls.append(kwargs['vad_filter']);assert max(abs(audio)) > 400/32768
            return ([] if kwargs['vad_filter'] else [SimpleNamespace(text='Check ALB',no_speech_prob=.1,avg_logprob=-.2,compression_ratio=1.1)]),SimpleNamespace(language='en')
    monkeypatch.setitem(sys.modules,'faster_whisper',SimpleNamespace(WhisperModel=Model))
    voice_whisper.worker('en')
    r=json.loads(capsys.readouterr().out)
    assert r['vad_fallback'] and r['text']=='Check ALB' and calls==[True,False]


def test_interrupted_last_turn_not_reopened(tmp_path):
    db=tmp_path/'db'
    with TestClient(create_app(db,TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);w,a,_=scope(c);p=f'/api/workspaces/{w}/accounts/{a}/council';i=post(c,p,{'question':'Fake interrupted request'})['id']
    with sqlite3.connect(db) as c:c.execute("UPDATE council_cases SET attempts=4,status='calling' WHERE id=?",(i,))
    with TestClient(create_app(db,TOKEN),base_url=BASE,headers=HEAD) as c:
        unlock(c);assert c.get(p+'/'+i).json()['case']['status']=='completed'
        assert c.post(p+'/'+i+'/note',json={'text':'Offline follow-up after exhausted attempt limit'}).status_code==200
        assert c.get(p+'/'+i+'/local-plan').status_code==200
