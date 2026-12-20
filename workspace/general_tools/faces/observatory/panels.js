// @nova: Keep a single NovaChat conversation active across tools and refresh local Orient documents without losing the reader's place.
const feed=new ObsSignals();
const obs={linked:false,draft:'',epoch:0,notice:'',socket:null,speaker:'',people:[],busy:false};
let statusRequest=0;
async function apiDesk(path,revision=''){
 if(!localDesk)throw new Error('offline');
 const r=await fetch(path,{method:path==='/open-chat'?'POST':'GET',headers:{'X-Observatory':keyDesk,'X-Revision':revision},cache:'no-store',signal:AbortSignal.timeout(5500)});
 if(!r.ok)throw new Error('unavailable');
 return r.json()
}
async function refreshStatus(start=false){
 if(!start&&obs.launch&&chatState==='starting'&&obs.sendingStart)return;
 if(start)obs.sendingStart=true;
 const n=++statusRequest;
 if(localDesk){
  try{
   const {state}=await apiDesk(start?'/open-chat':'/chat');
   if(start)obs.sendingStart=false;
   if(n!==statusRequest)return;
   chatState=state;
   if(['starting','powering','stopping'].includes(state))setTimeout(()=>{if(statusRequest===n)refreshStatus()},1600);
   if(obs.launch&&['available','controller'].includes(state)){
    obs.launch=false;
    if(views.has('chat')&&!views.get('chat').hidden)openPanel('controller')
   }
   if(state!=='starting')obs.launch=false
  }catch{if(start)obs.sendingStart=false;if(n!==statusRequest)return;chatState='lost';obs.launch=false}
 }
 renderDeskChat()
}
function setSpeakers(data){
 if(!Array.isArray(data?.users)||!data.users.includes(data.active)||typeof data.active!=='string')return;
 obs.people=data.users.filter(s=>typeof s==='string'&&s.trim()&&s.length<=32);
 if(!obs.people.includes(data.active))return;
 obs.speaker=data.active;
 const select=$('#whoDesk');if(!select)return;
 select.replaceChildren(...obs.people.map(name=>new Option(name,name)));
 select.value=obs.speaker;
 renderDeskChat()
}
function signalDesk(){
 const w=views.get('atlas');if(!w)return;
 post(w,'signal',{epoch:obs.epoch,events:feed.events,omitted:feed.omitted,linked:obs.linked,
  chatOnly:feed.chatOnly,status:obs.linked?'Connected':'Offline',notice:obs.notice})
}
function fullChat(w){
 w.surface.classList.add('fullCtrl');
 if(localDesk&&!['controller','available'].includes(chatState)&&!obs.linked){
  w.surface.innerHTML='<div class="panelEmpty"><h2>NovaChat needs its local server</h2><button data-launch="chat" class="pill">Open NovaChat</button></div>';
  return
 }
 w.surface.innerHTML='<div class="frameHelp"><span>Original NovaChat</span><a rel="noreferrer noopener" target="_blank" href="http://127.0.0.1:8765/">Open separately '+icon('go',16)+'</a></div>';
 const f=document.createElement('iframe');f.title='Original NovaChat controller';f.src='http://127.0.0.1:8765/';f.referrerPolicy='no-referrer';
 w.frame=f;w.surface.append(f);
 if(!small())fit(w,'max',false)
}
function makeChat(w){
 w.surface.classList.add('chatPane');
 w.surface.innerHTML=`<div class="chatTop"><div id="chatTools"></div><div id="chatNotice" role="status"></div></div>
 <div id="obsLines" role="log" aria-label="Messages" tabindex="0"></div>
 <form id="compose"><div class="sendAs" hidden><label for="whoDesk">Send as</label><select id="whoDesk" aria-label="Send as" title="Choose a speaker for this chat window"></select><span id="replyStatus" role="status"></span></div><textarea rows="2" aria-label="Message Nova" id="obsInput" maxlength="6000" placeholder="Message Nova…" disabled></textarea>
 <div class="formTools"><span id="sendInfo">Connect to send</span><button id="obsSend" class="pill" disabled>Send ${icon('send',18)}</button></div></form>`;
 const box=$('#obsInput');box.value=obs.draft;
 $('#whoDesk').onchange=e=>{obs.speaker=e.target.value};
 box.oninput=()=>{obs.draft=box.value;$('#obsSend').disabled=box.disabled||!box.value.trim()};
 box.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();$('#compose').requestSubmit()}};
 $('#compose').onsubmit=e=>{
  e.preventDefault();const text=box.value.trim(),s=obs.socket;
  if(box.disabled||!obs.linked||!text||s?.readyState!==1||!feed.session||feed.chatOnly)return;
  const id=Array.from(crypto.getRandomValues(new Uint32Array(4)),n=>n.toString(16).padStart(8,'0')).join('');
  try{s.send(JSON.stringify({type:'message',request_id:id,content:text,register:'text',speaker:obs.speaker||undefined}))}
  catch{obs.notice='Send failed. Check NovaChat before retrying.';renderDeskChat();return}
  feed.remember(feed.requests,id,{});obs.draft='';box.value='';box.focus();obs.notice='Waiting for NovaChat to confirm receipt…';renderDeskChat()
 };
 renderDeskChat()
}
function renderDeskChat(){
 const {linked,socket}=obs,mode=linked?(feed.chatOnly?'controller':'connected'):socket?'connecting':chatState;
 const labels={checking:'Checking',connected:'Connected',connecting:'Connecting',controller:'Controller only',available:'Available',lost:'Local link lost',offline:'Offline',busy:'Unavailable',starting:'Starting',powering:'Starting Nova',stopping:'Stopping Nova',error:'Start failed'};
 $('#state span').textContent='NovaChat · '+(labels[mode]||'Offline');
 $('#state').dataset.online=linked?'on':'off';
 let full=views.get('controller');if(full&&!full.frame&&(linked||['controller','available'].includes(chatState)))fullChat(full);
 const w=views.get('chat');if(!w)return;
 const button=(id,t,cls='pill')=>'<button data-chat="'+id+'" class="'+cls+'">'+t+'</button>';
 const tools=$('#chatTools'),lines=$('#obsLines'),box=$('#obsInput');
 const active=linked&&!feed.chatOnly&&feed.session;
 const fullBtn='<button data-launch="controller" class="subtle">Full NovaChat '+icon('go',16)+'</button>';
 const toolsHTML=(linked?button('disconnect','Disconnect','subtle'):socket?button('disconnect','Cancel','subtle'):'')+
 ((linked||!localDesk||['controller','available'].includes(chatState))?fullBtn:'')+button('pair',icon('arrange',18)+' Chat + Atlas','subtle')+(!socket&&feed.events.length?button('clear','Clear trace','subtle'):'');
 if(w.tools!==toolsHTML){tools.innerHTML=toolsHTML;w.tools=toolsHTML}
 $('#chatNotice').textContent=obs.notice;
 const waiting=localDesk&&active&&!obs.speaker;
 $('.sendAs').hidden=!active;
 $('#whoDesk').hidden=!obs.speaker;$('.sendAs label').hidden=!obs.speaker;
 $('#replyStatus').textContent=obs.busy?'Nova is replying…':waiting?'Checking speaker…':!obs.speaker?'Using the active speaker in Full NovaChat':'';
 box.disabled=!active||!!waiting;$('#obsSend').disabled=box.disabled||!box.value.trim();
 $('#sendInfo').textContent=active?'Enter sends · Shift + Enter adds a line':'Connect to send';
 const key=[mode,feed.sequence,obs.epoch,linked,feed.session].join('|');
 if(w.last===key)return;w.last=key;
 const follow=lines.scrollTop+lines.clientHeight>=lines.scrollHeight-30;
 let heading='',desc='',action='';
 if(linked&&active){
  heading='Ready for a message';desc='You’re in the active NovaChat conversation. New messages appear here. Open Full NovaChat for earlier history and widgets.'
 }else if(mode==='connecting'||mode==='checking'||mode==='starting'){
  heading=mode==='starting'?'Opening the controller…':'Checking NovaChat…';desc='No messages will be sent automatically.'
 }else if(mode==='powering'||mode==='stopping'){
  heading=mode==='powering'?'Starting Nova…':'Stopping Nova…';
  desc='The controller is reconnecting. This window will update automatically.'
 }else if(mode==='controller'){
  heading='Nova is switched off';desc='Open the controller for widgets and collaboration. Use the power button in Conversation to start Nova when you’re ready.';
  action='<button data-launch="controller" class="pill">Open full controller '+icon('go',18)+'</button>'+button('retry','Check again','subtle')
 }else if(mode==='lost'){
  heading='The desktop service closed';desc='Reopen Observatory.cmd to restore local controls. You can still connect to an already running chat.';action=button('connect','Connect to NovaChat')
 }else if(localDesk&&['offline','error','busy'].includes(mode)){
  heading=mode==='busy'?'Couldn’t verify the controller':mode==='error'?'NovaChat could not start':'NovaChat is off';
  desc=mode==='busy'?'Another service may be using the chat port. Check the existing NovaChat window.':'Start the controller here. Its own window may open too. In Conversation, use the power button when you’re ready to start Nova.';
  action=(mode==='busy'?'':button('start','Start NovaChat '+icon('arrow',18)))+button('retry','Check again','subtle')
 }else{
  heading=linked?'No active session':'Talk to Nova';
  desc=linked?'Select a conversation in Full NovaChat.':localDesk?'Connect to the active conversation on this PC. Earlier messages stay in Full NovaChat.':'Start NovaChat on this PC, then connect to its active conversation. Observatory.cmd also provides local launch controls.';
  action=linked?fullBtn:button('connect','Connect to NovaChat '+icon('arrow',18))
 }
 const msg=feed.lines.map(m=>'<div class="bubble"><b>'+safe(m.author)+'</b><div>'+safe(m.content)+'</div></div>').join('');
 lines.innerHTML=(active&&msg?'':`<section class="panelEmpty"><div class="disc">${icon('chat',32)}</div><h2>${heading}</h2><p>${desc}</p><div class="actionsDesk">${action}</div></section>`)+(linked?msg:'');
 if(follow)lines.scrollTop=lines.scrollHeight
}
function disconnectDesk(notice='Disconnected.'){
 const ws=obs.socket;obs.socket=null;obs.linked=false;obs.notice=notice;obs.busy=false;obs.people=[];obs.speaker='';
 if(ws){clearTimeout(ws.timer);ws.close()}
 signalDesk();renderDeskChat()
}
function connectDesk(){
 if(obs.socket)return;
 if(!localDesk&&location.protocol!=='file:'){obs.notice='Connect from the local launcher or the downloaded file.';renderDeskChat();return}
 let ws;
 try{ws=new WebSocket('ws://127.0.0.1:8765/ws')}catch{disconnectDesk('The browser blocked the local connection.');return}
 obs.socket=ws;obs.notice='';renderDeskChat();
 ws.timer=setTimeout(()=>{if(obs.socket===ws&&!obs.linked)disconnectDesk('No response from NovaChat.')},8400);
 ws.onerror=ws.onclose=()=>{if(obs.socket===ws){disconnectDesk('Connection lost. Check the active conversation before retrying.');refreshStatus()}};
 ws.onmessage=e=>{
  if(obs.socket!==ws||typeof e.data!=='string')return;
  let d;try{d=JSON.parse(e.data)}catch{return}
  if(!d||typeof d!=='object')return;
  if(d.type==='sessions_init'||(d.type==='session_switched'&&obs.linked)){
   const previous=feed.session;
   obs.busy=false;
   if(localDesk&&d.type==='sessions_init'&&!d.chat_only){
    const version=obs.people;
    apiDesk('/speakers').then(data=>{if(obs.socket===ws&&obs.people===version)setSpeakers(data)}).catch(()=>{
     if(obs.socket===ws&&!obs.speaker){disconnectDesk('Could not confirm the speaker. Reconnect or use Full NovaChat.')}
    })
   }
   clearTimeout(ws.timer);feed.accept(d);obs.epoch++;obs.linked=true;
   if(d.type==='session_switched'||previous&&previous!==feed.session){
    obs.draft='';if($('#obsInput'))$('#obsInput').value='';
    obs.notice='Conversation changed. Earlier receipts and draft cleared.'
   }else obs.notice='';
   chatState=feed.chatOnly?'controller':'available';
   const map=views.get('atlas');if(map){if(map.ready)post(map,'route',{state:{mode:'live'}});else map.pending={mode:'live'}}
  }else{
   if(d.type==='error'&&d.chat_only){disconnectDesk('Controller changing state. Reconnect when ready.');return}
   if(obs.linked&&d.type==='users_changed'){setSpeakers(d);return}
   if(!obs.linked||!feed.accept(d))return;
   if(d.type==='message_start')obs.busy=true;
   if(['message_end','error'].includes(d.type))obs.busy=false;
   obs.notice=d.type==='error'?'NovaChat reported an error. Check the full controller.':''
  }
  signalDesk();renderDeskChat()
 }
}
document.addEventListener('click',e=>{
 const k=e.target.closest('[data-chat]')?.dataset.chat;
 if(k==='pair')arrange(['chat','atlas']);
 if(k==='connect')connectDesk();
 if(k==='disconnect')disconnectDesk();
 if(k==='clear'&&!obs.socket){feed.reset();obs.epoch++;obs.notice='Trace cleared.';signalDesk();renderDeskChat()}
 if(k==='retry'){if(feed.chatOnly&&obs.linked)disconnectDesk('');refreshStatus()}
 if(k==='start'&&!obs.launch){obs.launch=true;chatState='starting';renderDeskChat();refreshStatus(true)}
});
const docsTitles={start:'Start here',architecture:'Architecture',operations:'Operations'};
function makeDocs(w){
 w.doc='start';w.surface.classList.add('docPane');
 w.surface.innerHTML=`<div class="docTabs">${Object.entries(docsTitles).map(([k,v])=>'<button data-doc="'+k+'">'+v+'</button>').join('')}</div>
 <div class="docBar"><select aria-label="Jump to section" id="docJump" hidden></select><input id="findDoc" type="search" aria-label="Search documentation" placeholder="Search"><button aria-label="Next result" data-doc="next">${icon('arrow',18)}</button><button data-doc="reload" aria-label="Refresh documentation">${icon('refresh',18)}</button><span id="docStatus" role="status"></span></div>
 <div class="docText" tabindex="0"></div>`;
 const query=w.surface.querySelector('input');
 query.oninput=()=>findDoc(w,false);query.onkeydown=e=>{if(e.key==='Enter')findDoc(w,true)};
 const goToHeading=el=>{
  if(!el)return;
  const body=w.surface.querySelector('.docText');
  body.scrollTop+=el.getBoundingClientRect().top-body.getBoundingClientRect().top-10
 };
 const jump=w.surface.querySelector('#docJump');
 jump.onchange=()=>{goToHeading(w.surface.querySelectorAll('[data-slug]')[jump.value]);jump.selectedIndex=0};
 w.surface.onclick=e=>{
  const id=e.target.closest('[data-doc]')?.dataset.doc;
  const anchor=e.target.closest('[data-anchor]')?.dataset.anchor;
  if(anchor)goToHeading([...w.surface.querySelectorAll('[data-slug]')].find(h=>h.dataset.slug===anchor));
  if(id==='next')findDoc(w,true);
  if(id==='reload')updateDocs(w)
  if(Object.hasOwn(docsTitles,id)){
   w.doc=id;w.rev='';w.text='';query.value='';w.surface.querySelector('.docText').scrollTop=0;updateDocs(w)
  }
 };
 w.timer=setInterval(()=>{if(!w.el.hidden&&!document.hidden&&localDesk)updateDocs(w)},6000)
}
function findDoc(w,next){
 const word=w.surface.querySelector('input').value.trim().toLowerCase(),body=w.surface.querySelector('.docText');
 if(w.word!==word||!next){
  w.word=word;w.index=0;w.hits=[];
  for(const el of body.querySelectorAll('[data-row]')){
   el.classList.remove('match');
   if(word&&el.textContent.toLowerCase().includes(word)){w.hits.push(el);el.classList.add('match')}
  }
 }else if(w.hits.length)w.index=(w.index+1)%w.hits.length;
 const match=w.hits[w.index];
 if(match)body.scrollTop+=match.getBoundingClientRect().top-body.getBoundingClientRect().top-22;
 $('#docStatus').textContent=word?(w.hits.length?(w.index+1)+' of '+w.hits.length:'No matches'):w.status
}
function renderDocText(text){
 const inline=s=>safe(s).replace(/`([^`]+)`/g,'<code>$1</code>').replace(/\*\*([^*]+)\*\*/g,'<strong>$1</strong>').replace(/\[([^\]]+)\]\(([^)]+)\)/g,(_,label,path)=>{
  const tab={'ARCHITECTURE.md':'architecture','OPERATIONS.md':'operations','README.md':'start'}[path];
  if(Object.hasOwn(docsTitles,tab))return '<button data-doc="'+tab+'">'+label+'</button>';
  if(path==='INDEX.md'||path==='Architecture/index.html')return '<button data-launch="files">'+label+' '+icon('go',14)+'</button>';
  if(/^#[\w-]+$/.test(path))return '<button data-anchor="'+path.slice(1)+'">'+label+'</button>';
  return label
 });
 const raw=text.split(/\r?\n/),lines=raw.map(l=>l.trim()),out=[];
 let paragraph=[];
 function flush(){
  if(paragraph.length)out.push('<p data-row>'+inline(paragraph.join(' '))+'</p>');
  paragraph=[]
 }
 for(let i=0;i<lines.length;i++){
  const line=lines[i],h=line.match(/^(#{1,5})\s+(.*)/);
  if(line&&!h&&!/^(?:<!--|\||```|[-*] |[0-9]+\. |_.*_$)/.test(line)){paragraph.push(line);continue}
  flush();
  if(!line||line.startsWith('<!--'))continue;
  if(line.startsWith('```')){
   const body=[];
   while(++i<lines.length&&!lines[i].startsWith('```'))body.push(raw[i]);
   out.push('<pre data-row>'+safe(body.join('\n'))+'</pre>')
  }else if(h){
   const tag='h'+Math.min(4,h[1].length+1),slug=h[2].toLowerCase().replace(/[^\w -]/g,'').replaceAll(' ','-');
   out.push('<'+tag+' data-row data-slug="'+slug+'">'+inline(h[2])+'</'+tag+'>')
  }else if(line.startsWith('|')){
   const cells=s=>s.slice(1).replace(/\|$/,'').split(/(?<!\\)\|/).map(c=>c.trim().replaceAll('\\|','|'));
   const titles=cells(line);
   let table='<table><thead><tr>'+titles.map(v=>'<th>'+inline(v)+'</th>').join('')+'</tr></thead><tbody>';
   while(lines[i+1]?.startsWith('|')){
    const row=lines[++i];
    if(/^\|[ :|-]+\|$/.test(row))continue;
    table+='<tr data-row>'+cells(row).map((v,j)=>'<td><small>'+inline(titles[j]||'')+'</small>'+inline(v)+'</td>').join('')+'</tr>'
   }
   out.push(table+'</tbody></table>')
  }else if(/^_.*_$/.test(line))out.push('<p class="docMeta" data-row>'+inline(line.slice(1,-1))+'</p>');
  else out.push('<p data-row>'+inline(line.replace(/^[-*] /,'• '))+'</p>')
 }
 flush();return out.join('')
}
async function updateDocs(w){
 const body=w.surface.querySelector('.docText'),doc=w.doc,seq=w.seq=(w.seq||0)+1;
 let text,rev,status;
 try{
  const fresh=await apiDesk('/docs/'+doc,w.rev);
  if(fresh.same){if(w.seq===seq&&views.get('docs')===w&&!w.word)$('#docStatus').textContent=w.status;return}
  text=fresh.text;rev=fresh.rev;status='Local · '+new Date(fresh.mtime*1000).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'})
 }catch{
  if(w.rev&&w.rev!=='snapshot'){
   if(w.seq===seq&&views.get('docs')===w)$('#docStatus').textContent='Last local copy · offline';
   return
  }
  const blob=library.docs[doc];rev='snapshot';status='Offline snapshot';
  if(!blob||w.rev===rev)return;
  const bytes=Uint8Array.from(atob(blob),x=>x.charCodeAt(0));
  text=await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).text()
 }
 if(w.seq!==seq||views.get('docs')!==w||w.doc!==doc||w.rev===rev)return;
 const old=body.scrollTop;w.status=status;w.text=text;w.rev=rev;
 w.surface.querySelectorAll('.docTabs [data-doc]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.doc===doc)));
 body.innerHTML=`<div class="docLinks"><button data-launch="files">Source files ${icon('go',15)}</button><button data-launch="walk">Workflows ${icon('go',15)}</button><button data-launch="guide">Field guide ${icon('go',15)}</button></div>`+renderDocText(text);
 const jump=w.surface.querySelector('#docJump'),headings=[...body.querySelectorAll('[data-slug]')];
 jump.hidden=headings.length<=1;
 jump.innerHTML='<option value="">Sections</option>'+headings.map((el,i)=>'<option value="'+i+'">'+safe(el.textContent)+'</option>').join('');
 findDoc(w,false);body.scrollTop=old
}
document.addEventListener('visibilitychange',()=>{if(localDesk&&!document.hidden){refreshStatus();const w=views.get('docs');if(w&&!w.el.hidden)updateDocs(w)}});
window.addEventListener('pagehide',()=>{if(obs.socket)disconnectDesk()});
startDesk();
