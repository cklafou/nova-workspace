// @nova: Keep chat, playback, static exploration and their evidence visibly separate.
function replayListObs(){
 const all=itemsObs(),x=activeObs();
 return `<div class="obsInside"><div class="split">${tag(obs.sample?'Simulated example':'Captured this session')}${obsButton('Reset','restart','link')}</div>
 <h2>${obs.sample?'Actually, make it five.':'Session receipts'}</h2>
 <p>${obs.sample?'Follow a mid-reply correction. Switch the ending to compare outcomes.':'A frozen sequence from this tab. Playback sends nothing to Nova.'}</p>
 <div class="obsOptions">${obs.sample?[['correct','Corrected'],['queue','Too late'],['skip','No check']].map(([k,t])=>obsButton(t,'case-'+k,'chip','aria-pressed="'+(obs.example===k)+'"')).join(''):''}</div></div>
 <div class="obsSteps">${rowsObs(all,x)}</div>
 <div class="obsInside">${obs.sample?(signalsObs.events.length?obsButton('Replay my session '+next,'captured','link'):'<small>Press ← or → to step. Space plays or pauses.</small>'):obsButton('Try the example '+next,'demo','link')}</div>`
}
function rowsObs(all,active){
 return all.map((x,i)=>{
  const k=obsStep[x.step][0],tone=x.warning?'#ff969e':obsNodes[k][3];
  return obsButton('<span class="obsNum">'+pad(x.num)+'</span><span><b>'+esc(x.title)+'</b><small>'+esc(x.wire)+(x.at?' · '+new Date(x.at).toLocaleTimeString([], {hour12:false}):'')+'</small></span>'+nodeIconObs(k,17),'seek-'+i,'obsStep','style="--t:'+tone+'" aria-pressed="'+(x===active)+'"')
 }).join('')
}
function exploreListObs(){
 const [label,,,tone,file]=obsNodes[obs.selected],group=[file,...(obs.selected==='runtime'?[loop3,model3,wake3]:obs.selected==='turn'?[obsResponse,pending3]:obs.selected==='witness'?[audit3,proof3]:obs.selected==='chat'?[obsResponse,genBase+'faces/nova_chat/static/workspace.js']:obs.selected==='control'?[obsBase+'observatory.js',obsBase+'controls.js',obsBase+'signals.js']:[])];
 const refs=(deep3[file].refs||[]).map(([k])=>k);
 const files=[...new Set([...group,...refs])].filter(k=>deep3[k]&&deep3[k].type!=='Folder').slice(0,6);
 return `<div class="obsInside" style="--t:${tone}">${tag('Component &nbsp; / &nbsp; '+pad(1+obsNames.indexOf(obs.selected)))}
 <h2>${label}</h2><p>${obsNodes[obs.selected][6]}</p><div class="obsOptions">${obsButton('Trace a reply '+next,'demo','btn mainBtn')}</div>
 <div class="obsFiles">${files.map((k,i)=>fileBtn(k,'<b>'+esc(leafName(k))+tiny+'</b><span>'+esc(i===0?'Start here':testName3(k)?'Development test':group.includes(k)?'Related implementation':'Referenced by '+leafName(file))+'</span>','obsFile')).join('')}</div>
 <small>The reference describes the reviewed source at 8edc2c3746. Select a file to explore its functions, decisions and tests.</small></div>`
}
function chatObs(){
 return `<div class="obsChat"><div class="split"><h2>Conversation</h2>${obsButton('Disconnect','disconnect','link','id="obsDisconnect"')}</div>
 <div id="obsLines" tabindex="0" role="log" aria-label="Conversation since connecting"></div>
 <form id="obsForm"><label for="obsInput">Message Nova</label><textarea id="obsInput" maxlength="6000" rows="2" placeholder="Type here to talk to Nova…" disabled>${esc(obs.draft)}</textarea><div class="split"><small id="obsHint"></small><button type="submit" id="obsSend" class="btn mainBtn" disabled>Send ${next}</button></div></form></div>`
}
function sideLiveObs(){
 if(!obs.linked){
  return `<div class="obsInside"><div class="eyebrowObs">Local NovaChat</div><h2>${obs.status==='Connecting'?'Connecting…':'Bring Atlas online'}</h2>
  <p>Start Nova normally on Cole-PC, then connect here. This uses the active conversation at <code>127.0.0.1:8765</code>.</p>
  <p>Atlas shows new activity only. Messages you send go to the real conversation. Playback never sends anything.</p>
  ${obs.notice?'<p role="status" class="obsWarning">'+esc(obs.notice)+'</p>':''}
  <div class="row">${obs.status==='Connecting'?obsButton('Cancel','disconnect'):obsButton('Connect to NovaChat','connect','btn mainBtn')}${obsButton('Play offline','demo')}</div>
  ${signalsObs.events.length?'<div class="row obsPath">'+obsButton('Replay last session '+tiny,'captured','link')+obsButton('Clear session','clearAll','link')+'</div>':''}</div>`
 }
 const set=itemsObs();
 return `<div class="obsInside slimObs"><div class="split">${tag(signalsObs.chatOnly?'Controller only':'Current conversation')}${obsButton('Connection '+tiny,'connection','link')}</div>
 <p>${esc(obs.notice||(signalsObs.chatOnly?'Nova is off. Reconnect after starting the full stack.':'Only new events from this conversation appear here.'))}</p>${signalsObs.omitted?'<small>Keeping the latest 160 receipts in memory.</small>':''}</div>
 ${set.length?'<div class="obsSteps obsLiveSteps">'+rowsObs(set,activeObs())+'</div>':''}`
}
function transportObs(){
 const list=itemsObs(),n=list.length;
 if(obs.mode==='explore'||(obs.mode==='live'&&!obs.linked&&!n))return '';
 if(obs.mode==='live'&&!obs.frozen)return '<div class="obsBar">'+obsButton(ic('pause',17)+' Pause map','freeze','btn',n?'':'disabled')+obsButton(ic('clock',16)+' Replay session','captured','link',n?'':'disabled')+'</div>';
 return `<div class="obsBar"><div class="row">${obsButton(back,'back','round','aria-label="Previous receipt" '+(!obs.pos?'disabled':''))}
 ${obsButton(ic(obs.playing?'pause':'play',17),'play','round onObs','aria-label="'+(obs.playing?'Pause':'Play')+'"')}
 ${obsButton(next,'next','round','aria-label="Next receipt" '+(obs.pos>=n-1?'disabled':''))}</div>
 <input id="seekObs" type="range" aria-label="Replay position" min="0" max="${Math.max(0,n-1)}" value="${obs.pos}">
 <span>${obs.pos+1} / ${n}</span>${obs.mode==='live'?obsButton('Catch up','thaw','link'):obsButton(obs.speed+'×','speed','chip','aria-label="Change playback speed"')}</div>`
}
function paintObs(sliding=false){
 document.body.dataset.view=obs.mode;document.body.dataset.linked=String(obs.linked);
 orbitObs();
 if(cur!=='atlas'||!$('#obsSide'))return;
 const f=document.activeElement?.dataset?.ob,open=$('#obsInspector details')?.open;
 const current=$('#obsSide .obsSteps'),oldTop=current?.scrollTop||0;
 $('#obsSummary').innerHTML=obs.mode==='explore'?'Choose a component. Follow it into a file, then step through a function.':obs.mode==='replay'?(obs.sample?'A guided example. No connection or messages are needed.':'Replaying a snapshot of receipts from this tab.'):(obs.frozen?'The map is paused. New receipts and chat continue to arrive.':'Follow a conversation from input to delivery. Only reported events light up.');
 $('#obsChart').innerHTML=mapObs();
 if(!sliding)$('#obsTransport').innerHTML=transportObs();
 else{
  $('#obsTransport .obsBar>span').textContent=(obs.pos+1)+' / '+itemsObs().length;
  $('#obsTransport [data-ob=back]').disabled=!obs.pos;$('#obsTransport [data-ob=next]').disabled=obs.pos===itemsObs().length-1;
  const play=$('#obsTransport [data-ob=play]');play.innerHTML=ic('play',17);play.setAttribute('aria-label','Play')
 }
 $('#obsInspector').innerHTML=inspectorObs();
 if(open&&$('#obsInspector details'))$('#obsInspector details').open=true;
 $('#obsSide').innerHTML=obs.mode==='explore'?exploreListObs():obs.mode==='replay'?replayListObs():sideLiveObs();
 const steps=$('.obsSteps'),act=$('.obsStep[aria-pressed=true]');
 if(steps&&act){steps.scrollTop=oldTop;if(act.offsetTop<steps.scrollTop||act.offsetTop+act.offsetHeight>steps.scrollTop+steps.clientHeight)steps.scrollTop=act.offsetTop-steps.clientHeight*.42}
 if(f&&document.activeElement===document.body)$$('[data-ob]').find(b=>b.dataset.ob===f&&!b.disabled)?.focus({preventScroll:true});
 if(obs.mode==='live')renderChatObs()
}
function renderChatObs(){
 const lines=$('#obsLines');if(!lines)return;
 const can=obs.linked&&!signalsObs.chatOnly&&!!signalsObs.session,box=$('#obsInput'),following=lines.scrollTop+lines.clientHeight>=lines.scrollHeight-24;
 $('.obsChat').hidden=!obs.linked;box.disabled=!can;$('#obsSend').disabled=!can||!box.value.trim();
 $('#obsHint').textContent=can?'Active NovaChat speaker · Enter to send':'No active conversation';
 if(lines.dataset.counter!==signalsObs.sequence+':'+signalsObs.lines.length){
  lines.dataset.counter=signalsObs.sequence+':'+signalsObs.lines.length;
  lines.innerHTML=signalsObs.lines.map(m=>'<div class="obsBubble"><b>'+esc(m.author)+'</b><div>'+esc(m.content)+'</div></div>').join('')||'<small>Waiting for a new message. Earlier history stays in NovaChat.</small>';
  if(following)lines.scrollTop=lines.scrollHeight
 }
}
function stopObs(){
 if(obs.playing)clearInterval(obs.playing);obs.playing=null
}
function setObsPos(i,sliding=false){
 obs.pin='';obs.pos=Math.max(0,Math.min(itemsObs().length-1,i));
 if(obs.pos>=itemsObs().length-1)stopObs();
 paintObs(sliding);mountVisitObs()
}
function playObs(){
 if(obs.playing){stopObs();paintObs();return}
 if(obs.pos>=itemsObs().length-1)obs.pos=0;
 obs.playing=setInterval(()=>{if(modal.open||document.hidden){stopObs();paintObs()}else setObsPos(obs.pos+1)},3500/obs.speed);
 paintObs()
}
function modeObs(mode,reset=false){
 stopObs();obs.pin='';obs.mode=mode;
 obs.frozen=null;
 if(reset){obs.pos=0;obs.sample=true;obs.example='correct'}
 if(mode==='replay'&&obs.pos>=itemsObs().length)obs.pos=0;
 navigate('atlas')
}
function reportObs(message=''){
 obs.notice=message;
 if(cur==='atlas'&&obs.mode==='live')paintObs();else orbitObs()
}
function disconnectObs(reason='Disconnected. You can replay receipts until you clear this tab or reconnect.'){
 const ws=obs.socket;obs.socket=null;
 if(ws){clearTimeout(ws.watchdog);ws.close()}
 obs.status='Offline';obs.linked=false;obs.draft='';if($('#obsInput'))$('#obsInput').value='';
 reportObs(reason)
}
function connectObs(){
 if(obs.socket)return;
 if(!['file:','http:','https:'].includes(location.protocol)||location.protocol!=='file:'&&!['127.0.0.1','localhost','[::1]'].includes(location.hostname)){
  reportObs('Open the downloaded HTML on Cole-PC to connect. Remote pages cannot connect.');return
 }
 obs.status='Connecting';reportObs();
 let ws;
 try{ws=new WebSocket('ws://127.0.0.1:8765/ws')}catch{disconnectObs('The browser blocked this connection. Open the downloaded copy locally.');return}
 obs.socket=ws;
 ws.watchdog=setTimeout(()=>{if(obs.socket===ws&&!obs.linked)disconnectObs('No NovaChat handshake. Check the local server, then retry.')},8800);
 ws.onclose=()=>{if(ws===obs.socket)disconnectObs('Local chat is unavailable. Start Nova on Cole-PC, then reconnect. Messages are never resent automatically.')};
 ws.onerror=()=>{if(ws===obs.socket)disconnectObs('Could not reach NovaChat. Check that it is running locally and that your browser permits local connections.')};
 ws.onmessage=e=>{
  if(obs.socket!==ws||typeof e.data!=='string')return;
  let d;try{d=JSON.parse(e.data)}catch{return}
  if(!d||typeof d!=='object')return;
  if(d.type==='sessions_init'||(d.type==='session_switched'&&obs.linked)){
   clearTimeout(ws.watchdog);signalsObs.accept(d);
   obs.linked=true;obs.status=signalsObs.chatOnly?'Chat only':'Connected';
   obs.frozen=null;obs.replay=[];obs.pin='';obs.draft='';if(obs.mode==='live')stopObs();
   if($('#obsInput'))$('#obsInput').value='';
   if($('#obsLines'))delete $('#obsLines').dataset.counter;
   if(!obs.sample){obs.sample=true;obs.pos=0;stopObs();if(cur==='atlas'&&obs.mode==='replay')paintObs()}
   reportObs(d.type==='session_switched'?'Conversation changed. The previous trace and draft were cleared.':'');return
  }
  if(d.type==='error'&&d.chat_only){disconnectObs('The controller is changing state. Reconnect when ready.');return}
  if(!obs.linked||!signalsObs.accept(d))return;
  clearTimeout(obs.fade);obs.fade=setTimeout(()=>$$('.echoObs').forEach(b=>b.classList.remove('echoObs')),2700);
  if(obs.mode==='live'&&cur==='atlas'){
   if(obs.frozen){renderChatObs();orbitObs()}else paintObs()
  }else orbitObs()
 }
}
function mountObs(){
 if(cur==='atlas'&&obs.mode==='explore')obs.pin='';
 if(cur==='home'){
  const c=$('#skyObs');if(!obs.sky){paintSky(c);obs.sky=c}else if(c)c.replaceWith(obs.sky)
 }
 orbitObs();
 if(cur==='atlas')paintObs();
 if(cur==='map'&&obs.returnMode){
  const head=$('.infoHead3>.row');if(head)head.insertAdjacentHTML('afterbegin',obsButton(back+' Atlas','return-atlas','link'))
 }
 if(cur!=='home'){
  const label=cur==='map'?leafName(focusPath):cur==='walk'?titleCase[tour]:cur==='atlas'?'Atlas':chapters[cur]||contextObs()[1];
  obs.recent={page:cur,label,key:cur==='map'?focusPath:'',tour,variant,cursor,time,selected:obs.selected,mode:obs.mode==='replay'&&obs.sample?'replay':'explore',example:obs.example,pos:obs.pos};
  save('obsVisit',obs.recent)
 }
}
function beforeObs(page){
 if(cur==='atlas'){
  stopObs();obs.returnMode=obs.mode;
  if(obs.mode==='live'&&page==='map'&&!obs.frozen&&signalsObs.events.length)freezeObs()
 }
 if(cur==='map'||cur==='walk'||cur==='atlas')mountVisitObs()
}
function mountVisitObs(){
 const v=obs.recent;
 if(v?.page!==cur)return;
 if(cur==='walk')Object.assign(v,{tour,variant,cursor});
 if(cur==='atlas')Object.assign(v,{selected:obs.selected,mode:obs.mode==='replay'&&obs.sample?'replay':'explore',example:obs.example,pos:obs.pos});
 save('obsVisit',v)
}
function resumeObs(){
 const r=obs.recent;if(!r)return;
 if(r.page==='map'&&Object.hasOwn(deep3,r.key))return jump3(r.key);
 if(r.page==='walk'&&traces[r.tour]&&variants(r.tour)[r.variant]?.[1][r.cursor]!==undefined)return selectTour(r.tour,variants(r.tour)[r.variant][1][r.cursor],r.variant);
 if(r.page==='atlas'){
  if(Object.hasOwn(obsNodes,r.selected))obs.selected=r.selected;
  if(['correct','skip','queue'].includes(r.example))obs.example=r.example;
  obs.sample=true;obs.pos=Math.max(0,Math.min(sampleObs().length-1,parseInt(r.pos)||0));
  return modeObs(r.mode==='replay'?'replay':'explore')
 }
 if(r.page==='past'&&moments[r.time])time=r.time;
 navigate(Object.hasOwn({...chapters,baseline:1,future:1},r.page)?r.page:'home')
}
function freezeObs(pos=signalsObs.events.length-1){
 if(!signalsObs.events.length)return;
 obs.frozen=signalsObs.events.slice();setObsPos(pos)
}
function obsAction(a){
 if(a.startsWith('node-')){
  const k=a.slice(5);if(!Object.hasOwn(obsNodes,k))return;
  if(obs.mode==='explore')obs.selected=k;
  else{if(obs.mode==='live'&&!obs.frozen&&signalsObs.events.length)freezeObs();stopObs();obs.pin=k}
  paintObs();mountVisitObs();if(innerWidth<860)$('#obsInspector')?.scrollIntoView({block:'nearest'});return
 }
 if(a.startsWith('seek-')){
  const i=+a.slice(5);stopObs();
  if(obs.mode==='live'&&!obs.frozen)freezeObs(i);else setObsPos(i);return
 }
 if(a.startsWith('case-')){
  stopObs();obs.example=a.slice(5);setObsPos(0);return
 }
 switch(a){
 case 'resume':return resumeObs();
 case 'random':{
  const routes=[()=>jump3(pending3),()=>jump3(wake3),()=>jump3(proof3),()=>jump3(serve3),()=>selectTour(4),()=>jump3(store3),()=>show('quiz'),()=>selectTour(5)];
  let i=Math.floor(Math.random()*routes.length);if(i===obs.last)i=(i+1)%routes.length;obs.last=i;return routes[i]()
 }
 case 'history':navigate('past');{const el=$('.forks3');if(el){el.open=true;el.scrollIntoView({block:'start'})}}return;
 case 'first':return jump3(pending3);
 case 'expand':{
  if(cur==='atlas'){window.scrollTo(0,0);return}
  const k=contextObs()[0];if(k)obs.selected=k;
  return modeObs('explore')
 }
 case 'explore':case 'live':case 'replay':return modeObs(a);
 case 'demo':case 'again':modeObs('replay',true);if(!calm)playObs();return;
 case 'return-atlas':obs.mode=obs.returnMode||'explore';navigate('atlas');return;
 case 'captured':if(signalsObs.events.length){obs.replay=signalsObs.events.slice();obs.pos=0;obs.sample=false;modeObs('replay')}return;
 case 'unpin':obs.pin='';paintObs();return;
 case 'play':return playObs();
 case 'back':case 'next':case 'restart':stopObs();setObsPos(a==='restart'?0:obs.pos+(a==='next'?1:-1));return;
 case 'speed':{const on=!!obs.playing;stopObs();obs.speed=obs.speed===1?2:obs.speed===2?.5:1;if(on)playObs();else paintObs();return}
 case 'freeze':return freezeObs();
 case 'thaw':stopObs();obs.frozen=null;obs.pin='';paintObs();return;
 case 'connect':return connectObs();
 case 'disconnect':closeDialog();disconnectObs();return;
 case 'connection':
  if(!obs.linked)return modeObs('live');
  popup('Connection','Local NovaChat','<p>This tab is attached to the active conversation. It keeps up to 160 recent events and 30 messages in memory. Only the Send button or Enter sends text. Disconnect leaves the trace available until you clear it or close this page.</p><div class="row">'+obsButton('View live','live','btn mainBtn')+obsButton('Disconnect','disconnect')+obsButton('Clear and disconnect','clearAll')+'</div>');return;
 case 'clearAll':
  closeDialog();signalsObs.reset();obs.replay=[];obs.frozen=null;obs.sample=true;obs.pos=0;stopObs();disconnectObs('Session data cleared.');if(cur==='atlas')paintObs();return;
 case 'help':
  stopObs();paintObs();popup('Atlas','Reading the map','<p>Solid lines show how components relate. The bright ring marks the selected component. In Live and Replay a dotted arc connects consecutive receipts, not every function call. Selecting a node pauses the map.</p><p><b>Explore</b> follows the source snapshot. <b>Live</b> follows events from one local conversation. <b>Replay</b> uses a clearly marked example or a frozen copy of this tab’s receipts.</p><p>NovaChat reports Witness outcomes on delivery receipts. Atlas cannot observe every intermediate draft or infer a verdict from delivery alone. Pausing the view leaves Nova running.</p>');return;
 case 'more':
  popup('Observatory','More to explore','<div class="obsMore">'+fileBtn(obsBase.slice(0,-1),'<b>Inside Observatory '+tiny+'</b><span>See how Atlas and Replay work</span>','obsFile')+[['baseline','Readiness','What works and what still needs proof'],['future','Next moves','Open experiments and handoffs'],['team','Workshop','Prepare a brief for Codex and Claude'],...(media?[['studio','Studio','Voice and avatar studies']]:[])].map(([k,t,d])=>go(k,'<b>'+t+tiny+'</b><span>'+d+'</span>','obsFile')).join('')+'</div>');return
 }
}
document.addEventListener('click',e=>{
 const b=e.target.closest('button');if(!b)return;
 const a=b.dataset.ob;
 if(a){if(modal.open)closeDialog();obsAction(a);return}
 if(cur==='atlas'&&obs.playing&&!b.matches('[data-go=atlas]')){stopObs();paintObs()}
 if(cur==='atlas'&&obs.mode==='live'&&!obs.frozen&&b.hasAttribute('data-view3'))freezeObs();
 if(cur==='map')orbitObs()
});
document.addEventListener('submit',e=>{
 if(e.target.id!=='obsForm')return;
 e.preventDefault();
 const box=$('#obsInput'),text=box.value.trim(),s=obs.socket;
 if(!text||!obs.linked||!signalsObs.session||signalsObs.chatOnly||s?.readyState!==1)return;
 const id=Array.from(crypto.getRandomValues(new Uint32Array(4)),i=>i.toString(16).padStart(8,'0')).join('');
 try{s.send(JSON.stringify({type:'message',content:text,request_id:id,register:'text'}))}
 catch{reportObs('Send failed. Check the conversation before retrying.');return}
 signalsObs.remember(signalsObs.requests,id,{});obs.draft='';box.value='';box.focus();renderChatObs();reportObs()
});
document.addEventListener('input',e=>{
 if(e.target.id==='obsInput'){obs.draft=e.target.value;$('#obsSend').disabled=!obs.draft.trim()||!obs.linked}
 if(e.target.id==='seekObs'){const n=+e.target.value;stopObs();setObsPos(n,true)}
});
document.addEventListener('keydown',e=>{
 if(cur!=='atlas'||modal.open||e.isComposing)return;
 if(e.target.id==='obsInput'&&e.key==='Enter'&&!e.shiftKey){e.preventDefault();$('#obsForm').requestSubmit();return}
 if(e.target.closest('input,textarea,select,summary,a')||e.altKey||e.ctrlKey||e.metaKey)return;
 if(obs.mode!=='replay'&&!obs.frozen)return;
 if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();obsAction(e.key==='ArrowLeft'?'back':'next')}
 if(e.code==='Space'&&!e.target.closest('button')){e.preventDefault();playObs()}
});
window.addEventListener('pagehide',()=>{mountVisitObs();stopObs();if(obs.socket)disconnectObs('Reconnect to follow new events.')});
document.addEventListener('visibilitychange',()=>{if(document.hidden){mountVisitObs();if(obs.playing){stopObs();paintObs()}}});
