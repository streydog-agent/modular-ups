'use strict';
const byId = id => document.getElementById(id);
const canvas = byId('model');
const stage = byId('stage');
const angle = byId('angle');
const {cos, sin, PI, hypot} = Math;
const clamp = (x, low, high) => Math.max(low, Math.min(high, x));
const dot = (a,b) => a[0]*b[0] + a[1]*b[1] + a[2]*b[2];
const add = (a,b,k=1) => a.map((x,i) => x + k*b[i]);
const icons = {
  'Full kit': 'M3 8V4h4m10 0h4v4M3 16v4h4m10 0h4v-4M7 9h10v6H7Z',
  Stations: 'M2 6h5v13H2zM9.5 6h5v13h-5zM17 6h5v13h-5zM4 3h1m6 0h2m6 0h1',
  Inverter: 'M2 5h20v14H2zM5 12c5-12 9 12 14 0',
  Clamps: 'M8 3v6h8V3M6 3h4m4 0h4M8 9l8 12m0-12L8 21',
  'Lower shell': 'M2 8l10-5 10 5v8l-10 5-10-5zM2 8l10 5 10-5M12 13v8',
  'Lead tray': 'M2 11l10-6 10 6-10 6zM2 11v4l10 6 10-6v-4M12 17v4',
  'Clamp pair': 'M8 3v6h8V3M6 3h4m4 0h4M8 9l8 12m0-12L8 21',
  'Lid': 'M2 10l10-6 10 6-10 6zM2 10v3l10 6 10-6v-3',
  'Front edge': 'M2 7h20v10H2zM2 11h20M6 14h1m10 0h1'
};
const configs = {
  Module: {eye:[1,-.52,.82], focus:[], note:'S01 · Control above Power'},
  Deployed: {eye:[-.5,-1,1.35], focus:['Full kit','Inverter','Stations','Clamps'],
             note:'Gray posts are test fixtures. Batteries are external.'},
  Split: {eye:[-.06,-.73,1.38], focus:['Full kit','Lower shell','Lead tray'],
          note:'The lead tray sits beside the lower shell.'},
  Packed: {eye:[.22,-.9,1.35], focus:['Full kit','Lead tray','Clamp pair'],
           note:'The tray is seated with the lid removed.'},
  Closed: {eye:[.66,-1,.74], focus:['Full kit','Lid','Front edge'],
           note:'The lid covers the seated tray.'}
};
const focusNotes = {
  Inverter:'Factory GFCI outlets · face dimensions unverified',
  Stations:'Three stations · select Module to see inside S01.',
  Clamps:'Gray test posts · one inline fuse on each red lead.',
  'Clamp pair':'S02 · protective covers and positive lead fuse',
  'Lower shell':'Three stations, inverter and dock beneath the lifting tapes.'
};
const query = new URLSearchParams(location.search);
const initial = Object.keys(configs).find(k=>k.toLowerCase()===query.get('view')) || '/* DEFAULT */';
let mode=initial, focus='Full kit', yaw=0, pitch=0, zoom=1, panMode=false;
let center=[0,0,0], width, height, right, up, eye, layouts={}, pending=false;
let gl, uniforms, program, autoFit=true, settling=0;
const pointers = new Map();
const assets = {kit:'/* KIT */', module:'/* MODULE */'};
const loading = {};
async function scene(source) {
  let input;
  if (source.startsWith('data:')) {
    const binary=atob(source.slice(source.indexOf(',')+1));
    const data=new Uint8Array(binary.length);
    for (let i=0; i<data.length; i++) data[i]=binary.charCodeAt(i);
    input=new Blob([data]);
  } else {
    const response=await fetch(source);
    if (!response.ok) throw Error('Failed to load geometry');
    input=await response.blob();
  }
  const stream = input.stream().pipeThrough(new DecompressionStream('gzip'));
  const buffer = await new Response(stream).arrayBuffer();
  const length = new DataView(buffer).getUint32(0,true);
  const [views, shapes] = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,4,length)));
  let start = 4+length;
  function upload(target, count, index, type) {
    gl.bindBuffer(target,gl.createBuffer());
    gl.bufferData(target, new Uint8Array(buffer,start,count), gl.STATIC_DRAW);
    if (index !== null) {
      gl.enableVertexAttribArray(index);
      gl.vertexAttribPointer(index,3,type,index===1,0,0);
    }
    start += count;
  }
  function buffers(n,m) {
    if (!m) return null;
    const vao = gl.createVertexArray();
    gl.bindVertexArray(vao);
    upload(gl.ARRAY_BUFFER,6*n,0,gl.UNSIGNED_SHORT);
    upload(gl.ARRAY_BUFFER,3*n,1,gl.UNSIGNED_BYTE);
    upload(gl.ELEMENT_ARRAY_BUFFER,(n>65535 ? 12 : 6)*m,null);
    return {vao,count:3*m,type:n>65535 ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT};
  }
  const geometry = {};
  for (const [key,[n,m,origin,hull,n2,m2]] of Object.entries(shapes)) {
    geometry[key] = {origin,hull,still:buffers(n,m),moving:buffers(n2,m2)};
  }
  if (start !== buffer.byteLength) throw Error('Incomplete display geometry');
  for (const [name,rows] of Object.entries(views)) {
    views[name] = rows.map(([label,key,pose,layer]) => {
      const shape=geometry[key], offset=pose.slice(0,3), basis=pose.slice(3);
      const world = v => offset.map((x,i) => x+basis[i]*v[0]+basis[i+3]*v[1]+basis[i+6]*v[2]);
      const points=[];
      for (let i=0; i<shape.hull.length; i+=3) points.push(world(shape.hull.slice(i,i+3)));
      return {...shape,label,key,layer,points,basis,offset:world(shape.origin)};
    });
  }
  return views;
}

