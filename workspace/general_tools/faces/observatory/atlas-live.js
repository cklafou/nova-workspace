// @nova: Explore current Python dependencies, follow observed calls and open their verified live source.
function makeAtlas(w){
 const pane=w.surface;
 pane.classList.add('liveAtlas');
 pane.innerHTML=`<div class="atBar">
  <button data-atlas="map" aria-pressed="true">${icon('atlas',18)} System map</button>
  <button data-atlas="guide" aria-pressed="false">Chat &amp; replay</button>
  <span class="atState" role="status">Finding source…</span>
 </div>
 <div class="atBody">
  <section class="atStage">
   <div class="atIntro"><div><b>Flight paths</b><small class="atSize">Reading tracked Python files…</small></div>
    <button data-atlas="probe" disabled title="Ask NovaChat for its version without starting Nova">↗ Trace a check</button></div>
   <div class="atSpace"></div>
   <div class="atRecent" hidden></div>
   <div class="atLegend"><span>→ Code links</span><span>● Observed</span><label><input type="checkbox" data-atlas="tests"> Tests</label></div>
  </section>
  <aside class="atSide">
   <div class="atTabs"><button data-atlas="activity" aria-pressed="true">Activity</button>
    <button data-atlas="links" aria-pressed="false">Connections</button></div>
   <div class="atFlow">
    <div class="atRow"><label><input type="checkbox" data-atlas="background"> Background</label>
     <button data-atlas="pause">Pause</button><button data-atlas="clear">Clear</button></div>
    <div class="atDetail"></div><div class="atList atStream"></div>
   </div>
   <div class="atLens" hidden>
    <div class="atPick"><input type="search" placeholder="Find a Python file…" aria-label="Find a Python file" autocomplete="off">
    <button data-atlas="reset">All</button></div>
    <div class="atList atEdges"></div>
   </div>
  </aside>
 </div>`;
 const q=s=>pane.querySelector(s),ui=k=>q('[data-atlas="'+k+'"]');
 const space=q('.atSpace'),body=q('.atBody'),stream=q('.atStream'),links=q('.atEdges'),search=q('.atPick input');
 // Stable positions keep the same landmarks as imports change. Edges always come from the current index.
 const stars={
  desk:['Observatory',106,83,'#bda5ff'],launch:['Launcher',310,52,'#f4c284'],upkeep:['Upkeep',519,84,'#e9a5cb'],
  voice:['Voice',71,203,'#f2a6dc'],chat:['NovaChat',254,180,'#98eaff'],gateway:['Gateway',472,185,'#85edc5'],
  senses:['Senses',83,321,'#94ebdb'],runtime:['Runtime',341,296,'#ccb1ff'],tools:['Actions',554,305,'#f2bc8d'],
  memory:['Context',174,430,'#8ebefa'],think:['Thinking',386,442,'#e4b1ff'],witness:['Witness',555,407,'#a5e8b0'],
  tests:['Tests',188,283,'#eef2ff']
 };
 let graph,nodes=new Map(),group='',path='',log=[],cursor=0,epoch='',desk=-1,guide=false,paused=false,loading=false;
 let until=0,rev='',info={},failed=false,limited=0,dropped=0;
 const name=p=>p.split('/').pop(),label=p=>stars[nodes.get(p)?.group]?.[0]||'';
 const visible=()=>views.get('atlas')===w&&shownInDesk(w)&&!document.hidden&&!guide;
 const shown=n=>n&&!n.shim&&(ui('tests').checked||n.group!=='tests');
 const edges=()=>graph.edges.filter(e=>shown(nodes.get(e.from))&&shown(nodes.get(e.to)));
 const fmt=t=>new Date(t).toLocaleTimeString([],{hour12:false});
 function curve(a,b,pad=23){
  const [,x,y]=stars[a],[,u,v]=stars[b],dx=u-x,dy=v-y,d=Math.hypot(dx,dy)||1;
  return `M${x+dx*pad/d} ${y+dy*pad/d} Q${(x+u)/2-dy*.09} ${(y+v)/2+dx*.09} ${u-dx*pad/d} ${v-dy*pad/d}`
 }
 function draw(){
  if(!graph)return;
  const total={},routes=new Map(),hot=new Set();
  for(const n of nodes.values())if(shown(n))total[n.group]=(total[n.group]||0)+1;
  const list=edges();
  for(const e of list){
   const a=nodes.get(e.from).group,b=nodes.get(e.to).group;
   if(a===b)continue;
   const id=a+'-'+b;
   if(!routes.has(id))routes.set(id,{a,b,count:0,active:false});
   const r=routes.get(id);r.count++;
   if(path?e.from===path||e.to===path:group===a||group===b){r.active=true;hot.add(a);hot.add(b)}
  }
  const dots=Object.entries(stars).filter(([id])=>total[id]);
  q('.atSize').textContent=Object.values(total).reduce((x,y)=>x+y,0)+' files · '+list.length+' links';
  q('.atSize').title='Eligible Python files. Old-name shims hidden. Tests '+(ui('tests').checked?'included.':'hidden.');
  space.innerHTML=`<svg viewBox="0 0 630 495" role="group" aria-label="Python connections by component">
   <defs><marker id="atArr" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0 0L7 3.5 0 7Z" fill="#c7c5fe"/></marker></defs>
   <g class="atOrbits" transform="rotate(-19 315 245)"><ellipse cx="315" cy="245" rx="305" ry="178"/><ellipse cx="315" cy="245" rx="274" ry="144"/><ellipse cx="315" cy="245" rx="380" ry="221"/></g>
   ${Array.from({length:102},(_,i)=>`<circle fill="#c6bcff" opacity=".48" r="${i%9?.65:1.45}" cx="${(31*i*i+57)%630}" cy="${(73*i+15)%491}"/>`).join('')}
   ${[...routes.values()].map(({a,b,count,active})=>`<path class="atRoute ${active?'active':group?'dim':''}" marker-end="url(#atArr)" d="${curve(a,b)}"><title>${stars[a][0]} → ${stars[b][0]} · ${count} links</title></path>`).join('')}
   <g class="atLast"></g><g class="atRays"></g>
   ${dots.map(([id,[s,x,y,c]])=>`<g data-star="${id}" role="button" tabindex="0" aria-label="${s}, ${total[id]} files" aria-pressed="${group===id}" class="atStar ${group&&!hot.has(id)&&group!==id?'far':''}" transform="translate(${x} ${y})" style="--star:${c}">
    <title>${s} · ${total[id]} files</title><circle r="28" fill="transparent"/><circle class="atHalo" r="20"/><circle class="atPlanet" r="${['chat','runtime'].includes(id)?12:8}"/>
    <circle cx="-2" cy="-2" r="3" fill="#fff" opacity=".8"/><circle class="atWave" r="20"/>
    <text text-anchor="middle" y="43">${s}</text></g>`).join('')}</svg>`
  highlight(latest())
 }
 let pinned=null,pinUntil=0,pendingPaint=false;
 function latest(){
  if(pinned&&Date.now()<pinUntil&&log.includes(pinned))return pinned;
  return log.find(e=>ui('background').checked||!e.background)
 }
 function highlight(row){
  const layer=q('.atLast');
  if(!layer)return;
  layer.replaceChildren();
  const a=nodes.get(row?.from)?.group,b=nodes.get(row?.to)?.group;
  for(const star of space.querySelectorAll('[data-star]')){
   star.classList.toggle('observed',[a,b].includes(star.dataset.star))
  }
  if(a&&b&&a!==b){
   const ray=document.createElementNS('http://www.w3.org/2000/svg','path');
   ray.setAttribute('d',curve(a,b));ray.setAttribute('marker-end','url(#atArr)');layer.append(ray)
  }
 }
 function light(rows){
  const pairs=new Set(),active=new Set(),rays=q('.atRays');
  if(!rays)return;
  for(const row of rows){
   const a=nodes.get(row.from)?.group,b=nodes.get(row.to)?.group;
   if(!b)continue;
   active.add(b);if(a)active.add(a);
   if(!a||a===b||pairs.has(a+b))continue;
   pairs.add(a+b);
   const ray=document.createElementNS('http://www.w3.org/2000/svg','path');
   ray.setAttribute('d',curve(a,b,12));rays.append(ray);setTimeout(()=>ray.remove(),1450)
  }
  for(const id of active){
   const star=q('[data-star="'+id+'"]');if(!star)continue;
   star.classList.remove('lit');star.getBoundingClientRect();star.classList.add('lit');
   clearTimeout(star.cool);star.cool=setTimeout(()=>star.classList.remove('lit'),1580)
  }
 }
 function source(p,line=0,match=true){
  const stale=match===false;
  return `<button class="atSource" data-open="${safe(p)}" data-line="${stale?0:Number(line)||0}" data-hash="${safe(nodes.get(p)?.hash||'')}" title="${safe(p)}">${safe(name(p))}${line&&!stale?' · L'+Number(line):''} ↗</button>${stale?'<small>Source changed since startup · file only</small>':match===null?'<small>Runtime line · version unknown</small>':''}`
 }
 function inspect(){
  if(!graph)return;
  const term=search.value.trim().toLowerCase(),list=edges();
  const pick=p=>`<button class="atFile" data-focus="${safe(p)}" title="${safe(p)}">${safe(name(p))}<small>${safe(p.replace(/^workspace\//,''))}</small></button>`;
  if(path&&!term){
   const n=nodes.get(path);
   const related=list.filter(e=>e.from===path||e.to===path);
   links.innerHTML=`<button data-group-back="1">← ${safe(label(path))}</button>
    <h3>${safe(name(path))}</h3><small>${safe(path)}</small>${source(path)}
    <p>${n.invalid?'Waiting for valid Python.':related.length+' links · first import or request site shown.'}</p>`+
    related.map(e=>{
     const out=e.from===path,p=out?e.to:e.from;
     const kind={import:['Imports','Imported by'],http:['Requests','Serves'],path:['Loads by path','Loaded by']}[e.kind];
     return `<article><small>${out?'↗':'↙'} ${kind[out?0:1]} · ${safe(label(p))}</small>${pick(p)}${source(e.from,e.line)}</article>`
    }).join('');return
  }
  const items=[...nodes.values()].filter(n=>shown(n)&&(term?n.path.toLowerCase().includes(term):!group||group===n.group));
  const counts=new Map();
  for(const e of list)for(const p of [e.from,e.to])counts.set(p,(counts.get(p)||0)+1);
  links.innerHTML=`<h3>${term?'Search':stars[group]?.[0]||'All components'} · ${items.length}</h3>
   <p>Select a file to see both directions. Links show possible routes, including imports inside functions.</p>`+
   items.sort((a,b)=>(counts.get(b.path)||0)-(counts.get(a.path)||0)).map(n=>`<article>${pick(n.path)}<small>${n.invalid?'Parse pending':(counts.get(n.path)||0)+' links'} · ${safe(label(n.path))}</small> ${source(n.path)}</article>`).join('')+
   '<p>Old name shims are hidden. Dynamic imports and other processes may be missing.</p>'
 }
 function tab(which){
  const flow=which==='activity';
  q('.atFlow').hidden=!flow;q('.atLens').hidden=flow;
  ui('activity').setAttribute('aria-pressed',flow);ui('links').setAttribute('aria-pressed',!flow);
  if(!flow)inspect()
 }
 function select(g='',p=''){
  if(g==='tests')ui('tests').checked=true;
  group=g;path=p;search.value='';links.scrollTop=0;draw();tab('links')
 }
 function detail(){
  const muted=ui('background').checked?0:log.filter(e=>e.background).length;
  q('.atDetail').textContent=paused?'Paused · resume to follow new calls.':
   [info.functions?info.functions+' functions monitored':'Local actions only',muted?muted+' hidden':'',limited?limited+' sampled out':'',dropped?dropped+' missed':''].filter(Boolean).join(' · ')
 }
 const recent=q('.atRecent');
 function interaction(){
  return [recent,stream].some(area=>area.matches(':focus-within')||area.querySelector('button:hover'))
 }
 function activity(force=false){
  detail();
  // Don't move a source link under the pointer or replace a focused keyboard target.
  if(!force&&interaction()){pendingPaint=true;return}
  pendingPaint=false;
  const rows=log.filter(e=>ui('background').checked||!e.background);
  const top=latest();
  highlight(top);
  recent.hidden=!top;
  recent.innerHTML=top?`<span>${top.kind==='http'?'Check':'Last'} · ${top.from?safe(label(top.from))+' → ':''}${safe(label(top.to))} · ${safe(top.symbol)}</span>${source(top.to,top.line,top.match)}`:'';
  stream.innerHTML=rows.map(e=>`<article>
    <small><time>${fmt(e.at)}</time> · ${e.kind==='call'?'Python':e.kind==='http'?'HTTP '+Number(e.status):'Files & docs'}${e.background?' · background':''}</small>
    <div class="atTrail">${e.from?safe(label(e.from))+' → ':''}${safe(label(e.to))}</div>
    <b>${safe(e.symbol)}</b>${source(e.to,e.line,e.match)}
    ${e.from&&e.caller?`<small>Called by ${safe(e.caller)}</small>${source(e.from,e.callerLine,e.callerMatch)}`:''}
   </article>`).join('')||`<div class="atWait">${icon('atlas',34)}<h3>Follow a call</h3>
    <p>${info.state==='online'?'Try Trace a check. Watch Observatory ask NovaChat for its version, then open the highlighted line.':'Open NovaChat to trace Python calls. You can explore code connections while it’s offline.'}</p>
    <p>${info.chatOnly?'Nova’s body is off. You’ll see desktop and NovaChat activity only. ':''}Select a star for files and links.</p></div>`;
  [...stream.querySelectorAll('article')].forEach((card,i)=>{
   card.onmouseenter=card.onfocusin=()=>highlight(rows[i]);
   card.onmouseleave=card.onfocusout=()=>highlight(latest())
  })
 }
 function status(){
  const states={online:info.chatOnly?'Live · chat only':'Live · worker',offline:'Worker offline',unavailable:'Trace unavailable',busy:'Trace busy',unsupported:'Python 3.12+ needed'};
  q('.atState').textContent=guide?'Guide · Dec 19':failed?'Map unavailable':paused?'Paused':states[info.state]||'Connecting…';
  ui('probe').disabled=paused||failed||info.state!=='online';
  q('.atState').classList.toggle('online',!guide&&!paused&&!failed&&info.state==='online')
 }
 function clear(){
  log=[];pinned=null;limited=dropped=0;activity(true)
 }
 async function tick(){
  if(loading||paused||!visible())return;
  loading=true;
  try{
   if(Date.now()>=until){
    const fresh=await apiDesk('/atlas',rev);
    if(!visible()||paused)return;
    if(!fresh.same){
     graph=fresh;rev=graph.rev;nodes=new Map(graph.nodes.map(n=>[n.path,n]));
     if(!nodes.has(path))path='';
     log=log.filter(e=>nodes.has(e.to)&&(!e.from||nodes.has(e.from)));
     for(const e of log){
      if(e.hash!==nodes.get(e.to)?.hash)e.match=false;
      if(e.from&&e.originHash!==nodes.get(e.from)?.hash)e.callerMatch=false
     }
     draw();inspect();activity(true)
    }
    failed=false;until=Date.now()+9000;
    if(w.atlasTarget)reveal()
   }
   const next=await apiDesk('/atlas/events?after='+cursor+'&epoch='+encodeURIComponent(epoch)+'&desk='+desk);
   if(!visible()||paused)return;
   const changed=info.state!==next.state;
   info=next;
   if(next.epoch&&epoch!==next.epoch){
    if(epoch)clear();
    epoch=next.epoch;limited=0
   }
   cursor=next.cursor??cursor;desk=next.desk;
   limited+=next.limited||0;dropped+=next.dropped||0;
   const rows=next.events.filter(e=>nodes.has(e.to));
   for(const row of rows){
    row.hash=nodes.get(row.to).hash;row.originHash=nodes.get(row.from)?.hash
   }
   // Background polls should never displace the last foreground action.
   let foreground=0,background=0;
   log=rows.reverse().concat(log).filter(e=>e.background?++background<=40:++foreground<=80);
   const active=rows.filter(e=>!e.background||ui('background').checked);
   const check=active.find(e=>e.kind==='http');
   if(check){pinned=check;pinUntil=Date.now()+4500}
   if(pinned&&Date.now()>=pinUntil){pinned=null;pendingPaint=true}
   if(active.length)light(active);
   if(changed||active.length||pendingPaint)activity();else detail();
  }catch{
   if(!graph||Date.now()>=until){
    failed=true;graph=null;nodes.clear();rev='';space.textContent='Map unavailable. Retrying…';links.textContent='';clear()
   }
   info={state:'unavailable'};detail()
  }finally{loading=false;status()}
 }
 function reveal(){
  const p=w.atlasTarget;w.atlasTarget='';
  const n=nodes.get(p);
  if(n&&!n.shim)select(n.group,p);
  else noteDesk('No current Python component for this file.')
 }
 function switchView(useGuide){
  guide=useGuide;body.hidden=guide;
  if(guide&&!w.frame)guidePanel(w);
  if(w.frame)w.frame.hidden=!guide;
  ui('guide').setAttribute('aria-pressed',guide);ui('map').setAttribute('aria-pressed',!guide);
  if(!guide)tick();status()
 }
 pane.addEventListener('click',async e=>{
  const b=e.target.closest('button,[data-star],input[type=checkbox]');if(!b)return;
  const d=b.dataset;
  if(d.star)select(d.star);
  if(d.focus)select(nodes.get(d.focus)?.group,d.focus);
  if(d.open){b.blur();openPanel('files',{key:d.open,line:Number(d.line),hash:d.hash})}
  if(d.groupBack)select(group);
  switch(d.atlas){
   case 'map':case 'guide':switchView(d.atlas==='guide');break;
   case 'activity':case 'links':tab(d.atlas);break;
   case 'reset':select();break;
   case 'clear':clear();break;
   case 'pause':paused=!paused;b.textContent=paused?'Resume':'Pause';status();detail();if(!paused)tick();break;
   case 'background':activity();break;
   case 'tests':if(!b.checked&&group==='tests')select();else{draw();inspect()}break;
   case 'probe':
    tab('activity');b.disabled=true;
    try{await apiDesk('/atlas/probe');await tick()}catch{noteDesk('NovaChat did not return a version.')}finally{status()}
  }
 });
 space.onkeydown=e=>{if(['Enter',' '].includes(e.key)&&e.target.dataset.star){e.preventDefault();select(e.target.dataset.star)}};
 search.oninput=()=>{links.scrollTop=0;inspect()};
 w.routeAtlas=state=>{
  if(state.path){
   w.atlasTarget=state.path;switchView(false);
   if(nodes.has(state.path))reveal();else until=0
  }else switchView(true)
 };
 w.resumeAtlas=tick;
 w.timer=setInterval(tick,850);
 document.addEventListener('visibilitychange',tick);
 w.closeAtlas=()=>document.removeEventListener('visibilitychange',tick);
}
