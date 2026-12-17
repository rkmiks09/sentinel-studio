import pytest
from fastapi.testclient import TestClient
from sentinel.app import create_app
from sentinel import voice

@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path/'voice.db','token'),base_url='http://127.0.0.1:8765',headers={'Authorization':'Bearer token'}) as c:
        yield c


def test_voice_requires_auth_and_origin(client, monkeypatch):
    def forbidden(*args): pytest.fail('unauthorized microphone invocation')
    monkeypatch.setattr(voice,'run_windows',forbidden)
    assert client.post('/api/voice/listen',json={'language':'en-US','consent':True},headers={'Authorization':'Bearer wrong'}).status_code==401
    assert client.post('/api/voice/listen',json={'language':'en-US','consent':True},headers={'Origin':'https://other.example'}).status_code==403
    assert client.post('/api/voice/listen',json={'language':'en-US','consent':False}).status_code==422
    assert client.post('/api/voice/listen',json={'language':'en-US; echo x','consent':True}).status_code==422
    assert client.post('/api/voice/listen',json={'language':'en-US','consent':True,'command':'run'}).status_code==422


def test_local_voice_draft_only(client, monkeypatch):
    calls=[]
    def recognize(mode,language):
        calls.append((mode,language)); return {'ok':True,'text':'Check unhealthy targets','confidence':.88}
    monkeypatch.setattr(voice,'run_windows',recognize)
    assert client.get('/api/workspaces').json()==[]
    r=client.post('/api/voice/listen',json={'language':'en-US','consent':True}); assert r.status_code==200
    assert r.json()=={'text':'Check unhealthy targets','confidence':.88,'draft_only':True}
    assert calls==[('listen','en-US')]; assert client.get('/api/workspaces').json()==[]
    assert client.get('/api/budget').json()['reserved_or_spent_inr']==0


@pytest.mark.parametrize('result',[{'ok':False,'code':'no_speech'},{'ok':False,'code':'speech_unavailable'},{'ok':True,'text':'','confidence':.2},{'ok':True,'text':'x','confidence':2}])
def test_voice_failure_is_safe_and_releases_lock(client, monkeypatch, result):
    monkeypatch.setattr(voice,'run_windows',lambda *a:result)
    for _ in range(2): assert client.post('/api/voice/listen',json={'language':'en-US','consent':True}).status_code==422


def test_voice_assets(client):
    assert client.get('/static/voice.js').status_code==200
    assert 'voiceListen' in client.get('/').text
    assert 'localService===true' in client.get('/static/voice.js').text