function setupGL() {
  gl = canvas.getContext('webgl2',{alpha:true,antialias:window.devicePixelRatio<1.7});
  if (!gl) throw Error('WebGL 2 unavailable');
  program = gl.createProgram();
  function shader(type,source) {
    const handle = gl.createShader(type);
    gl.shaderSource(handle,source);
    gl.compileShader(handle);
    if (!gl.getShaderParameter(handle,gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(handle));
    gl.attachShader(program,handle);
  }
  shader(gl.VERTEX_SHADER,`#version 300 es
    layout(location=0) in vec3 coords;
    layout(location=1) in vec3 color;
    uniform mat3 basis, view;
    uniform vec3 offset, center;
    out vec3 world, base;
    void main() {
      world = basis * (coords/64.) + offset;
      base = color;
      gl_Position = vec4(view * (world-center), 1.);
    }`);
  shader(gl.FRAGMENT_SHADER,`#version 300 es
    precision highp float;
    uniform vec3 eye;
    in vec3 world, base;
    out vec4 pixel;
    void main() {
      vec3 n = normalize(cross(dFdx(world),dFdy(world)));
      vec3 key = normalize(vec3(-.5,-.66,1.));
      vec3 fill = normalize(vec3(.6,-.28,.8));
      vec3 rim = normalize(vec3(.32,.92,.7));
      float kd = max(0.,dot(n,key));
      float light = .57+.35*kd+.17*max(0.,dot(n,fill))+.12*max(0.,dot(n,rim))+.05*n.z;
      float spec = pow(max(0.,dot(normalize(key+eye),n)),22.);
      float edge = pow(1.-max(0.,dot(n,eye)),4.);
      vec3 col = base*light + vec3(.9,.96,1.)*(.105*spec+.09*edge+.024);
      pixel = vec4(col,1.);
    }`);
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program,gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  uniforms=Object.fromEntries(['basis','view','offset','center','eye'].map(
    name => [name,gl.getUniformLocation(program,name)]));
  gl.enable(gl.DEPTH_TEST);
  gl.enable(gl.CULL_FACE);
  gl.clearColor(0,0,0,0);
}

function axes() {
  right=[cos(yaw),sin(yaw),0];
  up=[-sin(yaw)*sin(pitch),cos(yaw)*sin(pitch),cos(pitch)];
  eye=[sin(yaw)*cos(pitch),-cos(yaw)*cos(pitch),sin(pitch)];
}

function paint() {
  pending=false;
  if (!layouts[mode]) return;
  axes();
  gl.viewport(0,0,canvas.width,canvas.height);
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  gl.uniformMatrix3fv(uniforms.view,false,right.flatMap((x,i) =>
    [2*zoom*x/width,2*zoom*up[i]/height,-eye[i]/3600]));
  gl.uniform3fv(uniforms.center,center);
  gl.uniform3fv(uniforms.eye,eye);
  for (const item of layouts[mode]) {
    if (!visible(item)) continue;
    const mesh=settling ? item.moving : item.still;
    if (!mesh) continue;
    gl.bindVertexArray(mesh.vao);
    gl.uniformMatrix3fv(uniforms.basis,false,item.basis);
    gl.uniform3fv(uniforms.offset,item.offset);
    gl.drawElements(gl.TRIANGLES,mesh.count,mesh.type,0);
  }
  const unit = 10**Math.floor(Math.log10(72/zoom));
  const span = [5,2,1].find(k => k*unit*zoom<=72)*unit;
  byId('scale').textContent = span+' mm';
  byId('scale').style.width = (span*zoom)+'px';
  const compass=[0,1,2].sort((a,b)=>eye[a]-eye[b]).map(i=>{
    const x=right[i]*25, y=-up[i]*25;
    if (hypot(x,y)<6) return '';
    const tint=['#bc4a40','#237865','#306d9f'][i];
    return `<path d="M0 0L${x} ${y}" stroke="${tint}" stroke-width="2" />
      <text x="${x*1.4}" y="${y*1.4+4}" fill="${tint}" text-anchor="middle" font-size="12" font-weight="600">${'XYZ'[i]}</text>`;
  }).join('');
  byId('compass').innerHTML=compass+'<circle r="3" fill="#435766"/>';
}

function redraw() {
  if (!pending) requestAnimationFrame(paint);
  pending=true;
}

function moving() {
  clearTimeout(settling);
  settling=setTimeout(()=>{
    settling=0;
    redraw();
  },160);
}

const insideLayers = ['Power','Control','Wiring','Connectors','Devices'];
const inspections = {
  Inside: {layers:insideLayers, note:'Upper Control board · Lower Power board'},
  Assembled: {layers:[...insideLayers,'Housing'], note:'Plug seated · Dock and leads omitted'},
  'Power PCB': {layers:['Power'], eye:[.13,-.5,1.35], note:'Lower board · Power conversion'},
  'Control PCB': {layers:['Control'], eye:[-.06,-.28,1.45], note:'Upper board · Control and timing'},
  'Battery plug': {layers:['Connectors','Wiring'], target:['Battery','Plug'],
    eye:[-.25,-1,.82], note:'JBAT1 and JBAT2 · Power and sense'},
  'Rail A': {layers:['Connectors','Wiring'], target:['A rail'],
    eye:[-1,-.4,.33], note:'Inverter side · JA9105 and J1801'},
  'Rail B': {layers:['Connectors','Wiring'], target:['B rail'],
    eye:[1,.4,.33], note:'Next station · JB9105 and J1802'},
  'Fuse holders': {layers:['Connectors','Wiring'], target:['Fuses'],
    eye:[-.72,-1,.74], note:'FH501 and FH1101 · Internal leads'},
  'Full harness': {layers:['Wiring'], note:'Installed harness · 635 solids'},
  'Board links': {layers:['Wiring','Power','Control'], target:['Board links'],
    eye:[-1,-.22,.3], note:'31 links · Power to Control'},
  'Power leads': {layers:['Wiring','Connectors'], target:['Power leads','A rail','B rail','Fuses','Battery','Plug'],
    eye:[.3,-.64,1], note:'Battery leads, P1, P2 and fused branches'}
};
let layers=new Set(insideLayers), wireSelection=null;
const layerButtons=Array.from(byId('layers').children);
const detail=byId('detail');
const primaryViews=[byId('inside'),byId('power'),byId('control')];

function visible(item) {
  if (mode!=='Module') return true;
  if (!layers.has(item.layer)) return false;
  if (item.layer==='Wiring' && wireSelection) return item.label===wireSelection;
  return true;
}

function updateModule() {
  const housed=layers.has('Housing');
  byId('housing').setAttribute('aria-pressed',housed);
  byId('housing').querySelector('span').textContent=housed ? 'Hide housing' : 'Show housing';
  for (const button of layerButtons) button.setAttribute('aria-pressed',layers.has(button.textContent));
  for (const button of primaryViews) button.setAttribute('aria-pressed',button.textContent===focus);
  detail.value=focus;
  if (!detail.value) detail.value='';
  detail.parentNode.classList.toggle('selected',!!detail.value);
  byId('description').textContent=inspections[focus]?.note || (wireSelection ? wireSelection+' only · Custom layers' : 'Custom layers');
  byId('empty').hidden=layers.size>0;
}

function inspect(name) {
  focus=name;
  layers=new Set(inspections[name].layers);
  wireSelection=['Board links','Power leads'].includes(name) ? name : null;
  updateModule();
  preset('iso');
}

function toggleLayer(name) {
  if (layers.has(name)) layers.delete(name);
  else layers.add(name);
  if (name==='Wiring') wireSelection=null;
  focus=!wireSelection && insideLayers.every(k=>layers.has(k)) ? (layers.has('Housing') ? 'Assembled' : 'Inside') : 'Custom';
  updateModule();
  if (autoFit && layers.size) frame();
  else redraw();
}

function region(item) {
  if (mode==='Module') {
    const target=inspections[focus]?.target;
    return visible(item) && (!target || target.includes(item.label));
  }
  switch(focus) {
    case 'Stations': return item.layer==='Stations';
    case 'Clamps': return item.layer==='Fixture' || /^(Open|HeelDeployed)[PN]$/.test(item.key);
    case 'Inverter': return item.key==='LoadOEM';
    case 'Lead tray': return ['Leads','Tray'].includes(item.layer);
    case 'Lower shell': return item.layer==='Base';
    case 'Clamp pair': return /^S02_(Jaw|Heel)/.test(item.label);
    case 'Lid': return item.layer==='Lid';
    default: return true;
  }
}

function frame() {
  if (!layouts[mode]) return;
  autoFit=true;
  axes();
  let l=Infinity, r=-Infinity, t=-Infinity, b=Infinity, far=Infinity, near=-Infinity;
  const items=layouts[mode].filter(region);
  if (!items.length) return redraw();
  for (const item of items) {
    for (const point of item.points) {
      const x=dot(right,point), y=dot(up,point), z=dot(eye,point);
      l=Math.min(l,x); r=Math.max(r,x);
      b=Math.min(b,y); t=Math.max(t,y);
      far=Math.min(far,z); near=Math.max(near,z);
    }
  }
  center=right.map((x,i)=>(x*(l+r)+up[i]*(t+b)+eye[i]*(far+near))/2);
  const vertical = byId('tools').offsetHeight > byId('tools').offsetWidth;
  const padX=vertical ? Math.min(174,width*.23) : 26;
  const padY=vertical ? Math.min(94,height*.28) : Math.min(150,height*(mode==='Module' ? .42 : .35));
  zoom = Math.min((width-padX)/(r-l),(height-padY)/(t-b));
  redraw();
}

function preset(name) {
  const presets = {top:[0,PI/2],front:[0,0],under:[0,-PI/2],left:[-PI/2,0],
                   right:[PI/2,0],back:[PI,0]};
  if (name==='iso') {
    const [x,y,z]=inspections[focus]?.eye || configs[mode].eye;
    yaw=Math.atan2(x,-y);
    pitch=Math.atan2(z,hypot(x,y));
    if (height>width*1.13 && ['Deployed','Split'].includes(mode)) {
      yaw=mode==='Deployed' ? 1.12 : 1.5;
      pitch=1.12;
    }
    if (mode==='Module') {
      const board=focus==='Power PCB' || focus==='Control PCB';
      if (height>width*1.1 && !inspections[focus]?.target) yaw=board ? .025 : .24;
      if (height<=width*1.1 && board) yaw=PI/2-.13;
    }
    if (focus==='Stations') { yaw=-.35; pitch=.58; }
    if (focus==='Inverter') { yaw=-1.08; pitch=.43; }
    if (focus==='Clamps') { yaw=-.24; pitch=.82; }
    if (focus==='Lead tray') { yaw=0; pitch=1.37; }
    if (focus==='Clamp pair') { yaw=height>width ? 1.48 : .14; pitch=1.36; }
    if (focus==='Lid') { yaw=0; pitch=1.41; }
    if (focus==='Front edge') { yaw=0; pitch=.08; }
  } else [yaw,pitch]=presets[name];
  angle.value=name;
  frame();
}

function selectFocus(name,reset=true) {
  focus=name;
  byId('description').textContent=focusNotes[name] || configs[mode].note;
  for (const button of byId('focus').children)
    button.setAttribute('aria-pressed',button.textContent===focus);
  if (reset) preset('iso'); else frame();
}

async function changeLayout(name, first=false) {
  mode=name;
  const single=mode==='Module';
  document.body.classList.toggle('module',single);
  byId('housing').hidden=byId('moduleTools').hidden=!single;
  byId('focus').hidden=single;
  byId('empty').hidden=true;
  setPan(false);
  if (!first && location.protocol.startsWith('http')) {
    const url=new URL(location.href);
    url.searchParams.set('view',mode.toLowerCase());
    url.searchParams.delete('housing');
    history.replaceState(null,'',url);
  }
  for (const button of byId('modes').children)
    button.setAttribute('aria-pressed',button.textContent===mode);
  const group=byId('focus');
  group.replaceChildren();
  for (const label of configs[mode].focus) {
    const button=document.createElement('button');
    button.innerHTML=`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${icons[label]}"/></svg>${label}`;
    button.onclick=()=>selectFocus(label);
    group.append(button);
  }
  byId('description').textContent=configs[mode].note;
  if (single) inspect(first && query.get('housing')==='on' ? 'Assembled' : 'Inside');
  else selectFocus('Full kit');
  size();
  if (!layouts[name]) {
    const key=single ? 'module' : 'kit';
    byId('loading').hidden=false;
    stage.setAttribute('aria-busy','true');
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    loading[key] ||= scene(assets[key]);
    Object.assign(layouts,await loading[key]);
    if (mode!==name) return;
    preset('iso');
  }
  await new Promise(requestAnimationFrame);
  if (mode===name) {
    byId('loading').hidden=true;
    stage.setAttribute('aria-busy','false');
  }
}

function size() {
  const dpr=Math.min(window.devicePixelRatio,2);
  if (width===stage.clientWidth && height===stage.clientHeight && canvas.width===Math.round(width*dpr)) return;
  width=stage.clientWidth;
  height=stage.clientHeight;
  canvas.width=Math.round(width*dpr);
  canvas.height=Math.round(height*dpr);
  if (angle.value==='iso') preset('iso'); else frame();
}

function orbit(dx,dy) {
  yaw-=dx*.009;
  pitch=clamp(pitch+dy*.009,-PI/2,PI/2);
  angle.value='free';
  moving();
  if (autoFit) frame();
  else {
    axes();
    redraw();
  }
}

function pan(dx,dy) {
  moving();
  autoFit=false;
  center=add(add(center,right,-dx/zoom),up,dy/zoom);
  redraw();
}

function magnify(factor,x=width/2,y=height/2) {
  if (!layouts[mode]) return;
  moving();
  autoFit=false;
  const next=clamp(zoom*factor,.042,55);
  const k=1/zoom-1/next;
  center=add(add(center,right,(x-width/2)*k),up,(height/2-y)*k);
  zoom=next;
  redraw();
}

function setPan(active) {
  panMode=active;
  byId('pan').setAttribute('aria-pressed',active);
  canvas.classList.toggle('pan',active);
}

function reset() {
  setPan(false);
  if (mode==='Module') inspect('Inside');
  else selectFocus('Full kit');
}

function fit() {
  if (mode==='Module') frame();
  else selectFocus('Full kit',false);
}

function touch() {
  const [a,b] = pointers.values();
  if (!b) return a;
  return {x:(a.x+b.x)/2,y:(a.y+b.y)/2,d:hypot(a.x-b.x,a.y-b.y)};
}

function controls() {
  byId('reset').onclick=reset;
  byId('fit').onclick=fit;
  byId('housing').onclick=()=>toggleLayer('Housing');
  byId('empty').onclick=()=>inspect('Inside');
  for (const button of layerButtons) button.onclick=()=>toggleLayer(button.textContent);
  for (const button of primaryViews) button.onclick=()=>inspect(button.textContent);
  detail.onchange=()=>inspect(detail.value);
  byId('pan').onclick=()=>setPan(!panMode);
  byId('plus').onclick=()=>magnify(1.32);
  byId('minus').onclick=()=>magnify(1/1.32);
  angle.onchange=()=>preset(angle.value);
  for (const button of byId('modes').children)
    button.onclick=()=>changeLayout(button.textContent).catch(failed);
  if (matchMedia('(pointer: coarse)').matches)
    byId('gesture').textContent='Drag to rotate · Pinch to zoom · Two fingers to pan';
  canvas.oncontextmenu=e=>e.preventDefault();
  canvas.onpointerdown=e=>{
    if (!layouts[mode]) return;
    canvas.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId,{x:e.offsetX,y:e.offsetY});
    canvas.classList.add('moving');
  };
  canvas.onpointermove=e=>{
    if (!pointers.has(e.pointerId)) return;
    const old=touch();
    pointers.set(e.pointerId,{x:e.offsetX,y:e.offsetY});
    const current=touch();
    const dx=current.x-old.x, dy=current.y-old.y;
    if (pointers.size>1 || e.buttons>1 || e.shiftKey || panMode) {
      if (old.d>1) magnify(current.d/old.d,old.x,old.y);
      pan(dx,dy);
    } else orbit(dx,dy);
  };
  canvas.onlostpointercapture=canvas.onpointerup=canvas.onpointercancel=e=>{
    pointers.delete(e.pointerId);
    if (!pointers.size) canvas.classList.remove('moving');
  };
  canvas.addEventListener('wheel',event=>{
    event.preventDefault();
    if (!layouts[mode]) return;
    const amount=event.deltaY*(event.deltaMode ? 16 : 1);
    magnify(Math.exp(-clamp(amount,-180,180)*(event.ctrlKey ? .01 : .0018)),event.offsetX,event.offsetY);
  },{passive:false});
  window.addEventListener('keydown',e=>{
    if (e.metaKey || e.ctrlKey || e.altKey || byId('info').open || e.target instanceof HTMLSelectElement || !layouts[mode]) return;
    const arrows={ArrowLeft:[-15,0],ArrowRight:[15,0],ArrowUp:[0,-15],ArrowDown:[0,15]};
    if (e.key in arrows) (e.shiftKey || panMode ? pan : orbit)(...arrows[e.key]);
    else if (e.key==='Home') reset();
    else if (e.key==='+' || e.key==='=') magnify(1.25);
    else if (e.key==='-') magnify(.8);
    else if (e.key.toLowerCase()==='f') fit();
    else if (e.key.toLowerCase()==='p') setPan(!panMode);
    else return;
    e.preventDefault();
  });
}

