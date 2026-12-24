// @nova: Manage the dock, draggable panels, documentation and guide routes on one persistent desktop.
'use strict';
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const safe=t=>String(t).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const keyDesk=$('meta[name=observatory-key]').content;
const localDesk=location.hostname==='127.0.0.1'&&location.protocol==='http:'&&keyDesk.length>28;
const library=JSON.parse($('#library').textContent),desk=$('#desk'),home=$('#welcome'),dock=$('#dock'),chooser=$('#choices');
const glyphs={
 settings:'M4 7h5m4 0h7M4 17h10m4 0h2M13 7a2 2 0 1 1-4 0 2 2 0 1 1 4 0m5 10a2 2 0 1 1-4 0 2 2 0 1 1 4 0',
 fold:'M15 6l-6 6 6 6',power:'M12 2v10M7 5a9 9 0 1 0 10 0',
 check:'M4 12l5 5L20 6',
 home:'M3 10l9-7 9 7v10H15v-6H9v6H3z',
 chat:'M3 6q0-3 3-3h12q3 0 3 3v9q0 3-3 3h-8l-6 4v-5q-1-1-1-3zM8 9h8m-8 4h5',
 atlas:'M12 3a9 9 0 1 0 .01 0M4 16L15 6l5 8-11 6M5 8l14 8M8 4l3 16',
 docs:'M12 6Q7 2 2 5v14q5-3 10 1 5-4 10-1V5q-5-3-10 1v14M5 9l4 1m-4 3 4 1',
 walk:'M3 5h6v5H3zM15 14h6v5h-6zM9 7.5h7a3 3 0 0 1 3 3v3M7 12v2a3 3 0 0 0 3 3h2',
 files:'M8 6 2 12l6 6m8-12 6 6-6 6M14 3l-4 18',
 past:'M3 11a9 9 0 1 1 2 7M3 5v6h6m3-4v6l4 2',
 team:'M3 3h8v7H3zm0 11h8v7H3zm12-11h6v18h-6z',
 baseline:'M4 3h16v18H4zm4 9 3 3 5-6',
 future:'M9 17c-1-3-4-4-4-8a7 7 0 1 1 14 0c0 4-3 5-4 8zM10 21h4',
 studio:'M3 7h12v11H3zm12 3 6-3v11l-6-3z',
 more:'M4 4h6v6H4zm10 0h6v6h-6zM4 14h6v6H4zm10 0h6v6h-6z',
 guide:'M12 2l2 8 8 2-8 2-2 8-2-8-8-2 8-2z',
 close:'M6 6l12 12M18 6 6 18',mini:'M5 16h14',max:'M4 10V4h6m4 0h6v6m0 4v6h-6M4 14v6h6',
 left:'M3 4h18v16H3zM12 4v16M6 8h3m-3 4h3m-3 4h3',right:'M3 4h18v16H3zM12 4v16M15 8h3m-3 4h3m-3 4h3',
 restore:'M4 8h12v12H4zM8 8V4h12v12h-4',
 arrange:'M3 4h18v16H3zM12 4v16m0-8h9',
 help:'M12 2a10 10 0 1 0 .01 0M9 9a3 3 0 1 1 5 2q-2 1-2 3m0 3h.01',
 arrow:'M5 12h14m-6-6 6 6-6 6',go:'M5 19 19 5M6 5h13v13',play:'M7 4l13 8-13 8z',resize:'M5 20 20 5m-7 15 7-7',
 refresh:'M3 11a9 9 0 1 1 2 7M3 5v6h6',send:'M12 20V4m-7 7 7-7 7 7',
 controller:'M3 4h18v13H3zM12 17v4M8 21h8'
};
const icon=(k,n=22)=>`<svg aria-hidden="true" width="${n}" height="${n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="${glyphs[k]}"/></svg>`;
const toolsDesk={
 chat:['NovaChat','#74efdc','Talk to Nova and follow her replies.'],
 atlas:['Atlas','#cbb0ff','Follow calls, explore source or replay a turn.'],
 docs:['Documentation','#ffca96','Read the current project guides.'],
 files:['Source files','#99baff',localDesk?'Browse live code and tests.':'Inspect the guided snapshot.'],
 walk:['Workflows','#c8adff','Step through six code paths.'],
 past:['Chronicle','#ffbf9e','Revisit the project timeline.'],
 team:['Workshop','#b0e3c9','Prepare a development brief.'],
 guide:['Field guide','#dab6ff','Reopen the original guided tour.'],
 baseline:['Readiness','#a0e7c8','See what still needs testing.'],
 future:['Next moves','#ffdb97','Browse proposed experiments.'],
 ...(library.studio?{studio:['Studio','#eba7d2','Explore the creative reference.']}:{}),
 controller:['Full NovaChat','#74efdc','Use the original controller and its widgets.']
};
const primary=['chat','atlas','docs'],common=['files','walk','past','team'];
const views=new Map(),order=[],savedKey='observatory.layout.2',small=()=>desk.clientWidth<700;
let serial=1,drag=null,noticeTimer,layout={},chatState=localDesk?'checking':'offline',savedGroup=[];
try{const data=JSON.parse(localStorage.getItem(savedKey));if(data&&typeof data==='object'&&!Array.isArray(data))layout=data}catch{}
const known=id=>Object.hasOwn(toolsDesk,id);
function remember(){
 try{localStorage.setItem(savedKey,JSON.stringify(layout));return true}catch{return false}
}
function noteDesk(t){
 const el=$('#notice');el.textContent=t;el.classList.add('on');clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>el.classList.remove('on'),3600)
}
function toolButton(id,full=false){
 const [name,t,description]=toolsDesk[id];
 return `<button data-launch="${id}" class="${full?'portal':'shortcut'}" style="--t:${t}" title="${description}" aria-label="Open ${name}"><span class="emblem">${icon(id,full?31:23)}</span><b>${name}</b>${full?'<span class="sub">'+description+'</span><span class="openMark">'+icon('go',20)+'</span>':''}</button>`
}
function dockItem(id){
 const [name,t]=toolsDesk[id];
 return `<button data-launch="${id}" title="${name}" aria-label="Open ${name}" style="--t:${t}">${icon(id)}<span>${id==='docs'?'Docs':id==='files'?'Files':id==='controller'?'Full chat':name}</span></button>`
}
const rail=$('#rail'),fold=$('#fold'),sideKey='observatory.sidebar.v1';
const side={collapsed:false,hover:false};
let peekTimer,leaveTimer;
function updateSidebar(peek=false){
 const closed=side.collapsed&&!peek;
 rail.classList.toggle('collapsed',side.collapsed);
 rail.classList.toggle('peek',peek);
 dock.inert=closed;
 fold.setAttribute('aria-expanded',String(!closed));
 fold.title=peek?'Keep sidebar open':closed?'Expand sidebar':'Collapse sidebar';
 fold.setAttribute('aria-label',fold.title);
}
function saveSidebar(){
 clearTimeout(peekTimer);clearTimeout(leaveTimer);
 updateSidebar();
 try{localStorage.setItem(sideKey,JSON.stringify(side))}catch{noteDesk('Sidebar setting kept for this visit.')}
}
function initSidebar(){
 try{
  const data=JSON.parse(localStorage.getItem(sideKey));
  side.collapsed=data?.collapsed===true;side.hover=data?.hover===true
 }catch{}
 fold.innerHTML=icon('fold',19);
 fold.onclick=()=>{side.collapsed=!side.collapsed;saveSidebar()};
 rail.addEventListener('pointerenter',e=>{
  clearTimeout(leaveTimer);
  if(!side.collapsed||!side.hover||e.pointerType==='touch'||chooser.open)return;
  peekTimer=setTimeout(()=>{if(!drag&&rail.matches(':hover')&&!chooser.open)updateSidebar(true)},140)
 });
 function hidePeek(){
  clearTimeout(peekTimer);
  leaveTimer=setTimeout(()=>{
   if(rail.classList.contains('peek')&&!drag&&!rail.matches(':hover')&&!dock.querySelector(':focus-visible'))updateSidebar()
  },210)
 }
 rail.addEventListener('pointerleave',hidePeek);
 rail.addEventListener('focusout',hidePeek);
 document.addEventListener('pointerup',()=>{if(rail.classList.contains('peek')&&!rail.matches(':hover'))hidePeek()});
 document.addEventListener('pointercancel',hidePeek);
 window.addEventListener('blur',()=>{clearTimeout(peekTimer);updateSidebar()});
 updateSidebar();
 new ResizeObserver(()=>{for(const w of views.values())drawPanel(w);deskSync()}).observe(desk)
}
function shownInDesk(w){
 if(!w||w.el.hidden)return false;
 if(activeWindow()===w)return true;
 // A maximized tool may be covering the entire target. In that case bring it forward.
 const r=rectFor(w);
 return !order.slice(order.indexOf(w.id)+1).some(id=>{
  const above=views.get(id);if(!above||above.el.hidden)return false;
  const q=rectFor(above);
  return q.x<=r.x&&q.y<=r.y&&q.x+q.w>=r.x+r.w&&q.y+q.h>=r.y+r.h
 })
}
function toggleDockTool(id){
 const w=views.get(id);
 if(shownInDesk(w))minimize(w);else openPanel(id)
}
function startDesk(){
 paintSky($('#space'));
 $('#launchers').innerHTML=primary.map(k=>toolButton(k,true)).join('');
 $('#quick').innerHTML=common.map(k=>toolButton(k)).join('')+'<button class="shortcut" data-act="more">'+icon('more')+'More</button>';
 dock.innerHTML='<button data-act="home" title="Show controls">'+icon('home')+'<span>Home</span></button><hr>'+[...primary,'files','walk'].map(dockItem).join('')+'<div id="extra"></div><button data-act="more">'+icon('more')+'<span>More</span></button>';
 $('[data-act=arrange]').innerHTML=icon('arrange',19)+'<span>Arrange</span>';
 $('[data-act=arrange]').setAttribute('aria-label','Arrange workspace');
 $('[data-act=settings]').innerHTML=icon('settings',22);
 $('[data-act=help]').innerHTML=icon('help',22);
 initSidebar();
 deskSync();refreshStatus();
 if(localDesk){
  setInterval(()=>apiDesk('/ping').catch(()=>{}),24000);
  setInterval(()=>{if(!document.hidden&&!obs.launch&&!['starting','powering','stopping'].includes(chatState))refreshStatus()},12000)
 }

}
function activeWindow(){
 return order.slice().reverse().map(k=>views.get(k)).find(w=>w&&!w.hidden)
}
function deskSync(){
 const front=activeWindow();
 home.hidden=!!front;
 $('#restore').hidden=!savedGroup.length&&!views.size;
 const extra=$('#extra'),ids=[...views.keys()].filter(k=>![...primary,'files','walk'].includes(k));
 if(extra.dataset.tools!==ids.join(',')){extra.innerHTML=ids.map(dockItem).join('');extra.dataset.tools=ids.join(',')}
 const smallScreen=small();
 for(const [id,w] of views){
  w.el.hidden=w.hidden||(smallScreen&&front!==w);
  w.el.classList.toggle('front',front===w);
  w.el.inert=w.el.hidden;
 }
 for(const b of $$('#dock [data-launch]')){
  const id=b.dataset.launch,w=views.get(id),shown=shownInDesk(w);
  b.classList.toggle('running',!!w);
  b.setAttribute('aria-pressed',String(shown));
  b.title=(shown?'Minimize ':w?'Restore ':'Open ')+toolsDesk[id][0];
  b.setAttribute('aria-label',b.title)
 }
 $('#dock [data-act=home]').setAttribute('aria-pressed',String(!front))
}
function focusPanel(w){
 if(!w)return;
 const idx=order.indexOf(w.id);if(idx>=0)order.splice(idx,1);
 order.push(w.id);w.hidden=false;w.el.style.zIndex=++serial;deskSync();
 if(w.id==='docs')updateDocs(w);
 w.resumeSource?.();w.resumeAtlas?.();
 if(w.id==='chat'&&localDesk&&!obs.launch)refreshStatus()
}
const clamp=(n,low,high)=>Math.max(low,Math.min(n,high));
function bounds(w,r){
 const width=desk.clientWidth,height=desk.clientHeight,wide=clamp(r.w,Math.min(346,width),width),tall=clamp(r.h,Math.min(295,height),height);
 return {x:clamp(r.x,0,width-wide),y:clamp(r.y,0,height-tall),w:wide,h:tall}
}
function rectFor(w){
 const W=desk.clientWidth,H=desk.clientHeight;
 if(w.mode==='max'||small())return {x:0,y:0,w:W,h:H};
 if(w.mode==='left'||w.mode==='right')return {x:w.mode==='left'?0:W/2+5,y:0,w:W/2-5,h:H};
 return bounds(w,{x:w.rect.x*W,y:w.rect.y*H,w:w.rect.w*W,h:w.rect.h*H})
}
function assign(w,r){
 const v=bounds(w,r);w.mode='free';
 w.rect={x:v.x/desk.clientWidth,y:v.y/desk.clientHeight,w:v.w/desk.clientWidth,h:v.h/desk.clientHeight};
 drawPanel(w)
}
function drawPanel(w){
 const r=rectFor(w);
 Object.assign(w.el.style,{width:r.w+'px',height:r.h+'px',left:r.x+'px',top:r.y+'px'});
 const b=w.el.querySelector('[data-win=max]'),max=w.mode==='max';
 b.title=max?'Restore size':'Maximize';b.setAttribute('aria-label',b.title);b.innerHTML=icon(max?'restore':'max',18);
 w.el.classList.toggle('maxed',max)
}
function storePanel(w){
 if(!small()){layout[w.id]={...w.rect,mode:w.mode};remember()}
}
function fit(w,mode,save=true){
 w.mode=mode;drawPanel(w);if(save)storePanel(w);
 deskSync()
}
function newPanel(id){
 const [name,t]=toolsDesk[id],el=document.createElement('section');
 const saved=layout[id],has=saved&&['x','y','w','h'].every(k=>Number.isFinite(saved[k])&&saved[k]>=0&&saved[k]<=1);
 const narrow=id==='chat',mid=id==='docs';
 const rect=has?{...saved}:narrow?{x:.035,y:.04,w:.44,h:.91}:mid?{x:.08,y:.03,w:.84,h:.94}:{x:.02,y:.015,w:.96,h:.97};
 const w={id,el,hidden:false,rect,mode:has&&['free','left','right','max'].includes(saved.mode)?saved.mode:'free'};
 const win=(k,what)=>`<button data-win="${k}" title="${what}" aria-label="${what}">${icon(k,18)}</button>`;
 el.className='window';el.dataset.window=id;el.setAttribute('aria-label',name);el.setAttribute('role','region');el.style.setProperty('--tone',t);
 el.innerHTML=`<div class="bar"><div class="grip" title="Drag to move · double-click to maximize">${icon(id,21)}<strong>${name}</strong><i></i></div>
 ${win('left','Dock left')}${win('right','Dock right')}${win('mini','Minimize')}${win('max','Maximize')}${win('close','Close')}</div>
 <div class="surface"></div><div class="handle" title="Drag to resize">${icon('resize',19)}</div>`;
 w.surface=el.querySelector('.surface');
 if(['walk','past','baseline','future','team','guide'].includes(id)||['files','atlas'].includes(id)&&!localDesk){
  const tag=document.createElement('small');tag.className='guideStamp';
  tag.textContent=id==='atlas'?'Map · Dec 19':'Snapshot · Dec 19';
  tag.title='Dec 19, 2026 reference. Live Atlas events and build-time Observatory files are separate.';
  el.querySelector('.grip strong').after(tag)
 }
 desk.append(el);views.set(id,w);drawPanel(w);
 for(const event of ['pointerdown','focusin'])el.addEventListener(event,()=>{if(activeWindow()!==w&&!w.hidden)focusPanel(w)},true);
 el.querySelector('.grip').ondblclick=()=>fit(w,w.mode==='max'?'free':'max');
 return w
}
function post(w,action,data={}){
 if(w.ready&&w.frame?.contentWindow)w.frame.contentWindow.postMessage({toGuide:true,action,...data},'*')
}
function guidePanel(w){
 const f=document.createElement('iframe');f.title=toolsDesk[w.id][0];w.frame=f;
 f.srcdoc=library.html.replace('__DESK_ROUTE__',w.id);
 w.surface.append(f)
}
function openPanel(id,state=null,drop=null){
 if(!known(id))return;
 const old=activeWindow();
 let w=views.get(id);
 if(id==='atlas'&&!localDesk&&!state&&obs.linked&&!w)state={mode:'live'};
 if(!w){
  w=newPanel(id);
  if(old&&!drop&&!small()&&!layout[id]&&((id==='chat')!==(old.id==='chat'))&&old.mode!=='right'&&old.mode!=='max'){
   fit(old,old.id==='chat'?'left':'right',false);fit(w,id==='chat'?'left':'right',false)
  }
  if(id==='chat')makeChat(w);
  else if(id==='docs')makeDocs(w);
  else if(id==='files'&&localDesk)makeSourcePanel(w);
  else if(id==='atlas'&&localDesk)makeAtlas(w);
  else if(id==='controller')fullChat(w);
  else guidePanel(w)
 }
 if(drop&&!small()){
  const r=rectFor(w);assign(w,{x:drop.x-Math.min(190,r.w*.4),y:drop.y-25,w:Math.min(r.w,desk.clientWidth*.75),h:Math.min(r.h,desk.clientHeight*.86)});storePanel(w)
 }
 if(w.routeAtlas&&state)w.routeAtlas(state);
 if(w.routeSource&&state?.key)w.routeSource(state.key,state.line,state.hash);
 else if(state&&!(w.routeAtlas&&state.path)){if(w.ready)post(w,'route',{state});else w.pending=state}
 focusPanel(w);return w
}
function minimize(w){
 if(!w)return;w.hidden=true;post(w,'pause');
 if(!activeWindow())savedGroup=[w.id];
 deskSync()
}
function closePanel(w){
 if(!w)return;
 if(w.id==='chat'&&obs.draft.trim()){minimize(w);noteDesk('Draft kept in NovaChat. Clear the draft to close this window.');return}
 if(w.id==='chat'&&obs.socket)disconnectDesk();
 if(w.id==='chat')obs.launch=false;
 if(w.timer)clearInterval(w.timer);
 w.closeSource?.();w.closeAtlas?.();
 if(w.id==='controller')w.frame?.remove();
 w.el.remove();views.delete(w.id);order.splice(order.indexOf(w.id),1);savedGroup=savedGroup.filter(i=>i!==w.id);deskSync()
}
function goHome(){
 const visible=order.filter(k=>!views.get(k).hidden);
 if(visible.length)savedGroup=visible;
 for(const w of views.values()){w.hidden=true;post(w,'pause')}
 deskSync()
}
function arrange(ids){
 if(!ids.length)return;
 goHome();
 ids.forEach((id,i)=>{const w=openPanel(id,id==='atlas'&&(obs.linked||ids.includes('chat'))?{mode:'live'}:null);fit(w,ids.length===1?'max':i?'right':'left')});
 if(small())focusPanel(views.get(ids[0]))
}
function pop(title,html){
 chooser.innerHTML='<div class="popupTitle"><h2 id="label">'+title+'</h2><button aria-label="Close" data-act="dismiss">'+icon('close')+'</button></div>'+html;
 if(!chooser.open)chooser.showModal()
}
function menuDesk(name){
 if(name==='settings'){
  pop('Sidebar settings',`<div class="sideOptions">
   <label><span>Collapse sidebar<small>Leave just the arrow at the edge.</small></span><input type="checkbox" role="switch" aria-label="Collapse sidebar" id="sideClosed"></label>
   <label><span>Hover to expand<small>Move your pointer to the edge to show the tools. Move away to tuck them back.</small></span><input type="checkbox" role="switch" aria-label="Hover to expand" id="sideHover"></label>
  </div><p class="sideHint">Click an open tool’s icon to minimize it. Click again to restore it.</p>`);
  for(const [key,input] of [['collapsed',$('#sideClosed')],['hover',$('#sideHover')]]){
   input.checked=side[key];input.onchange=()=>{side[key]=input.checked;saveSidebar()}
  }
  return
 }
 if(name==='more')return pop('All tools','<div class="allTools">'+Object.keys(toolsDesk).map(k=>toolButton(k)).join('')+'</div>');
 if(name==='arrange')return pop('Arrange your workspace',`<div class="options">
 <button data-act="pair">${icon('arrange')}<span>Chat + Atlas<small>Talk while you follow the system.</small></span></button>
 <button data-act="study">${icon('docs')}<span>Documentation + files<small>Read a guide beside the implementation.</small></span></button>
 <button data-act="save">${icon('check')||''}<span>Save this layout<small>Save open tools and positions on this browser.</small></span></button>
 <button data-act="load" ${!layout.set?.length?'disabled':''}>${icon('restore')}<span>Open saved layout</span></button>
 <button data-act="reset">${icon('refresh')}<span>Reset positions<small>Keep open windows and their contents.</small></span></button></div>`);
 pop('A workspace you can move',`<div class="instructions"><p><b>Open</b> a tool by clicking its icon or dragging it out of the dock. Click its sidebar icon again to minimize or restore it. The edge arrow collapses the sidebar. Use the sliders beside Arrange to turn on Hover to expand.</p><p><b>Move</b> a window by its title bar. Drag the bottom-right corner to resize. Drag against the left, right or top edge to snap.</p>
 <p><b>Arrange</b> opens two tools side by side or saves a layout. Use the window buttons for one-click positioning. Smaller screens show one tool at a time.</p>
 <p><b>Home</b> puts windows away without closing them. Select a tool with a hollow dot to return. Escape minimizes the active window.</p>
 <p><b>Start NovaChat</b> opens the controller from the desktop. Choose <b>Start Nova</b> when you want to load the model. The map listens to new events only. The Docs window shows current Orient text on the desktop. Files, Workflows and Chronicle use the reviewed snapshot.</p></div>`)
}
function perform(a){
 if(chooser.open)chooser.close();
 const active=()=>order.filter(k=>!views.get(k).hidden);
 if(a==='home')goHome();
 if(a==='restore'){const ks=savedGroup.length?savedGroup:[...order];for(const k of ks)if(views.has(k))focusPanel(views.get(k))}
 if(['more','arrange','help','settings'].includes(a))menuDesk(a);
 if(a==='pair')arrange(['chat','atlas']);
 if(a==='study')arrange(['docs','files']);
 if(a==='save'){
  const list=active();if(!list.length){noteDesk('Open a window first.');return}
  list.forEach(k=>storePanel(views.get(k)));
  layout.set=list;layout.slots=Object.fromEntries(list.map(k=>[k,layout[k]]));noteDesk(remember()?'Workspace saved on this browser.':'Storage blocked. Layout kept for this visit.')
 }
 if(a==='load'&&Array.isArray(layout.set)){
  goHome();for(const k of layout.set.filter(known)){
   const w=openPanel(k),r=layout.slots?.[k];if(r&&['x','y','w','h'].every(a=>Number.isFinite(r[a]))){w.rect={...r};fit(w,r.mode)}
  }
 }
 if(a==='reset'){
  layout={};remember();let i=0;
  for(const w of views.values()){w.rect={x:.02+.026*(i%6),y:.02+.032*(i%5),w:.79,h:.82};i++;fit(w,'free',false)}
  noteDesk('Window positions reset.')
 }
}
let blockClick=false;
document.addEventListener('click',e=>{
 if(blockClick){blockClick=false;e.preventDefault();e.stopImmediatePropagation();return}
 const b=e.target.closest('button');if(!b)return;
 const a=b.dataset.act,id=b.dataset.launch,cmd=b.dataset.win;
 if(a)return perform(a);
 if(id){
  if(chooser.open)chooser.close();
  if(dock.contains(b))toggleDockTool(id);else openPanel(id);
  return
 }
 if(cmd){
  const w=views.get(b.closest('.window').dataset.window);
  if(cmd==='mini')minimize(w);else if(cmd==='close')closePanel(w);else fit(w,cmd==='max'&&w.mode==='max'?'free':cmd)
 }
},true);
chooser.onclick=e=>{if(e.target===chooser)chooser.close()};
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!chooser.open&&!e.target.closest('textarea,input'))minimize(activeWindow())});
function beginDrag(e){
 if(e.button!==0||!e.isPrimary||chooser.open)return;
 const grip=e.target.closest('.grip,.handle,[data-launch]');
 if(!grip||grip.id==='state'||small())return;
 const panel=grip.dataset.launch?null:views.get(grip.closest('.window')?.dataset.window),box=desk.getBoundingClientRect();
 drag={grip,box,panel,resize:grip.classList.contains('handle'),p:e.pointerId,x:e.clientX,y:e.clientY,start:panel?rectFor(panel):null};
 grip.setPointerCapture(e.pointerId)
}
function moving(e){
 if(!drag||drag.p!==e.pointerId)return;
 const d=drag,dx=e.clientX-d.x,dy=e.clientY-d.y,w=d.panel;
 if(!d.moved&&Math.hypot(dx,dy)<7)return;
 if(!d.moved){
  d.moved=true;document.body.classList.add('dragging');d.grip.setPointerCapture(d.p);
  if(!w){
   d.ghost=document.createElement('div');d.ghost.className='ghost';d.ghost.textContent=toolsDesk[d.grip.dataset.launch][0];document.body.append(d.ghost)
  }
 }
 e.preventDefault();
 const x=e.clientX-d.box.left,y=e.clientY-d.box.top;
 if(d.resize){
  const r=d.start;assign(w,{...r,w:Math.min(d.box.width-r.x,r.w+dx),h:Math.min(d.box.height-r.y,r.h+dy)});return
 }
 if(w){
  if(w.mode==='max'){d.start={x:x-d.box.width*.3-dx,y:y-20-dy,w:d.box.width*.7,h:d.box.height*.8}}
  assign(w,{...d.start,x:d.start.x+dx,y:d.start.y+dy})
 }else Object.assign(d.ghost.style,{left:e.clientX+'px',top:e.clientY+'px'});
 d.snap=small()?'':x<25?'left':x>d.box.width-25?'right':y<18?'max':'';
 const snap=$('#snap');snap.hidden=!d.snap;snap.dataset.edge=d.snap
}
function endDrag(e){
 const d=drag;if(!d||e.pointerId!==d.p)return;drag=null;
 $('#snap').hidden=true;document.body.classList.remove('dragging');d.ghost?.remove();
 if(!d.moved)return;
 blockClick=true;setTimeout(()=>blockClick=false,100);
 if(e.type==='pointercancel')return;
 const w=d.panel||openPanel(d.grip.dataset.launch,null,{x:e.clientX-d.box.left,y:e.clientY-d.box.top});
 if(d.snap)fit(w,d.snap);else{storePanel(w);deskSync()}
}
document.addEventListener('pointerdown',beginDrag);
document.addEventListener('pointermove',moving,{passive:false});
document.addEventListener('pointerup',endDrag);
document.addEventListener('pointercancel',endDrag);
window.addEventListener('blur',()=>{if(drag)endDrag({pointerId:drag.p,type:'pointercancel'})});
window.addEventListener('message',e=>{
 if(!e.data?.deskMessage)return;
 const w=[...views.values()].find(v=>v.id!=='controller'&&v.frame&&e.source===v.frame.contentWindow);
 if(!w)return;
 const d=e.data;
 if(d.action==='selectSource'&&w.id==='files'&&typeof d.key==='string')w.fromGuide?.(d.key);
 if(d.action==='ready'){
  w.ready=true;
  if(w.id==='atlas')signalDesk();
  if(w.pending){post(w,'route',{state:w.pending});w.pending=null}
 }
 if(d.action==='open'&&known(d.dest))openPanel(d.dest,d.state);
 if(d.action==='minimize')minimize(w);
 if(d.action==='focus'&&activeWindow()!==w&&!w.hidden)focusPanel(w);
 if(d.action==='context'&&w.id!=='atlas'&&views.has('atlas'))post(views.get('atlas'),'context',{node:d.node})
});
