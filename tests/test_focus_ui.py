import base64
from html.parser import HTMLParser
from pathlib import Path
from collections import Counter
import re
from fastapi.testclient import TestClient
from sentinel.app import create_app
from sentinel import voice_whisper

class Page(HTMLParser):
    def __init__(self): super().__init__(); self.ids=[]; self.views=[]; self.body={}
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'id' in a:self.ids.append(a['id'])
        if 'data-view' in a:self.views.append(a['data-view'])
        if tag=='body': self.body=a

def test_all_existing_js_controls_and_focus_navigation():
    static=Path(__file__).resolve().parents[1]/'sentinel'/'static'
    page=Page();page.feed((static/'index.html').read_text(encoding='utf-8'))
    assert all(n==1 for n in Counter(page.ids).values())
    for f in static.glob('*.js'):
        assert set(re.findall(r"\$\('([^']+)'\)",f.read_text(encoding='utf-8'))) <= set(page.ids)
    assert page.views==['council','knowledge','universe','office','professional']
    assert 'mode-council' in page.body['class']
    assert {'createAndPlan','question','voiceListen','liveLog','planLog','voiceSettings','reviewTools','paidTools','evidenceTools'} <= set(page.ids)

def test_local_voice_mocked_draft_only(tmp_path,monkeypatch):
    monkeypatch.setattr(voice_whisper,'local_ready',lambda:True)
    calls=[]
    def fake(raw,lang):
        calls.append((len(raw),lang));return {'text':'Check ALB target health','language':'en','draft_only':True,'engine':'whisper_local'}
    monkeypatch.setattr(voice_whisper,'transcribe_local',fake)
    with TestClient(create_app(tmp_path/'test.db','token'),base_url='http://127.0.0.1:8765',headers={'Authorization':'Bearer token'}) as c:
        assert c.get('/api/voice/local-status').json()['languages']==['auto','en','hi']
        pcm=base64.b64encode(b'\x10\x00'*4000).decode()
        body={'language':'auto','pcm':pcm,'consent':True}
        assert c.post('/api/voice/transcribe',json=body,headers={'Authorization':'Bearer wrong'}).status_code==401
        assert c.post('/api/voice/transcribe',json={**body,'consent':False}).status_code==422
        assert c.post('/api/voice/transcribe',json={**body,'pcm':'!!!!'}).status_code==422
        assert c.post('/api/voice/transcribe',json=body).json()['draft_only'] is True
        assert calls==[(8000,'auto')]
        assert c.get('/api/workspaces').json()==[]
        assert c.get('/api/budget').json()['reserved_or_spent_inr']==0