function dialog(help) {
  byId('about').hidden=help;
  byId('controls').hidden=!help;
  byId('heading').textContent=help ? 'View controls' : 'Model notes';
  byId('info').showModal();
}
byId('notes').onclick=()=>dialog(false);
byId('help').onclick=()=>dialog(true);
byId('close').onclick=()=>byId('info').close();
if (document.fullscreenEnabled) {
  byId('screen').hidden=false;
  byId('screen').onclick=()=>document.fullscreenElement ? document.exitFullscreen() :
    document.documentElement.requestFullscreen();
  document.onfullscreenchange=()=>{
    const title=document.fullscreenElement ? 'Exit full screen' : 'Full screen';
    byId('screen').title=title;
    byId('screen').setAttribute('aria-label',title);
  };
}

function failed(error) {
  console.warn(error);
  document.body.classList.add('failed');
  byId('loading').hidden=true;
  byId('fallback').hidden=false;
  const image=byId('fallback').querySelector('img');
  if (mode==='Module') {
    image.src='/* MODULE_IMAGE */';
    image.alt='Station S01 with housing hidden, exposing both boards, internal harness and connectors.';
    byId('fallback').querySelector('p').textContent='Static module view. Enable WebGL 2 in a recent browser for interactive layers.';
  } else image.src='/* KIT_IMAGE */';
  byId('description').textContent=configs[mode==='Module' ? 'Module' : 'Deployed'].note;
  stage.setAttribute('aria-busy','false');
}

async function start() {
  document.body.classList.toggle('module',mode==='Module');
  setupGL();
  canvas.addEventListener('webglcontextlost',e=>{
    e.preventDefault();
    failed('Graphics context lost');
  });
  canvas.addEventListener('webglcontextrestored',()=>location.reload());
  controls();
  await changeLayout(initial,true);
  new ResizeObserver(size).observe(stage);
}

start().catch(failed);
