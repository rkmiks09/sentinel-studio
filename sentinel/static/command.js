'use strict';
// CPU-light 3D scene geometry, perspective projection and depth sorting.
// No external libraries, textures, network requests, or WebGL dependency.
(()=>{
const canvas=$('mesh'),ctx=canvas.getContext('2d');
let view='council',source='live',yaw=.15,pitch=.14,zoom=1,rot=0,drag=null,hit=[],last=0,windowStart=0,frames=0,dirty=true,linkKey='',linkAt=0,latest=null,systemBusy=false;
const TAU=Math.PI*2,clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const domains=['OPS','SEC','DATA','COST','CORE'];const domainLabels={OPS:'OPERATIONS',SEC:'SECURITY',DATA:'DATA & RECOVERY',COST:'FINOPS',CORE:'INTELLIGENCE'};
const name=id=>agentName(id);
function linkRecords(){return source==='live'?(globalThis.councilVisualScope===w()+'|'+a()?globalThis.councilRecords||[]:[]):events;}
function currentLink(){return [...linkRecords()].reverse().find(r=>r.sender&&r.receiver&&r.receiver!=='done')||null;}
function updateLink(){const r=currentLink();const k=r?`${source}|${w()}|${a()}|${source==='live'?$('liveCase').value:i()}|${linkRecords().length}|${r.sender}|${r.receiver}`:'';if(k!==linkKey){linkKey=k;linkAt=performance.now();}latest=r;}
function refresh(){updateLink();dirty=true;const records=linkRecords();const activeNow=source==='synthetic'&&running,liveRunning=source==='live'&&globalThis.councilRunState?.scope===w()+'|'+a()+'|'+$('liveCase').value;
 $('linkCaption').textContent=latest?`${name(latest.sender)} → ${name(latest.receiver)} · ${source==='live'?'AI record':'synthetic record'}`:'No recorded handoff';
 $('sceneStatus').textContent=activeNow?'SIMULATION RUNNING':liveRunning?'COUNCIL REQUEST IN PROGRESS':records.length?(source==='live'?'AI CASE HISTORY':'SYNTHETIC HISTORY'):'REGISTRY / IDLE';
 $('sceneDetail').textContent=liveRunning?'Authorized provider call or handoff in progress.':latest?`Last handoff: ${name(latest.sender)} → ${name(latest.receiver)}`:'No active communication verified.';
 $('showSynthetic').classList.toggle('selected',source==='synthetic');$('showLive').classList.toggle('selected',source==='live');$('eventLog').hidden=source==='live';$('councilTimeline').hidden=source!=='live';
 if(source==='live'){$('councilTimeline').replaceChildren();if(!records.length){const p=document.createElement('p');p.className='empty';p.textContent='No saved AI messages in the selected unlocked case.';$('councilTimeline').append(p)}for(const r of records){const d=document.createElement('div'),h=document.createElement('strong'),p=document.createElement('p'),m=document.createElement('small');d.className='message';h.textContent=`${name(r.sender)} → ${r.receiver==='done'?'Review complete':name(r.receiver)}`;p.textContent=r.message;m.textContent='AI output · unverified';d.append(h,m,p);$('councilTimeline').append(d)}}
 if(view==='office'){const dir=$('officeDirectory');dir.replaceChildren();for(const ag of agents){const b=document.createElement('button'),sm=document.createElement('small');b.textContent=ag.name;sm.textContent=ag.role;b.append(sm);b.classList.toggle('selected',ag.id===selected);b.onclick=()=>profile(ag.id);dir.append(b)}}
}
function setSource(s){source=s;refresh();render(true)}
$('showSynthetic').onclick=()=>setSource('synthetic');$('showLive').onclick=()=>setSource('live');
function reset(){yaw=view==='office'?.22:.15;pitch=view==='office'?-.53:.14;zoom=1;rot=0;dirty=true;render(true)}
function selectView(v){if(v!==view)globalThis.sentinelVoice?.clear();view=v;document.body.dataset.view=v;document.body.classList.remove('professional','mode-council','mode-knowledge');if(v==='professional')document.body.classList.add('professional');if(v==='council')document.body.classList.add('mode-council');if(v==='knowledge')document.body.classList.add('mode-knowledge');for(const b of document.querySelectorAll('[data-view]'))b.classList.toggle('selected',b.dataset.view===v);$('fullScreen').hidden=!['universe','office'].includes(v);$('fullScreen').disabled=$('fullScreen').hidden;$('officeDirectory').hidden=v!=='office';$('sceneTitle').textContent=v==='office'?'VIRTUAL ENGINEERING OFFICE':'OPERATIONAL NEURAL MESH';$('sceneMode').textContent=v==='office'?'27 WORKSTATIONS / INTERACTIVE':'NEURAL NETWORK / 27 SPECIALISTS';if(v==='council')setSource('live');reset();refresh();}
for(const b of document.querySelectorAll('[data-view]'))b.onclick=()=>selectView(b.dataset.view);
$('talkAgent').onclick=()=>{selectView('council');if(!$('liveCouncil').hidden){$('startAgent').value=selected;$('question').focus();$('question').scrollIntoView({block:'center'});}else{$('vaultPass').focus();toast('Unlock vault, then choose the specialist to start a case.');}};
$('fullScreen').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await $('visualStage').requestFullscreen();}catch{toast('Fullscreen unavailable in this browser.');}};
$('resetCamera').onclick=reset;$('quality').onchange=()=>{dirty=true;if($('quality').value==='off')$('fps').textContent='Animation off';render(true)};
function line(a,b,color,width=1){ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.lineWidth=width;ctx.strokeStyle=color;ctx.stroke()}
function polygon(p,fill,stroke){ctx.beginPath();p.forEach((q,k)=>k?ctx.lineTo(q.x,q.y):ctx.moveTo(q.x,q.y));ctx.closePath();if(fill){ctx.fillStyle=fill;ctx.fill()}if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=1;ctx.stroke()}}
function glow(p,r,c){const g=ctx.createRadialGradient(p.x,p.y,0,p.x,p.y,r);g.addColorStop(0,c+'55');g.addColorStop(1,c+'00');ctx.fillStyle=g;ctx.fillRect(p.x-r,p.y-r,r*2,r*2)}
function label(p,text,color,size=11){ctx.font=`600 ${size}px Segoe UI, sans-serif`;ctx.textAlign='center';const width=ctx.measureText(text).width+12;ctx.fillStyle='#101820e8';ctx.fillRect(p.x-width/2,p.y-size,width,size+5);ctx.fillStyle=color;ctx.fillText(text,p.x,p.y)}
function render(force=false,ts=performance.now()){
 if(!['universe','office'].includes(view)||document.hidden||!canvas.clientWidth)return;
 const quality=$('quality').value,off=quality==='off',eco=quality==='eco',interval=eco?66:33;
 if(!force&&(off&&!dirty||ts-last<interval))return;
 if(!force){last=ts;frames++;if(!windowStart)windowStart=ts;if(ts-windowStart>1000){$('fps').textContent=off?'Animation off':Math.round(frames*1000/(ts-windowStart))+' FPS';frames=0;windowStart=ts}}
 if(!off&&!matchMedia('(prefers-reduced-motion: reduce)').matches&&view==='universe'&&!drag)rot+=force?0:.0014;dirty=false;updateLink();const W=canvas.clientWidth,H=canvas.clientHeight,d=Math.min(devicePixelRatio||1,eco?1:quality==='ultra'?1.75:1.25);
 if(canvas.width!==Math.round(W*d)||canvas.height!==Math.round(H*d)){canvas.width=Math.round(W*d);canvas.height=Math.round(H*d)}ctx.setTransform(d,0,0,d,0,0);ctx.clearRect(0,0,W,H);
 const cx=W/2,cy=H*.53,rad=(view==='universe'?Math.min(W*.23,H*.31):Math.min(W*.38,H*.36))*zoom;
 const bg=ctx.createRadialGradient(cx,cy,0,cx,cy,Math.max(W,H)*.65);bg.addColorStop(0,'#152631');bg.addColorStop(.47,'#101820');bg.addColorStop(1,'#080b10');ctx.fillStyle=bg;ctx.fillRect(0,0,W,H);
 for(let x=0;x<W;x+=36)for(let y=0;y<H;y+=36){ctx.fillStyle='#899bb418';ctx.fillRect(x,y,1,1)}
 const ca=Math.cos(yaw),sa=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
 function P(x,y,z){let xx=x*ca-z*sa,zz=x*sa+z*ca,yy=y*cp-zz*sp,z2=y*sp+zz*cp;const f=900/Math.max(250,900+z2);return{x:cx+xx*f,y:cy+yy*f,z:z2,p:f}}
 function circle(r,y,color,tilt=0){ctx.beginPath();let count=eco?40:72;for(let j=0;j<=count;j++){let a=j/count*TAU,q=P(Math.cos(a)*r,y+Math.sin(a)*r*tilt,Math.sin(a)*r);j?ctx.lineTo(q.x,q.y):ctx.moveTo(q.x,q.y)}ctx.strokeStyle=color;ctx.lineWidth=1;ctx.stroke()}
 let pts=[];
 if(view==='universe'){
  for(const [r,y,c] of [[.77,0,'#36779145'],[.65,-.14,'#4177b035']])circle(rad*r,rad*y,c);
  // Actual 3D point geometry for the reactor: rotating meridians and parallels.
  const core=P(0,0,0),cr=rad*.46;glow(core,cr*2.3,'#71aac0');
  const webgl=!eco&&globalThis.sentinelCore3D?.(ctx,core.x,core.y,cr,yaw+rot,pitch);$('rendererType').textContent=webgl?'WEBGL CORE + GRAPH':'CANVAS GRAPH';if(!webgl){const grad=ctx.createRadialGradient(core.x-cr*.25,core.y-cr*.2,0,core.x,core.y,cr);grad.addColorStop(0,'#338aac');grad.addColorStop(.55,'#153b59');grad.addColorStop(1,'#081928');ctx.beginPath();ctx.arc(core.x,core.y,cr,0,TAU);ctx.fillStyle=grad;ctx.fill();
  for(let k=-3;k<=3;k++){const lat=k*Math.PI/9;circle(cr*Math.cos(lat),cr*Math.sin(lat),'#62d6f38a')}
  for(let k=0;k<(eco?5:9);k++){let phi=k*Math.PI/9;ctx.beginPath();for(let j=0;j<=48;j++){let a=j/48*TAU,q=P(cr*Math.cos(a)*Math.cos(phi),cr*Math.sin(a),cr*Math.cos(a)*Math.sin(phi));j?ctx.lineTo(q.x,q.y):ctx.moveTo(q.x,q.y)}ctx.strokeStyle='#65dcf678';ctx.stroke()}}
  for(let k=0;k<3;k++)circle(cr*(1.28+k*.2),0,k===1?'#71849566':'#7ab7c888',Math.sin(k*2+rot)*.34);
  // A stable, grouped operational mesh. Camera orbit changes projection, not group membership.
  const ringAgents=agents.filter(ag=>ag.id!=='atlas'),pos=new Map();
  const sectors={OPS:[-1.75,-.90,2],CORE:[1.05,-.90,2],SEC:[-1.75,.78,2],DATA:[.36,.85,2],COST:[1.65,.85,2]};
  const palette={OPS:'#78afc0',SEC:'#c09a9d',DATA:'#9aaec8',COST:'#99bca8',CORE:'#b6a9cf'};
  for(const domain of domains){const group=ringAgents.filter(ag=>ag.group===domain),[sx,sy,cols]=sectors[domain],dx=.55,dy=.30;const rows=Math.ceil(group.length/cols),left=sx-.21,right=sx+(cols-1)*dx+.35,top=sy-.24,bottom=sy+(rows-1)*dy+.24;const z=domain==='SEC'||domain==='COST'?rad*.10:0;
    const corners=[[left,top],[right,top],[right,bottom],[left,bottom]].map(([x,y])=>P(x*rad,y*rad,z));polygon(corners,'#141e27d0','#334955');
    const title=P((left+.04)*rad,(top-.075)*rad,z);ctx.textAlign='left';ctx.font='600 10px Segoe UI, sans-serif';ctx.fillStyle=palette[domain];ctx.fillText(domainLabels[domain]+' / '+String(group.length).padStart(2,'0'),title.x,title.y);
    const hub=P((sx+(cols-1)*dx/2)*rad,(sy+(rows-1)*dy/2)*rad,z);line(core,hub,'#627f8e36',1.1);
    for(const [k,ag] of group.entries()){const x=sx+(k%cols)*dx,y=sy+Math.floor(k/cols)*dy;const point=P(x*rad,y*rad,z);pos.set(ag.id,{...point,ag,r:clamp(rad*.055*point.p,8,14)});}
  }
  pts=agents.map(ag=>ag.id==='atlas'?{...core,ag,r:cr}:pos.get(ag.id)).filter(Boolean).sort((a,b)=>b.z-a.z);
  // Registry spokes are structural; only recorded handoffs light up.
  for(const r of linkRecords().slice(-12)){const x=pts.find(p=>p.ag.id===r.sender),y=pts.find(p=>p.ag.id===r.receiver);if(x&&y)line(x,y,'#739fa65a',1.2);}
 }else{
  // 3D floor grid and desk volumes, each derived from the same projection camera.
  $('rendererType').textContent='CANVAS OFFICE';const step=rad*.35;const xs=4.9*step,zs=3.0*step,floor=rad*.25;
  for(let k=-5;k<=5;k++)line(P(k*step,floor,-zs),P(k*step,floor,zs),'#23537360');for(let k=-3;k<=3;k++)line(P(-xs,floor,k*step),P(xs,floor,k*step),'#23537360');
  pts=agents.map((ag,j)=>{const x=((j%7)-3)*step*1.35,z=(Math.floor(j/7)-1.5)*step*1.65,y=floor-step*.37;return{...P(x,y,z),ag,r:clamp(step*.28,12,22),x3:x,y3:y,z3:z,step}}).sort((a,b)=>b.z-a.z);
  function face(v,f,stroke){polygon(v.map(q=>P(...q)),f,stroke)}
  for(const p of pts){const {x3:x,z3:z,y3:y,step:s,ag}=p,hw=s*.46,hd=s*.35,base=floor,top=y;
   const c=ag.color;face([[x-hw,base,z-hd],[x+hw,base,z-hd],[x+hw,base,z+hd],[x-hw,base,z+hd]],'#0b2033','#284f64');
   face([[x-hw,top,z+hd],[x+hw,top,z+hd],[x+hw,base,z+hd],[x-hw,base,z+hd]],'#0c2237','#2c5870');face([[x+hw,top,z-hd],[x+hw,top,z+hd],[x+hw,base,z+hd],[x+hw,base,z-hd]],'#102a40','#345a70');face([[x-hw,top,z-hd],[x+hw,top,z-hd],[x+hw,top,z+hd],[x-hw,top,z+hd]],'#18384e',c+'80');
   const mt=top-s*.55,mz=z-hd*.45,mw=hw*.75;face([[x-mw,mt,mz],[x+mw,mt,mz],[x+mw,top-s*.11,mz],[x-mw,top-s*.11,mz]],'#061725',c);const m=P(x,mt+s*.18,mz);glow(m,s*.5,c);for(let i=0;i<3;i++)line(P(x-mw*.75,mt+s*(.12+i*.08),mz),P(x+mw*(.4-i*.12),mt+s*(.12+i*.08),mz),c+'b0');
   const person=P(x,top-s*.16,z+hd*.8);ctx.beginPath();ctx.arc(person.x,person.y,Math.max(4,s*.09),0,TAU);ctx.fillStyle=c;ctx.fill();p.x=person.x;p.y=person.y;p.r=Math.max(12,s*.35);
  }
 }
 const recent=latest&&!off&&!matchMedia('(prefers-reduced-motion: reduce)').matches&&ts-linkAt<1900;
 if(latest){const a=pts.find(p=>p.ag.id===latest.sender),b=pts.find(p=>p.ag.id===latest.receiver);if(a&&b){line(a,b,recent?'#67ffdd':'#5dd5c878',recent?3:1.5);if(recent){for(let k=0;k<3;k++){const f=((ts-linkAt)/950+k*.22)%1,p={x:a.x+(b.x-a.x)*f,y:a.y+(b.y-a.y)*f};glow(p,19,'#62ffdb');ctx.beginPath();ctx.arc(p.x,p.y,3.4,0,TAU);ctx.fillStyle='#eafffa';ctx.fill()}}}}
 hit=pts;
 for(const p of pts){const ag=p.ag,sel=selected===ag.id,on=latest&&(ag.id===latest.sender||ag.id===latest.receiver),central=ag.id==='atlas';if(view==='universe'&&!central){const r=p.r;if(sel||on)glow(p,r*2.0,ag.color);const corners=Array.from({length:6},(_,j)=>({x:p.x+Math.cos(j*TAU/6+Math.PI/6)*r*1.24,y:p.y+Math.sin(j*TAU/6+Math.PI/6)*r*1.24}));polygon(corners,sel?'#384e59':'#1e2933',sel||on?'#bce4e7':'#586b7a');const inset=corners.map(q=>({x:p.x+(q.x-p.x)*.67,y:p.y+(q.y-p.y)*.67}));polygon(inset,'#10171f',null);ctx.fillStyle=sel||on?'#c9f3ee':'#8096a4';ctx.fillRect(p.x-2,p.y-2,4,4);if(on||sel){ctx.beginPath();ctx.arc(p.x,p.y,r*1.65,0,TAU);ctx.strokeStyle=on?'#90cdbb':'#b3cbd3';ctx.lineWidth=1;ctx.stroke()}}
  if(sel&&view==='office'){ctx.beginPath();ctx.arc(p.x,p.y,p.r*.7,0,TAU);ctx.strokeStyle='#fff';ctx.stroke()}
  if(central&&view==='universe'){label({x:p.x,y:p.y+3},'ATLAS / CONTROL','#e2edf0',12)}else if(sel||on||view==='office'||W>=760){if(view==='universe'){ctx.font='600 '+(W>=1000?11:10)+'px Segoe UI, sans-serif';ctx.textAlign='left';ctx.fillStyle=sel?'#ffffff':'#c5d0da';ctx.fillText(ag.name,p.x+p.r+7,p.y+3);}else label({x:p.x,y:p.y+p.r*.92},ag.name,sel?'#ffffff':'#aebdc9',sel?12:10);}
 }
}
function loop(ts){render(false,ts);requestAnimationFrame(loop)}requestAnimationFrame(loop);
canvas.addEventListener('pointerdown',e=>{drag={x:e.clientX,y:e.clientY,m:0};canvas.setPointerCapture(e.pointerId)});canvas.addEventListener('pointermove',e=>{if(!drag)return;let dx=e.clientX-drag.x,dy=e.clientY-drag.y;drag.m+=Math.abs(dx)+Math.abs(dy);yaw+=dx*.008;pitch=clamp(pitch+dy*.007,-1.35,1.35);drag.x=e.clientX;drag.y=e.clientY;render(true)});canvas.addEventListener('pointerup',e=>{if(drag&&drag.m<6){const b=canvas.getBoundingClientRect(),x=e.clientX-b.left,y=e.clientY-b.top;const h=[...hit].reverse().find(p=>Math.hypot(p.x-x,p.y-y)<p.r+5);if(h)profile(h.ag.id)}drag=null});canvas.addEventListener('pointercancel',()=>drag=null);canvas.addEventListener('wheel',e=>{e.preventDefault();zoom=clamp(zoom-e.deltaY*.001,.5,1.6);render(true)},{passive:false});window.addEventListener('resize',()=>render(true));document.addEventListener('fullscreenchange',()=>render(true));document.addEventListener('visibilitychange',()=>{windowStart=0;frames=0;if(!document.hidden)render(true)});
async function monitor(){if(systemBusy||document.hidden||!token)return;systemBusy=true;try{const s=await api('/api/system-health');for(const [id,val,suffix] of [['cpuStat',s.cpu_percent,'%'],['ramStat',s.memory_percent,'%'],['freeStat',s.memory_available_gib,' GiB'],['rssStat',s.process_rss_mib,' MiB']])$(id).textContent=val==null?'Unavailable':val+suffix;$('ramStat').classList.toggle('warn',s.memory_percent>=85);if(s.memory_percent>=88&&['balanced','ultra'].includes($('quality').value)){$('quality').value='eco';toast('High host memory pressure: switched renderer to Eco.');}}catch{}finally{systemBusy=false}}
setInterval(monitor,5000);monitor();globalThis.renderSentinel=render;globalThis.refreshCommand=refresh;selectView('council');
})();
