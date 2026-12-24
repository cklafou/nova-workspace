// @nova: Route the embedded guide's navigation to sibling windows. Only the desk owns the socket.
const deskId='__DESK_ROUTE__';
function tellDesk(action,extra={}){
 parent.postMessage({deskMessage:true,action,...extra},'*')
}
function deskTarget(page){
 const dest={atlas:'atlas',walk:'walk',map:'files',past:'past',team:'team',baseline:'baseline',future:'future',studio:'studio',home:'guide'}[page];
 if(!dest||dest===deskId)return false;
 stopWalk();stopObs();stopMedia();closeDialog();
 let state={};
 if(dest==='files')state={key:focusPath};
 if(dest==='walk')state={tour,cursor,variant};
 if(dest==='atlas')state={mode:obs.mode,selected:obs.selected,example:obs.example,pos:obs.pos};
 if(dest==='team')state={brief};
 if(dest==='future')state={phase};
 tellDesk('open',{dest,state});return true
}
function deskRoute(state={}){
 const page={guide:'home',atlas:'atlas',files:'map',walk:'walk',past:'past',team:'team',baseline:'baseline',future:'future',studio:'studio'}[deskId];
 if(page==='map'&&typeof state.key==='string'&&Object.hasOwn(catalog,state.key)){
  query='';fileFilter='';return jump3(state.key)
 }
 if(page==='walk'&&traces[state.tour]){
  const at=variants(state.tour)[state.variant]?.[1]?.[state.cursor];
  if(at!==undefined)return selectTour(state.tour,at,state.variant)
 }
 if(page==='team'&&pathsAhead[state.brief])brief=state.brief;
 if(page==='future'&&pathsAhead[state.phase])phase=state.phase;
 if(page==='atlas'){
  if(Object.hasOwn(obsNodes,state.selected))obs.selected=state.selected;
  if(['queue','correct','skip'].includes(state.example))obs.example=state.example;
  if(['replay','explore','live'].includes(state.mode))obs.mode=state.mode;
  if(state.mode==='replay'){obs.sample=true;obs.pos=Math.max(0,Math.min(Number(state.pos)||0,sampleObs().length-1))}
 }
 navigate(page);
 if(page==='atlas'&&state.play&&!calm)playObs()
}
let lastSessionDesk=null;
window.addEventListener('message',e=>{
 if(e.source!==parent||!e.data?.toGuide)return;
 const d=e.data;
 if(d.action==='selectSource'&&deskId==='files')return tellDesk('selectSource',{key:focusPath});
 if(d.action==='route')return deskRoute(d.state);
 if(d.action==='pause'){stopWalk();stopObs();stopMedia();if(cur==='atlas')paintObs();return}
 if(d.action==='context'&&deskId==='atlas'&&obs.mode==='explore'&&Object.hasOwn(obsNodes,d.node)){obs.selected=d.node;paintObs()}
 if(d.action==='signal'&&deskId==='atlas'){
  const reset=d.epoch!==lastSessionDesk;
  if(reset){
   obs.frozen=null;obs.replay=[];obs.sample=true;stopObs();obs.pos=0;lastSessionDesk=d.epoch
  }
  obs.linked=d.linked;obs.status=d.status;obs.notice=d.notice||'';
  signalsObs.chatOnly=d.chatOnly;signalsObs.events=d.events;signalsObs.omitted=d.omitted;
  if(cur==='atlas'&&(reset||obs.mode==='live'&&!obs.frozen))paintObs();
  clearTimeout(obs.fade);obs.fade=setTimeout(()=>$$('.echoObs').forEach(el=>el.classList.remove('echoObs')),2700)
 }
});
document.addEventListener('click',event=>{
 const b=event.target.closest('button');if(!b)return;
 const a=b.dataset.ob;
 if(['connect','connection','disconnect','clearAll'].includes(a)){
  event.preventDefault();event.stopImmediatePropagation();tellDesk('open',{dest:'chat'});return
 }
 if(deskId==='guide'&&a==='demo'){
  event.preventDefault();event.stopImmediatePropagation();tellDesk('open',{dest:'atlas',state:{mode:'replay',play:true}});return
 }
},true);
document.addEventListener('keydown',event=>{if(event.key==='Escape'&&!modal.open)tellDesk('minimize')});
document.addEventListener('pointerdown',()=>tellDesk('focus'),true);
deskRoute();
tellDesk('ready');
