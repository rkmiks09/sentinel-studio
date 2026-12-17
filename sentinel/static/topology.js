'use strict';
// Schematic of supplied inventory relationships only. No invented links or live status.
(()=>{
const NS='http://www.w3.org/2000/svg';
const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
const svg=(tag,attrs)=>{const n=document.createElementNS(NS,tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));return n;};
function group(type){if(type==='vpcs')return 0;if(type==='subnets'||type==='route_tables')return 1;if(type==='instances')return 2;if(type==='volumes'||type==='security_groups')return 3;return 4;}
const headings=['NETWORK','SUBNET / ROUTE','COMPUTE','STORAGE / SECURITY','OTHER / UNRESOLVED'];
const colors=['#86b8d3','#a5bdc8','#89bcb2','#cab997','#b4a4ce'];
function topology(parent,graph){
 if(!graph.nodes.length)return;
 const section=el('section',undefined,'topology-panel');section.append(el('h3','Imported infrastructure map'),el('p','Schematic · reported relationships only. Select a node to inspect its links.','muted'));
 const nodes=graph.nodes.slice(0,45),byID=new Map(nodes.map(n=>[n.id,n]));const groups=Array.from({length:5},()=>[]);for(const n of nodes)groups[group(n.type)].push(n);
 const edges=graph.edges.filter(e=>byID.has(e.source)&&byID.has(e.target)).slice(0,100);const height=Math.max(190,Math.max(...groups.map(g=>g.length))*58+60), width=950,positions=new Map();
 const graphic=svg('svg',{viewBox:`0 0 ${width} ${height}`,width,height,role:'img','aria-label':'Imported relationship diagram. Use the resource selector below for details.'});
 for(let j=0;j<groups.length;j++){const x=15+j*187;graphic.append(svg('rect',{x,y:8,width:170,height:height-16,rx:8,fill:'#14212b',stroke:'#354653'}));const head=svg('text',{x:x+10,y:29,fill:'#9eb3c1','font-size':10,'font-weight':600});head.textContent=headings[j];graphic.append(head);for(const [i,n] of groups[j].entries())positions.set(n.id,{x:x+12,y:47+i*58,color:colors[j]});}
 const paths=[];for(const e of edges){const a=positions.get(e.source),b=positions.get(e.target),ax=a.x+72,ay=a.y+19,bx=b.x+72,by=b.y+19;const path=svg('path',{d:`M ${ax} ${ay} C ${(ax+bx)/2} ${ay} ${(ax+bx)/2} ${by} ${bx} ${by}`,fill:'none',stroke:'#7892a0','stroke-opacity':.42,'stroke-width':1.3});graphic.append(path);paths.push({path,e});}
 const shapes=new Map();for(const n of nodes){const p=positions.get(n.id),g=svg('g',{'data-node':n.id});const box=svg('rect',{x:p.x,y:p.y,width:146,height:39,rx:5,fill:'#22313d',stroke:p.color,'stroke-opacity':.6});if(!n.observed)box.setAttribute('stroke-dasharray','4 3');g.append(box);const h=svg('text',{x:p.x+8,y:p.y+14,fill:p.color,'font-size':10});h.textContent=n.type.replaceAll('_',' ').slice(0,22);const t=svg('text',{x:p.x+8,y:p.y+29,fill:'#dce5eb','font-size':11});t.textContent=n.id.length>20?n.id.slice(0,17)+'…':n.id;const title=svg('title',{});title.textContent=n.id;g.append(h,t,title);graphic.append(g);shapes.set(n.id,box);g.addEventListener('click',()=>{select.value=n.id;update();});}
 const canvas=el('div',undefined,'topology-scroll');canvas.append(graphic);section.append(canvas);const label=el('label','Inspect resource');const select=el('select');select.add(new Option('Select resource',''));for(const n of nodes)select.add(new Option(`${n.type} · ${n.id}`,n.id));label.append(select);const details=el('div',undefined,'topology-details');section.append(label,details);
 function update(){const id=select.value;const n=byID.get(id);for(const [key,box] of shapes){box.setAttribute('stroke-opacity',key===id?1:.6);box.setAttribute('stroke-width',key===id?2:1);}for(const {path,e} of paths){const on=e.source===id||e.target===id;path.setAttribute('stroke-opacity',id?(on?1:.15):.42);path.setAttribute('stroke-width',on?2.5:1.3);path.setAttribute('stroke',on?'#a8ddd6':'#7892a0');}details.replaceChildren();if(!n){details.append(el('p','Select a node to review the supplied associations.','muted'));return;}details.append(el('strong',n.id),el('p',n.observed?'Observed in import':'Unresolved reference; no matching resource record in import.','muted'));const related=graph.edges.filter(e=>e.source===id||e.target===id);for(const e of related.slice(0,30))details.append(el('p',`${e.source} → ${e.target} · ${e.relationship}`));if(!related.length)details.append(el('p','No reported relationship in this import.'));if(related.length>30)details.append(el('p',`${related.length-30} additional links omitted from detail.`));}
 select.onchange=update;update();section.append(el('p',`Displaying ${nodes.length}/${graph.nodes.length} nodes and ${edges.length}/${graph.edges.length} supplied links. Map may be partial.`, 'muted'));parent.append(section);
}
globalThis.renderInventoryTopology=topology;
})();
