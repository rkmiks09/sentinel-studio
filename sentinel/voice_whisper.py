"""Optional multilingual local speech worker. No audio files or cloud inference."""
import array
import math
import base64
import binascii
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Literal
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

MODEL_DIR = Path(__file__).resolve().parent.parent / 'models' / 'voice-small'
MAX_BYTES = 25 * 16000 * 2
REQUIRED = ('model.bin', 'config.json', 'tokenizer.json', 'vocabulary.txt')
LANGUAGES = ('auto', 'en', 'hi')

class AudioDraft(BaseModel):
    model_config = ConfigDict(extra='forbid')
    language: Literal['auto', 'en', 'hi'] = 'auto'
    consent: Literal[True]
    pcm: str = Field(min_length=4, max_length=1_066_668)


def local_ready():
    return importlib.util.find_spec('faster_whisper') is not None and all((MODEL_DIR / name).is_file() for name in REQUIRED)


def parse_audio(value):
    try:
        raw = base64.b64decode(value, validate=True)
    except (ValueError, binascii.Error):
        raise HTTPException(422, 'Invalid microphone recording.') from None
    if len(raw) < 8000 or len(raw) > MAX_BYTES or len(raw) % 2:
        raise HTTPException(422, 'Record between 0.25 and 25 seconds of microphone audio.')
    return raw


def signal_metrics(raw):
    samples = array.array('h'); samples.frombytes(raw)
    if sys.byteorder != 'little': samples.byteswap()
    if not samples: return {'seconds': 0, 'peak_dbfs': -120, 'rms_dbfs': -120, 'active_seconds': 0, 'clipped_percent': 0}
    def db(value): return round(20 * math.log10(max(value, 1e-6)), 1)
    peak = max(abs(x) for x in samples) / 32768
    rms = math.sqrt(sum(x*x for x in samples)/len(samples))/32768
    active = sum(len(chunk) for start in range(0,len(samples),320) if (chunk:=samples[start:start+320]) and math.sqrt(sum(x*x for x in chunk)/len(chunk))/32768 >= .0008)
    return {'seconds':round(len(samples)/16000,2),'peak_dbfs':db(peak),'rms_dbfs':db(rms),'active_seconds':round(active/16000,2),'clipped_percent':round(100*sum(abs(x)>=32700 for x in samples)/len(samples),2)}


def transcribe_local(raw, language):
    if not local_ready():
        raise HTTPException(503, 'Local Whisper is not installed. Run SETUP_VOICE.cmd first.')
    # Short-lived process keeps inference memory separate and enforces an execution deadline.
    env = {k: v for k, v in os.environ.items() if k.upper() in {'SYSTEMROOT','WINDIR','PATH','TEMP','TMP','USERPROFILE','APPDATA','LOCALAPPDATA','SYSTEMDRIVE','PROGRAMFILES','PROGRAMFILES(X86)','COMSPEC','PATHEXT','HOMEDRIVE','HOMEPATH','USERNAME','USERDOMAIN','HOME','LANG','LC_ALL'}}
    env.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1', PYTHONIOENCODING='utf-8')
    try:
        r = subprocess.run([sys.executable, '-m', 'sentinel.voice_whisper', '--worker', language], cwd=MODEL_DIR.parent.parent, env=env, input=raw, capture_output=True, timeout=150, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if r.returncode or len(r.stdout)>30000: raise ValueError('worker failed')
        data = json.loads(r.stdout)
        if not isinstance(data,dict): raise ValueError('invalid worker result')
    except subprocess.TimeoutExpired:
        raise HTTPException(408, 'Local transcription timed out. Try a shorter sentence.') from None
    except (OSError, ValueError):
        raise HTTPException(503, 'Local Whisper failed to start. Check voice setup and available RAM.') from None
    if data.get('error'):
        m=signal_metrics(raw)
        messages={'silent':'No microphone signal. Select the correct input and check Windows microphone permissions.', 'quiet':'Recording is too quiet or brief. Move closer, raise input volume, then record again.', 'no_speech':'Audio was captured, but Whisper found no reliable speech. Listen to the recording; select English or Hindi and try again.'}
        raise HTTPException(422, messages.get(data['error'],'No usable transcript.') + f" Recording: {m['seconds']} s, peak {m['peak_dbfs']} dBFS, RMS {m['rms_dbfs']} dBFS.")
    text = data.get('text'); lang = data.get('language')
    if not isinstance(text,str) or not text.strip() or len(text)>6000 or not isinstance(lang,str) or len(lang)>12:
        raise HTTPException(422, 'No usable transcript. Please try again.')
    return {'text':text.strip(), 'language':lang, 'draft_only':True, 'engine':'whisper_local','signal':signal_metrics(raw),'vad_fallback':bool(data.get('vad_fallback'))}


def worker(language):
    import numpy as np
    from faster_whisper import WhisperModel
    raw=sys.stdin.buffer.read(MAX_BYTES+1)
    if not 8000<=len(raw)<=MAX_BYTES or len(raw)%2: raise ValueError('audio length')
    metrics=signal_metrics(raw)
    audio=np.frombuffer(raw,dtype='<i2').astype(np.float32)/32768
    if metrics['peak_dbfs'] < -80:
        print(json.dumps({'error':'silent'})); return
    if metrics['active_seconds'] < .12 or metrics['peak_dbfs'] < -57:
        print(json.dumps({'error':'quiet'})); return
    # Bounded gain: improve quiet speech without turning digital silence into speech.
    peak=float(np.max(np.abs(audio)))
    gain=min(12.0,max(1.0,.65/max(peak,1e-6)))
    audio=np.clip(audio*gain,-1,1)
    model=WhisperModel(str(MODEL_DIR),device='cpu',compute_type='int8',cpu_threads=4,num_workers=1,local_files_only=True)
    args=dict(language=None if language=='auto' else language,task='transcribe',beam_size=3,condition_on_previous_text=False,temperature=0.0,hotwords='AWS, EC2, ALB, VPC, IAM, S3, RDS, CloudWatch, EBS, EFS, Transit Gateway, Route 53, Kubernetes, Sentinel, Atlas')
    def decode(vad):
        segments,info=model.transcribe(audio,vad_filter=vad,**args)
        # Reject low-confidence/no-speech segments; all returned text remains a draft.
        good=[s.text.strip() for s in segments if s.text.strip() and s.no_speech_prob<.65 and s.avg_logprob>=-1.2 and s.compression_ratio<2.5]
        return ' '.join(good).strip(),info.language
    text,lang=decode(True); fallback=False
    if not text and metrics['active_seconds']>=.3:
        text,lang=decode(False); fallback=True
    print(json.dumps({'text':text,'language':lang,'vad_fallback':fallback} if text else {'error':'no_speech'},ensure_ascii=False))


def setup():
    from faster_whisper.utils import download_model
    if local_ready():
        print('Local model already installed; no new model download.',flush=True);return
    print('Downloading public multilingual Whisper small model. No microphone or customer data is accessed.',flush=True)
    MODEL_DIR.mkdir(parents=True,exist_ok=True)
    download_model('small',output_dir=str(MODEL_DIR))
    if not local_ready(): raise RuntimeError('Model incomplete; rerun setup.')
    print('Local model files ready. Launch Sentinel and check voice support.',flush=True)

if __name__=='__main__':
    if sys.argv[1:]==['--setup']: setup()
    elif len(sys.argv)==3 and sys.argv[1]=='--worker' and sys.argv[2] in LANGUAGES: worker(sys.argv[2])
    else: raise SystemExit('Use --setup for the explicit public model download.')
