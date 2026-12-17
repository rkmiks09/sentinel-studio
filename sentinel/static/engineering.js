'use strict';
(()=>{
const examples={
 cidr:{title:'CIDR & overlap',help:'One canonical CIDR per line. IPv4 and IPv6 arithmetic; standard AWS IPv4 subnet usable-address estimate.',input:'10.10.0.0/16\n10.10.1.0/24\n10.20.0.0/16'},
 route:{title:'Route candidate lookup',help:'Paste a destination IP and explicit CIDR routes from one table. Equal-prefix matches are intentionally unresolved.',input:JSON.stringify({destination:'10.20.1.8',routes:[{cidr:'0.0.0.0/0',target:'nat-example',state:'active'},{cidr:'10.20.0.0/16',target:'tgw-example',state:'active'},{cidr:'10.20.1.0/24',target:'none',state:'blackhole'}]},null,2)},
 iam:{title:'IAM policy review',help:'Paste sanitized policy JSON. Pattern-based review only; never an effective permission decision.',input:JSON.stringify({Version:'2012-10-17',Statement:[{Effect:'Allow',Action:'s3:*',Resource:'*'},{Effect:'Deny',Action:'s3:DeleteBucket',Resource:'*'}]},null,2)},
 cost:{title:'Cost variance',help:'Normalized CSV with equal date ranges and identical cost basis and scope. Do not include total rows.',input:'service,baseline,current,currency,metric\nEC2,120,155,USD,UnblendedCost\nEBS,40,49,USD,UnblendedCost\nS3,18,16,USD,UnblendedCost'},
 backup:{title:'Backup recovery-point age',help:'Supply a fixed as-of timestamp, RPO target and latest completed recovery point per resource. Use null if unknown.',input:JSON.stringify({as_of:'2026-12-17T12:00:00Z',resources:[{resource:'Demo DB',rpo_hours:24,latest_completed_point:'2026-12-16T06:00:00Z'},{resource:'Demo volume',rpo_hours:12,latest_completed_point:'2026-12-17T07:00:00Z'},{resource:'Demo file system',rpo_hours:24,latest_completed_point:null}]},null,2)}
};
let selectedTool='cidr',seq=0;
const output=$('engResult'),input=$('engInput'),run=$('engRun');
const node=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
function reset(msg='Run an example to see results.'){seq++;run.disabled=false;output.replaceChildren(node('p',msg,'muted'));}
function choose(id){selectedTool=id;for(const b of document.querySelectorAll('[data-tool]')){b.classList.toggle('selected',b.dataset.tool===id);b.setAttribute('aria-pressed',String(b.dataset.tool===id));} $('engTitle').textContent=examples[id].title;$('engHelp').textContent=examples[id].help;input.value=examples[id].input;reset();}
for(const b of document.querySelectorAll('[data-tool]'))b.onclick=()=>choose(b.dataset.tool);
$('engExample').onclick=()=>{input.value=examples[selectedTool].input;reset();};$('engClear').onclick=()=>{input.value='';reset('Input and results cleared.');};
input.addEventListener('input',()=>reset('Input changed. Run analysis again.'));
function show(r){output.replaceChildren(node('span','LOCAL RESULT · NO PAID CALLS','eyebrow'),node('h3',r.title),node('p',r.summary));const wrapper=node('div',undefined,'eng-table-wrap'),table=node('table'),head=node('thead'),tr=node('tr');for(const k of r.columns)tr.append(node('th',k));head.append(tr);table.append(head);const body=node('tbody');for(const row of r.rows){const t=node('tr');for(const val of row)t.append(node('td',String(val)));body.append(t);}table.append(body);wrapper.append(table);output.append(wrapper);for(const note of r.notes)output.append(node('p',note,'eng-note'));output.append(node('p',r.limitation,'eng-limitation'));const ref=node('a','Official AWS reference');ref.href=r.reference;ref.target='_blank';ref.rel='noopener noreferrer';output.append(ref);}
run.onclick=async()=>{if(!input.value.trim()){reset('Enter input first.');return;}const request=++seq;run.disabled=true;output.replaceChildren(node('p','Computing locally…','muted'));try{const r=await api('/api/engineering','POST',{tool:selectedTool,data:input.value});if(request===seq)show(r);}catch(e){if(request===seq)output.replaceChildren(node('p',e.message,'eng-note'));}finally{if(request===seq)run.disabled=false;}};
// Clear transient inputs/results when changing accounts or locking the vault.
for(const id of ['workspace','account','lockVault'])$(id).addEventListener(id==='lockVault'?'click':'change',()=>{input.value='';reset('Context changed. Load a new synthetic example.');});
choose('cidr');
})();
