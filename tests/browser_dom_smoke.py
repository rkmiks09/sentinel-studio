import sys, tempfile, os, io, re, shutil
from pathlib import Path
sys.path.insert(0,os.getcwd())
from PIL import Image
from fastapi.testclient import TestClient
from sentinel.app import create_app
from sentinel import council, voice_whisper
voice_whisper.local_ready=lambda: True
voice_count=[]
def fake_transcribe(raw,language):
    voice_count.append(len(raw));return {"text":"EC2 instance is stopped" if len(voice_count)==1 else "It is stopped", "language":"en", "draft_only":True, "engine":"whisper_local"}
voice_whisper.transcribe_local=fake_transcribe
from playwright.sync_api import sync_playwright
temp=tempfile.TemporaryDirectory(prefix="sentinel-dom-test-");p=Path(temp.name);calls=[]
output=Path(os.environ.get("SENTINEL_TEST_ARTIFACTS",str(p)));output.mkdir(parents=True,exist_ok=True)
os.environ['SENTINEL_ENABLE_AI']='1';os.environ['SENTINEL_OPENAI_API_KEY']='fake-no-network'
def fake(messages,model):
    calls.append(messages); n=len(calls);return f'Mocked specialist finding {n}. Evidence is insufficient. Confirm target health.', {1:'nexus',2:'guardian'}.get(n,'done'), {'prompt_tokens':100,'completion_tokens':40,'total_tokens':140}
