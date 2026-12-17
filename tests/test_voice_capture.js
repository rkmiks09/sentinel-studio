// Browser API mocks: exercise the production UI handlers, not actual microphone hardware.
const assert=require('node:assert/strict');
const fs=require('node:fs');const vm=require('node:vm');
const code=fs.readFileSync('sentinel/static/voice.js','utf8');
async function run(silent){
  const els=new Map();function $(id){if(!els.has(id))els.set(id,{value:'',textContent:'',dataset:{},hidden:false,checked:false,options:[],replaceChildren(...x){this.options=x;},add(o){this.options.push(o);},dispatchEvent(){},focus(){}});return els.get(id);}
  $('voiceEngine').value='whisper';$('voiceLanguage').value='en';$('voiceRaw').checked=true;$('voiceMic').value='';
  const calls=[];const tracks=[];let rec;
  class MediaRecorder{constructor(){this.state='inactive';this.mimeType='audio/webm';rec=this;}start(){this.state='recording';}stop(){this.state='inactive';this.ondataavailable({data:new Blob(['fake encoded audio'])});this.onstop();}}
  class AudioContext{async resume(){}async close(){}createMediaStreamSource(){return {connect(){},disconnect(){}};}createAnalyser(){return {fftSize:2048,disconnect(){},getFloatTimeDomainData(){}};}async decodeAudioData(){return {numberOfChannels:2,sampleRate:48000,getChannelData(i){return new Float32Array(48000).fill(silent||i===0?0:.08);}};}}
  const document={body:{dataset:{view:'council'}},hidden:false,addEventListener(){}};
  const context={$,w:()=> 'w',a:()=> 'a',workspaces:[{id:'w'}],document,window:{AudioContext,addEventListener(){}},MediaRecorder,Blob,Event,Option:class{constructor(label,value){this.label=label;this.value=value;}},performance,btoa,console,Uint8Array,Float32Array,DataView,Math,Promise,setInterval:()=>1,clearInterval(){},setTimeout:(f,n)=>{let t=setTimeout(f,n);t.unref();return t;},clearTimeout,navigator:{mediaDevices:{async getUserMedia(){const t={readyState:'live',enabled:true,label:'Test mic',stop(){this.stopped=true;}};tracks.push(t);return {getTracks:()=>[t],getAudioTracks:()=>[t]};},async enumerateDevices(){return [{kind:'audioinput',deviceId:'test',label:'Test mic'}];}}},api:async(path,method,data)=>{calls.push({path,data});return path.endsWith('local-status')?{available:true,languages:['auto','en','hi']}:{engine:'whisper_local',language:'en',text:'Check EC2'};}};
  vm.createContext(context);vm.runInContext(code,context);
  await $('voiceCheck').onclick();assert.equal($('voiceListen').disabled,false);assert.equal(tracks[0].stopped,true);
  await $('voiceListen').onclick();assert.equal(rec.state,'recording');assert.equal($('voiceFinish').disabled,false);
  await $('voiceFinish').onclick();assert.equal(tracks[1].stopped,true);assert.equal($('voiceReplay').disabled,false);
  assert.match($('voiceMetrics').textContent,/1\.0 s/);
  if(silent){assert.match($('voiceStatus').textContent,/returned silence/);assert.equal(calls.length,1);assert.equal($('question').value,'');}
  else{assert.equal(calls.length,2);assert.equal(calls[1].path,'/api/voice/transcribe');assert.equal(Buffer.from(calls[1].data.pcm,'base64').length,32000);assert.equal($('question').value,'Check EC2');}
}
(async()=>{await run(true);await run(false);console.log('2 mocked microphone-capture flows passed (silence and usable signal).');})().catch(e=>{console.error(e);process.exitCode=1;});
