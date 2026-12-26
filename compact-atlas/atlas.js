'use strict';
const $=id=>document.getElementById(id);
const canvas=$('pcb'),ctx=canvas.getContext('2d');
const entries=Object.entries;
let board=boards.Power, selected='U501', rear=true, net='', filter='all', labels=true;
let zoom=1, pan=[0,0], factor=1, left=0, topEdge=0, hits=[], drag=null;
const url='../manufacturing/pcba/HOLD/';
const paths=[
 ['Reservoir & brake','R580 connects HV_LOCAL to C502.1. Keep both Kelvin lands on R580 isolated. J7823 and J7824 leave for external brake elements.','Power.D503 R580 C502 J7825 J7827 Q7801 J7823 J7824'],
 ['Force & return','Q561 and Q562 use a common source. L501 spans J562 to J551. The return from J554 goes through K90011 before J104.2 on TEE_N.','Control.J560 Q561 Q562 R501 J562 Power.J551 Q502 Q503 D503 D504 J553 J554'],
 ['Current feedback','R501.2 and .3 correspond to CSB1 and CSA1. The R502 and R8400 shunts are external. Probe access and heating remain open.','Control.R501 J566 J567 Power.J580 J579 U501 Control.U8210 TP1202 TP1203 U505 TP8401 TP8402 U8401'],
 ['PWM inhibit','JP602 must stay open between PWM_DRV and EN_PWM. Four open threshold positions hold current protection unqualified.','Control.JP602 J673 Power.J573 U501 Control.R535 R546 R8405 R8408'],
 ['Head cut A','U3109.4 and U3110.4 stop at open links. The terminal side of each link has a pull-down. J3111.2 and .3 lead to Guardian U90040 and U90041.','Supervisor.U3101 U3106 U3107 U3108 R2627 U3109 R3120 R3130 U3110 R3121 R3131 J3111'],
 ['Head cut B','J3112.2 and .3 continue to I1 Guardian U90058 and U90059. No output link may be bridged. Both lanes depend on shared logic and external proof.','Supervisor.U3201 U3206 U3207 U3208 R2628 U3209 R3220 R3230 U3210 R3221 R3231 J3112'],
 ['Clock sidecar','Repeat J1801 to J1802 for each of three stations. At the far end terminate only the A/B pair. Isolate the 5 V and return contacts.','Supervisor.J2205 ClockHead.J3804 X3801 U3805 U3801 R3801 J3801 Control.J1801 U1801 U1802 J1802 Tail.J1806 R1803'],
 ['CAN & coded tail','Use only the two CAN end terminations. Reconcile B0236 and B0240 forward labels before approving either safety loop.','Supervisor.U2201 R1201 J2209 Control.J7403 J7402 U707 Tail.J1301 R1301 J1302 R1302 J1303 R1303'],
 ['Meter domains','J2120 to J2122 use negative then positive sense taps. Verify BUS_RET separation from HEAD_RET across both isolators.','Supervisor.J2104 J2120 U2120 J2121 U2121 J2122 U2122 U2103 U2101 U2102'],
 ['Auxiliary isolation','Rear input pair J9001 and J9002, output J9004 and J9003. R2504 must remain open. AUX_R and BUS_RET are distinct.','Carrier.J9001 J9002 R2504 U2501 J9004 J9003']
];
const escapeText=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const format=n=>Number(n.toFixed(4));
const button=(s,fn,cls='')=>{const b=document.createElement('button');b.innerHTML=s;b.onclick=fn;b.className=cls;return b};
const norm=s=>s.toLowerCase().replace(/^\//,'');
const mode=()=>$('layer').value;
function refresh(){
 $('boards').replaceChildren();
 for(const [name,b] of entries(boards)){
  const btn=button(name+' <small>'+b.rev+' ×'+b.qty+'</small>',()=>{select(name,'');$('search').value='';setFilter('all');$('paths').value='';$('path').hidden=true});
  btn.setAttribute('aria-pressed',board===b);$('boards').append(btn)
 }
 $('layer').replaceChildren(new Option('Assembly',''),...board.layers.map(l=>new Option(l,l)));
 $('refs').innerHTML='<a href="'+url+board.name+'/Schematic.pdf" target="_blank">Schematic</a><a href="'+url+board.name+'/Drawing.pdf" target="_blank">Prints</a><a href="'+url+board.name+'/Assembly.csv">BOM</a>';
}
function select(name,r,wire=''){
 board=boards[name];selected=r;net=wire;
 rear=!!r&&board.items[r].side==='bottom'; refresh(); reset(); info(); results();
}
function info(){
 const pane=$('detail'),p=board.items[selected];
 pane.innerHTML='<div class="kicker">'+board.name+' &nbsp; / &nbsp; '+board.rev+'</div>';
 if(!p){
  pane.innerHTML+='<h2>Board overview</h2><p>'+board.width+' × '+board.height+' mm · '+board.layers.length+' copper layers</p><p>'+Object.keys(board.items).length+' sites · '+board.vias.length+' vias</p><h3>Keep open</h3>';
  const open=entries(board.items).filter(([r,a])=>a.status==='DNP');
  for(const [ref] of open)pane.append(button(ref,()=>select(board.name,ref),'chip'));
  if(!open.length)pane.append('No omitted footprints on this board.');
  pane.insertAdjacentHTML('beforeend','<h3>Drawing limits</h3><p>Pad and track locator with stored fills. Compare the X2 plots for exact contours and identified custom pads. A shared net label across boards does not establish a wire.</p>');
  return;
 }
 pane.innerHTML+='<h2>'+selected+' <span class="badge '+p.status+'">'+p.op+'</span></h2><strong>'+escapeText(p.value)+'</strong><p>'+escapeText(p.role)+'</p><code>'+escapeText(p.fp)+'</code>';
 if(p.status==='DNP')pane.insertAdjacentHTML('beforeend','<p class="warn">Keep both lands open. No part, paste, bridge or fixture bypass.</p>');
 if(p.status==='FIT')pane.insertAdjacentHTML('beforeend','<p>Candidate &nbsp; <b>'+escapeText(p.mpn||'Unspecified')+'</b></p>');
 pane.insertAdjacentHTML('beforeend','<p>'+p.side+' · '+p.rot+'° · u '+p.u+' / v '+p.v+' mm</p>');
 pane.append(button('Locate',()=>{zoom=3.4;pan=[0,0];paint();pan=[(board.width/2-p.u)*factor*(rear?-1:1),(board.height/2-p.v)*factor];paint()},'chip'));
 if(net)pane.append(button('Clear net',()=>{net='';info();paint()},'chip'));
 if(p.ports)pane.insertAdjacentHTML('beforeend','<h3>I1 boundary</h3>'+p.ports.map(x=>'<p>'+escapeText(x)+'</p>').join(''));
 if(net){
  pane.insertAdjacentHTML('beforeend','<h3>Net · '+escapeText(net)+'</h3>');
  const traces=board.tracks.filter(t=>t[0]===net);
  const length=traces.reduce((s,t)=>s+Math.hypot(t[2]-t[4],t[3]-t[5]),0);
  pane.insertAdjacentHTML('beforeend','<p>'+format(length)+' mm summed segments · '+board.vias.filter(v=>v[0]===net).length+' vias</p>');
  for(const l of new Set(traces.map(t=>t[1]))){pane.append(button(l,()=>{$('layer').value=l;rear=false;reset()},'chip'))}
  pane.insertAdjacentHTML('beforeend','<h3>Matching labels</h3><p>Board-local nets. Verify every external span.</p>');
  for(const [n,b] of entries(boards)){
   const links=entries(b.items).filter(([ref,item])=>item.pads.some(pin=>norm(pin[1])===norm(net)));
   if(links.length){
    pane.insertAdjacentHTML('beforeend','<p><b>'+n+'</b></p>');
    for(const [ref,g] of links)pane.append(button(ref,()=>select(n,ref,g.pads.find(pin=>norm(pin[1])===norm(net))[1]),'chip'))
   }
  }
 }
 pane.insertAdjacentHTML('beforeend','<h3>Pad · net · function</h3>');
 const unique=new Map(p.pads.filter(a=>a[0]).map(a=>[a[0],a]));
 for(const [pin,a] of unique){
  const b=button('<b>'+pin+'</b><span>'+escapeText(a[1])+'</span><small>'+escapeText(a[9])+'</small>',()=>{net=a[1]===net?'':a[1];info();paint()},'row');
  b.title=a[1]+' · u '+a[2]+' / v '+a[3];b.setAttribute('aria-pressed',net===a[1]);pane.append(b)
 }
 $('detail').parentElement.scrollTop=0;
}
function results(){
 let q=norm($('search').value.trim()),candidates=[];
 for(const [name,b] of entries(boards)){
  if(!q&&filter!=='dnp'&&b!==board)continue;
  for(const [ref,g] of entries(b.items)){
   if(filter!=='all'&&g.status.toLowerCase()!==filter)continue;
   const pin=q&&g.pads.find(a=>norm(a[1])===q), match=norm(ref)===q;
   if(!match&&!pin&&![ref,g.value,g.mpn,g.role,g.fp,...g.pads.map(a=>a[1])].some(s=>norm(s).includes(q)))continue;
   candidates.push({name,ref,g,pin,score:match?0:pin?1:2})
  }
 }
 $('count').textContent=candidates.length+' sites · '+((!q&&filter!=='dnp')?board.name:'all boards');
 $('results').replaceChildren();
 for(const {name,ref,g,pin} of candidates.sort((a,b)=>a.score-b.score)){
  const detail=(q||filter==='dnp'?name+' / ':'')+g.value;
  const b=button('<strong>'+ref+'</strong><span>'+escapeText(detail)+'</span><small>'+(g.side==='top'?'F':'B')+'</small>',()=>select(name,ref,pin?pin[1]:''));
  b.title=detail;b.setAttribute('aria-pressed',selected===ref&&board.name===name);$('results').append(b)
 }
}
function setFilter(f){
 filter=f;
 for(const a of $('switch').children)a.setAttribute('aria-pressed',a.dataset.mode===f);
 results()
}
function paint(){
 const w=canvas.clientWidth,h=canvas.clientHeight,dpr=window.devicePixelRatio||1;
 canvas.width=w*dpr;canvas.height=h*dpr;
 ctx.scale(dpr,dpr);
 const layer=mode(),ly=layer||(rear?'B.Cu':'F.Cu'),face=ly[0],depth=1+board.layers.indexOf(ly);
 const bw=board.width,bh=board.height;
 factor=zoom*Math.min((w-40)/bw,(h-85)/bh);
 left=(w-bw*factor)/2+pan[0];topEdge=(h-bh*factor)/2+pan[1];
 ctx.save();ctx.translate(left+(rear?bw*factor:0),topEdge);ctx.scale(factor*(rear?-1:1),factor);
 ctx.lineJoin='round';ctx.lineCap='round';
 ctx.beginPath();ctx.rect(0,0,bw,bh);ctx.fillStyle='#123747';ctx.fill();
 ctx.strokeStyle='#6498a5';ctx.lineWidth=.14;ctx.stroke();ctx.clip();
 function shade(n,normal){return !net?normal:n===net?'#37efd0':'#244452'}
 for(const [n,l,polys] of board.zones)if(l===ly){
  ctx.beginPath();for(const poly of polys){poly.forEach(([u,v],i)=>i?ctx.lineTo(u,v):ctx.moveTo(u,v));ctx.closePath()}
  ctx.fillStyle=shade(n,layer?'#336f77':'#215563');ctx.globalAlpha=net===n?.76:.96;ctx.fill('evenodd');ctx.globalAlpha=1;
 }
 for(const [n,l,x,y,u,v,thickness] of board.tracks)if(l===ly){
  ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(u,v);ctx.lineWidth=thickness;
  ctx.strokeStyle=shade(n,layer?'#73b2b7':'#407884');ctx.stroke()
 }
 const circle=(x,y,r,c)=>{ctx.fillStyle=c;ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fill()};
 for(const [n,x,y,d,h,a,b] of board.vias)if(depth>=a&&depth<=b){circle(x,y,d/2,shade(n,a===1&&b===board.layers.length?'#658586':'#649bd3'));circle(x,y,h/2,'#0b2235')}
 hits=[];let names=[];
 for(const [ref,g] of entries(board.items)){
  const chosen=ref===selected,excluded=g.status==='DNP';
  const pads=g.pads.filter(p=>p[8].includes(face)||p[7]);
  if(!pads.length)continue;
  let x1=Infinity,y1=Infinity,x2=-Infinity,y2=-Infinity;
  for(const [pin,n,x,y,a,b,r,h] of pads){
   x1=Math.min(x1,x-a/2);y1=Math.min(y1,y-b/2);x2=Math.max(x2,x+a/2);y2=Math.max(y2,y+b/2);
   ctx.beginPath();ctx.roundRect(x-a/2,y-b/2,a,b,r);
   ctx.fillStyle=excluded?'#ff7567':pin==='1'&&!net?'#ff9839':chosen&&!net?'#49e5be':net===n&&net?'#6affca':net?'#657d82':'#edd298';ctx.fill();
   if(h)circle(x,y,h/2,'#0a1e33');
   hits.push({ref,x,y,a,b,n});
  }
  if(excluded||chosen||(!layer&&(g.side==='bottom')===rear)){
   ctx.beginPath();ctx.roundRect(x1-.17,y1-.17,x2-x1+.34,y2-y1+.34,.23);
   ctx.strokeStyle=excluded?'#ff7567':chosen?'#7affdd':'#6b9eaa';
   ctx.lineWidth=(chosen||excluded)?Math.max(.12,2/factor):.048;ctx.stroke();
   if(excluded){ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke()}
   hits.push({ref,x:(x1+x2)/2,y:(y1+y2)/2,a:x2-x1,b:y2-y1,n:''});
   names.push({ref,x:(x1+x2)/2,y:(y1+y2)/2,chosen,excluded,priority:chosen?0:excluded?1:ref.match(/^[UQJDX]/)?2:3})
  }
 }
 ctx.restore();
 const seen=[];
 names.sort((a,b)=>a.priority-b.priority);
 for(const {ref,x,y,excluded,chosen} of names){
  if(!chosen&&!excluded&&(!labels||net))continue;
  const u=left+(rear?bw-x:x)*factor,v=topEdge+y*factor;
  const size=chosen?14:excluded?12:Math.min(15,Math.max(10,factor*.72));
  ctx.font='600 '+size+'px system-ui';const a=ctx.measureText(ref).width+5,b=size+4;
  if(!chosen&&seen.some(o=>Math.abs(o.u-u)<(o.a+a)/2+1&&Math.abs(o.v-v)<(o.b+b)/2+1))continue;
  seen.push({u,v,a,b});ctx.fillStyle=chosen?'#7bffdb':excluded?'#a83629':'#0b2235ef';ctx.fillRect(u-a/2,v-b/2,a,b);
  ctx.fillStyle=chosen?'#112438':'#ffffff';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(ref,u,v)
 }
 $('legend').textContent=board.name+' · '+(rear?'REAR / MIRRORED':layer?'FRONT PROJECTION':'FRONT')+' · '+ly+' · '+bw+' × '+bh+' mm';
 $('scale').textContent=Math.round(zoom*100)+'%'+(net?' · '+net:'');
 for(const id of ['front','back'])$(id).setAttribute('aria-pressed',!layer&&(id==='back')===rear)
}
function reset(){zoom=1;pan=[0,0];paint()}
function magnify(ratio,x=canvas.clientWidth/2,y=canvas.clientHeight/2){
 const z=Math.max(1,Math.min(20,zoom*ratio)),d=z/zoom;
 pan=[x-canvas.clientWidth/2,y-canvas.clientHeight/2].map((v,i)=>z===1?0:v*(1-d)+pan[i]*d);
 zoom=z;paint()
}
canvas.addEventListener('wheel',e=>{e.preventDefault();magnify(Math.exp(-e.deltaY/650),e.offsetX,e.offsetY)},{passive:false});
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);drag={x:e.offsetX,y:e.offsetY,p:[...pan]}};
canvas.onpointermove=e=>{
 const u=(e.offsetX-left)/factor,v=(e.offsetY-topEdge)/factor;
 if(drag){pan=[drag.p[0]+e.offsetX-drag.x,drag.p[1]+e.offsetY-drag.y];paint()}
 if(u>=0&&u<=board.width&&v>=0&&v<=board.height)$('scale').textContent='u '+(rear?board.width-u:u).toFixed(2)+'   v '+v.toFixed(2)+' mm'+(net?' · '+net:'');
};
canvas.onpointercancel=()=>drag=null;
canvas.onpointerup=e=>{
 if(!drag)return;const moved=Math.hypot(drag.x-e.offsetX,drag.y-e.offsetY);drag=null;
 if(moved>4)return;
 const x=(e.offsetX-left)/factor,u=rear?board.width-x:x,v=(e.offsetY-topEdge)/factor;
 const point=hits.filter(p=>Math.abs(p.x-u)<=p.a/2+.10&&Math.abs(p.y-v)<=p.b/2+.10).sort((a,b)=>a.a*a.b-b.a*b.b)[0];
 selected=point?.ref||'';net=point?.n||'';paint();info();results()
};
$('search').oninput=results;
$('search').onkeydown=e=>{if(e.key==='Enter')$('results').firstChild?.click()};
for(const a of $('switch').children)a.onclick=()=>setFilter(a.dataset.mode);
for(const id of ['front','back'])$(id).onclick=()=>{rear=id==='back';$('layer').value='';reset()};
$('layer').onchange=()=>{rear=false;reset()};
$('labels').onclick=()=>{$('labels').setAttribute('aria-pressed',labels=!labels);paint()};
$('home').onclick=reset;$('in').onclick=()=>magnify(1.5);$('out').onclick=()=>magnify(1/1.5);
paths.forEach(([name],i)=>$('paths').add(new Option(name,String(i))));
$('paths').onchange=()=>{
 const id=$('paths').value;
 $('path').hidden=id==='';
 if(id==='')return;
 const [,note,list]=paths[id];$('path').replaceChildren(document.createTextNode(note+' '));
 let n='';
 for(const label of list.split(' ')){
  if(label.includes('.'))n=label.split('.')[0];
  const name=n,ref=label.split('.').pop();
  $('path').append(button(label,()=>select(name,ref)))
 }
 $('path').querySelector('button').click()
};
refresh();setFilter('all');info();new ResizeObserver(paint).observe(canvas);