council.provider=fake
client=TestClient(create_app(p/'test.db','browser-test-token',8766),base_url='http://127.0.0.1:8766')
root=Path('sentinel/static')
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('SENTINEL_TEST_CHROMIUM') or shutil.which('chromium') or shutil.which('google-chrome') or None,headless=True,args=['--no-sandbox','--disable-dev-shm-usage']);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept());
 # The browser has no network access. Exercise the real DOM and scripts using an explicit
 # in-process transport adapter to the real ASGI test app (no navigation or external calls).
 def bridge(source,path,method,headers,body):
  r=client.request(method,path,headers=headers,content=body or None)
  return {'ok':r.is_success,'status':r.status_code,'data':r.json()}
 page.expose_binding('sentinelTestTransport',bridge)
 page.set_content(re.sub(r'<script[^>]*></script>|<link[^>]*rel="stylesheet"[^>]*>','', (root/'index.html').read_text()))
 page.add_style_tag(content=(root/'style.css').read_text())
 page.evaluate('''()=>{Object.defineProperty(window,'sessionStorage',{value:{getItem:()=> 'browser-test-token',setItem:()=>{}}});window.fetch=async(path,opt={})=>{const r=await window.sentinelTestTransport(path,opt.method||'GET',opt.headers||{},opt.body||'');return {ok:r.ok,status:r.status,json:async()=>r.data}};if(!crypto.randomUUID)Object.defineProperty(crypto,'randomUUID',{value:()=> '10000000-0000-4000-8000-'+Math.random().toString(16).slice(2,14).padEnd(12,'0')});}''')
 page.evaluate("""()=>{let playback;window.__voicePlayed=[];window.__micOpened=0;Object.defineProperty(window,'speechSynthesis',{value:{getVoices:()=>[{name:'Test local voice',lang:'en-US',localService:true}],addEventListener(){},speak(u){window.__voicePlayed.push(u.text);playback=setTimeout(()=>u.onend?.(),80)},cancel(){clearTimeout(playback)}}});window.SpeechSynthesisUtterance=class{constructor(text){this.text=text}};Object.defineProperty(navigator,'mediaDevices',{value:{async getUserMedia(){window.__micOpened++;const t={readyState:'live',enabled:true,label:'Mock mic',stop(){}};return {getTracks:()=>[t],getAudioTracks:()=>[t]}},async enumerateDevices(){return [{kind:'audioinput',deviceId:'test',label:'Mock mic'}]}}});window.AudioContext=class{async resume(){}async close(){}createMediaStreamSource(){return {connect(){},disconnect(){}}}createAnalyser(){return {fftSize:2048,disconnect(){},getFloatTimeDomainData(){}}}async decodeAudioData(){return {numberOfChannels:1,sampleRate:48000,getChannelData(){return new Float32Array(48000).fill(.08)}}}};window.MediaRecorder=class{constructor(){this.state='inactive';this.mimeType='audio/webm'}start(){this.state='recording'}stop(){this.state='inactive';this.ondataavailable({data:new Blob(['fake audio bytes'])});this.onstop()}};}""")
 for file in re.findall(r'<script[^>]+src="/static/([^"]+)"', (root/'index.html').read_text()):page.add_script_tag(content=(root/file).read_text())
 page.wait_for_function("document.getElementById('health').textContent==='LOCAL ONLINE'")
 page.click('#newWorkspace');page.fill('#editorInput','Synthetic Alpha');page.click('#editorForm button[type=submit]');page.wait_for_function("document.getElementById('workspace').value!==''")
 page.click('#newAccount');page.fill('#editorInput','Sandbox');page.click('#editorForm button[type=submit]');page.wait_for_function("document.getElementById('account').value!==''")
 page.fill('#vaultPass','test-browser-vault-password');page.click('#unlockVault');page.locator('#question').wait_for();page.wait_for_function("!document.getElementById('createAndPlan').disabled")
 page.fill('#question','EC2 instance is running but ALB targets are unhealthy')
 im=io.BytesIO();Image.new('RGB',(80,40),'blue').save(im,'PNG');data=im.getvalue()
 page.evaluate('''(data)=>{const dt=new DataTransfer();dt.items.add(new File([new Uint8Array(data)],'synthetic.png',{type:'image/png'}));document.getElementById('dropZone').dispatchEvent(new DragEvent('drop',{dataTransfer:dt,bubbles:true,cancelable:true}));}''',list(data))
 page.wait_for_function("document.getElementById('attachmentStatus').textContent.includes('Ready: synthetic.png')")
 page.click('#createAndPlan');page.wait_for_function("document.getElementById('liveLog').textContent.includes('ENCRYPTED SCREENSHOT')&&document.getElementById('liveLog').textContent.includes('Saved local reply')")
 page.get_by_text('View saved screenshot locally',exact=True).click();page.locator('#liveLog img').wait_for();page.wait_for_function("document.querySelector('#liveLog img').complete && document.querySelector('#liveLog img').naturalWidth>0")
 page.evaluate('window.scrollTo(0,0)');page.screenshot(path=str(output/'Sentinel_RC1_UI.png'),full_page=False)
 page.locator('#paidTools > summary').click();page.check('#includeImage');page.click('#runCouncil');page.wait_for_function("document.getElementById('liveStatus').textContent.includes('completed')",timeout=15000)
 assert len(calls)==3 and 'image_url' in str(calls[0]) and 'Mocked specialist finding 1' in str(calls[1]);assert 'Guardian' in page.locator('#liveLog').inner_text()
 page.fill('#question','Target health check timeout observed');page.click('#reopenCouncil');page.wait_for_function("document.getElementById('liveStatus').textContent.includes('0/4 attempts')")
 page.locator('[data-view=universe]').click();page.wait_for_timeout(700);page.screenshot(path=str(output/'Sentinel_RC1_Command.png'))
 page.locator('[data-view=office]').click();page.wait_for_timeout(500);page.locator('[data-view=council]').click();page.click('#newConversation');page.click('#openVoice');page.click('#voiceCheck');page.wait_for_function("!document.getElementById('voiceSessionStart').disabled");page.click('#voiceSessionStart');page.wait_for_function("!document.getElementById('voiceFinish').disabled");page.click('#voiceFinish');page.wait_for_function("window.__voicePlayed.length>=1",timeout=15000);page.wait_for_function("!document.getElementById('voiceFinish').disabled",timeout=10000);page.click('#voiceFinish');page.wait_for_function("window.__voicePlayed.length>=2",timeout=15000);assert len(voice_count)==2;page.click('#voiceSessionStop');page.wait_for_timeout(1100);assert page.locator('#voiceSessionStop').is_disabled();assert page.locator('#voiceFinish').is_disabled();assert len(calls)==3;page.click('#lockVault');page.wait_for_function("document.getElementById('vaultState').textContent.includes('VAULT LOCKED')");assert not errors,errors
 print('Browser DOM integration passed: workspace, account, vault, actual synthetic drop event, encrypted screenshot preview, local reply, 3 mocked model turns with image/context, reopen, command/office navigation, lock. No page errors. Two mocked microphone → transcript → local send → spoken reply turns, with automatic re-listen and stop. Transport adapter, no network navigation.')
 b.close()
client.close();temp.cleanup()
