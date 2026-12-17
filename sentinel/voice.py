"""Opt-in, bounded Windows desktop speech recognition. No cloud or audio files."""
import json
import os
from pathlib import Path
import subprocess
import threading
from typing import Literal
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict
from . import voice_whisper

# Fixed code only; never interpolate transcripts, user commands, or arbitrary paths.
_SCRIPT = r'''
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$engine = $null
try {
  Add-Type -AssemblyName System.Speech
  $recognizers = @([System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers())
  if ($env:SENTINEL_VOICE_MODE -eq 'probe') {
    $languages = @($recognizers | ForEach-Object { $_.Culture.Name } | Sort-Object -Unique)
    @{ok=$true; languages=$languages} | ConvertTo-Json -Compress
  } else {
    $chosen = $recognizers | Where-Object { $_.Culture.Name -eq $env:SENTINEL_VOICE_LANGUAGE } | Select-Object -First 1
    if ($null -eq $chosen) { @{ok=$false; code='language_unavailable'} | ConvertTo-Json -Compress; exit 0 }
    $engine = [System.Speech.Recognition.SpeechRecognitionEngine]::new($chosen)
    $engine.LoadGrammar([System.Speech.Recognition.DictationGrammar]::new())
    $engine.SetInputToDefaultAudioDevice()
    $engine.BabbleTimeout = [TimeSpan]::FromSeconds(3)
    $engine.EndSilenceTimeout = [TimeSpan]::FromMilliseconds(800)
    $result = $engine.Recognize([TimeSpan]::FromSeconds(6))
    if ($null -eq $result) { @{ok=$false; code='no_speech'} | ConvertTo-Json -Compress }
    else { @{ok=$true; text=$result.Text; confidence=$result.Confidence} | ConvertTo-Json -Compress }
  }
} catch { @{ok=$false; code='speech_unavailable'} | ConvertTo-Json -Compress }
finally { if ($null -ne $engine) { $engine.Dispose() } }
'''

class Listen(BaseModel):
    model_config = ConfigDict(extra='forbid')
    language: Literal['en-US','en-GB','en-IN','hi-IN','en-AU','en-CA']
    consent: Literal[True]


def run_windows(mode, language='en-US'):
    if os.name != 'nt':
        raise HTTPException(503, 'Windows desktop speech recognition is unavailable on this host.')
    exe = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    # Do not pass the API key or other inherited application secrets to the helper.
    env = {k: v for k, v in os.environ.items() if k.upper() in {'SYSTEMROOT','WINDIR','PATH','TEMP','TMP','USERPROFILE','APPDATA','LOCALAPPDATA','SYSTEMDRIVE','PROGRAMFILES','PROGRAMFILES(X86)','PSMODULEPATH','COMSPEC','PATHEXT','HOMEDRIVE','HOMEPATH','USERNAME','USERDOMAIN'}}
    env.update(SENTINEL_VOICE_MODE=mode, SENTINEL_VOICE_LANGUAGE=language)
    try:
        result = subprocess.run([str(exe), '-NoLogo', '-NoProfile', '-NonInteractive', '-Command', _SCRIPT], env=env, stdin=subprocess.DEVNULL, capture_output=True, encoding='utf-8', errors='replace', timeout=16 if mode=='listen' else 8, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0), check=False)
        if result.returncode or len(result.stdout)>20000: raise ValueError('invalid helper result')
        data=json.loads(result.stdout.lstrip('\ufeff'))
        if not isinstance(data,dict): raise ValueError('invalid helper result')
        return data
    except subprocess.TimeoutExpired:
        raise HTTPException(408,'Speech session timed out and was stopped. Try a shorter sentence.') from None
    except (OSError, ValueError):
        raise HTTPException(503,'Windows speech helper unavailable. Check installed desktop speech features and microphone access.') from None


def register(app, protected):
    lock=threading.Lock()
    @app.get('/api/voice/local-status',dependencies=protected)
    def local_status():
        return {'available':voice_whisper.local_ready(),'languages':['auto','en','hi'],'mode':'whisper_local'}
    @app.post('/api/voice/transcribe',dependencies=protected)
    def transcribe(body:voice_whisper.AudioDraft):
        if not lock.acquire(blocking=False): raise HTTPException(409,'A voice session is already active.')
        try:
            return voice_whisper.transcribe_local(voice_whisper.parse_audio(body.pcm),body.language)
        finally: lock.release()
    @app.get('/api/voice/status',dependencies=protected)
    def voice_status():
        if os.name!='nt': return {'available':False,'languages':[],'mode':'windows_desktop_local'}
        data=run_windows('probe')
        supported={'en-US','en-GB','en-IN','hi-IN','en-AU','en-CA'}
        langs=data.get('languages',[])
        langs=[x for x in langs if isinstance(x,str) and x in supported] if isinstance(langs,list) else []
        return {'available':bool(data.get('ok') and langs),'languages':langs,'mode':'windows_desktop_local'}
    @app.post('/api/voice/listen',dependencies=protected)
    def listen(body:Listen):
        if not lock.acquire(blocking=False): raise HTTPException(409,'A microphone session is already active.')
        try:
            data=run_windows('listen',body.language)
            if not data.get('ok'):
                raise HTTPException(422,{'language_unavailable':'Selected desktop speech language is not installed.','no_speech':'No speech recognized. Try a short sentence.','speech_unavailable':'Windows speech recognition or microphone is unavailable.'}.get(data.get('code'),'Speech recognition failed.'))
            text=data.get('text'); confidence=data.get('confidence')
            if not isinstance(text,str) or not text.strip() or len(text)>6000 or isinstance(confidence,bool) or not isinstance(confidence,(int,float)) or not 0<=confidence<=1:
                raise HTTPException(422,'No usable transcript. Type or try a shorter sentence.')
            return {'text':text.strip(),'confidence':confidence,'draft_only':True}
        finally: lock.release()
