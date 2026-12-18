// @nova: A persistent system map, interruption lab, optional local chat and scrub-through receipt inspector.
const obsBase=genBase+'faces/observatory/';
const obsResponse=genBase+'faces/nova_chat/response_events.py';
const obsNodes={
 chat:['Chat',20,18,'#7ceadd',serve3,'The front door','Receives messages and sends receipts back to the right conversation. The controller can stay open while Nova is off.',2,0,'M5 4h14a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H10l-6 4V6zM8 9h8m-8 4h5'],
 turn:['Conversation',50,11,'#a6afff',turn3,'Which input counts?','An active turn holds incoming messages until the reply loop takes them. Waiting and applied are separate states.',2,4,'M3 5h18v5H3zm0 9h18v5H3m3-2h1m0-9h1'],
 witness:['Witness',80,18,'#ffc48f',witness3,'A second look','Checks a candidate against the request and available evidence. A pass applies to one draft and can still miss a mistake.',2,7,'M12 3l8 3v5q0 7-8 10-8-3-8-10V6zM8 12l3 3 5-6'],
 runtime:['Runtime',50,47,'#d2b4ff',runtime3,'Where the work meets','Coordinates the body, the active conversation and self-started work. Open the reply loop to see what happens after a correction.',3,0,'M12 1Q11 11 2 12q9 1 10 11 1-10 10-11Q13 11 12 1Z'],
 memory:['Memory',17,64,'#89baff',store3,'What carries forward?','Stores indexed material for later retrieval. Finding a file, indexing it and using a result in a reply are distinct steps.',1,4,'M4 6a8 3 0 1 0 16 0A8 3 0 1 0 4 6M4 6v12a8 3 0 0 0 16 0V6M4 12a8 3 0 0 0 16 0'],
 forge:['Forge',83,64,'#fa9cc5',forge3,'How can a tool earn trust?','Discovers extensions and their checks. A tool can be visible before its behavior has been verified.',4,0,'M9 3h6m-5 0v7L4 19q-1 2 2 2h12q3 0 2-2l-6-9V3M8 14h8'],
 control:['Controller',37,84,'#a3e7b6',genBase+'launch/NovaLauncher.py','Power and startup','Chooses the launch mode and coordinates local services. Chat-only mode leaves the body offline.',0,0,'M12 2v10M6 6a9 9 0 1 0 12 0'],
 watch:['Watcher',63,84,'#8ddbe9',watch3,'Where a change goes','Tracks eligible file changes. A local save, Git commit and Drive publication have separate outcomes.',5,0,'M20 11a8 8 0 0 0-14-5L3 9m0-6v6h6M4 13a8 8 0 0 0 14 5l3-3m0 6v-6h-6']
};
const obsStep={
 input:['chat',serve3,4729],start:['runtime',serve3,2095],steer:['turn',serve3,527],queue:['turn',serve3,4768],
 apply:['runtime',loop3,1158],audit:['witness',obsResponse,39],unknown:['witness',obsResponse,39],skipped:['witness',obsResponse,32],
 segment:['chat',obsResponse,61],delivered:['chat',obsResponse,94],end:['chat',serve3,630]
};
const obsLinks=[['control','chat'],['chat','turn'],['turn','runtime'],['chat','runtime'],['runtime','witness'],['runtime','memory'],['runtime','control'],['control','watch'],['runtime','forge']];
const obsNames=Object.keys(obsNodes),signalsObs=new ObsSignals();
const obs={
 mode:'explore',selected:'runtime',pin:'',sample:true,pos:0,playing:null,speed:1,example:'correct',
 frozen:null,replay:[],message:'',draft:'',linked:false,status:'Offline',socket:null,notice:'',
 focus:null,recent:read('obsVisit',null),last:0,summary:false
};
const obsLibrary=[
 ['input','Ten minutes','“Give me a plan for ten minutes of tidying.” Chat accepts the request and assigns an identity.','user_message',0],
 ['start','The reply begins','The first draft can cover only the original request. Nova is working with revision 0.','message_start',0],
 ['input','You change your mind','“Actually, make it five.” The new message has arrived. The current reply has yet to incorporate it.','user_message',null],
 ['steer','A correction is waiting','The active turn accepted a follow-up. Work already underway may still finish before Nova reads it.','queued · steer',null],
 ['apply','Five replaces ten','The reply loop takes the pending input at a safe boundary. Prior approval expires. Completed work keeps its receipts.','message_context',1],
 ['audit','Witness · PASS','The receipt reports a pass for revision 1. This is evidence about the five-minute draft only. It cannot guarantee correctness.','message_segment · audit',1],
 ['segment','The revised plan arrives','“Pick up laundry for two minutes, clear the desk for two and spend one minute resetting.” This part is now committed.','message_segment',1],
 ['delivered','Five minutes, once','The final receipt closes the turn. The delivered part is already in the conversation, so the UI does not print it twice.','message_end',1]
];
const samplesObs=new Map();
function sampleObs(){
 if(samplesObs.has(obs.example))return samplesObs.get(obs.example);
 let seq=obsLibrary;
 if(obs.example==='skip')seq=[...seq.slice(0,5),['skipped','No verdict','This variant reports NOT_RUN. A missing check cannot count as approval.','message_segment · audit',1],...seq.slice(6)];
 if(obs.example==='queue')seq=[...seq.slice(0,3),['queue','Too late for this turn','The original work is sealed. The correction remains in the queue for a separate turn.','queued · queue',null],['delivered','First turn closes','Here the first request finishes without the correction. It cannot be revised in place.','message_end',0],['start','A separate turn begins','The second message gets its own turn with a new identity. Revision numbers start over.','message_start',0],['delivered','Second turn closes','Two separate turns were delivered. Check their different turn IDs before connecting their receipts.','message_end',0]];
 const set=seq.map(([step,title,explain,wire,rev],i)=>({step,title,explain,wire,rev,run:i===0||rev===null?'':obs.example==='queue'&&i>=5?'example-B':'example-A',num:i+1}));
 samplesObs.set(obs.example,set);return set
}
const itemsObs=()=>obs.mode==='replay'?(obs.sample?sampleObs():obs.replay):obs.frozen||signalsObs.events;
const activeObs=()=>obs.mode==='explore'?null:itemsObs()[obs.mode==='live'&&!obs.frozen?itemsObs().length-1:obs.pos];
const nodeIconObs=(k,size=20)=>'<svg viewBox="0 0 24 24" width="'+size+'" height="'+size+'" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="'+obsNodes[k][9]+'"/></svg>';
const obsButton=(label,action,cls='btn',attr='')=>btn(label,'data-ob="'+action+'" '+attr,cls);
const actionObs=(action,t)=>obsButton(t+tiny,action,'link');
function whichObs(path){
 const p=path||'';
 if(p.includes('/observatory'))return 'control';
 if(/witness|audit|checking/.test(p))return 'witness';
 if(/nova_sync|watcher|drive_copy|upkeep/.test(p))return 'watch';
 if(/memory|journal|indexer|embedder|lancedb/.test(p))return 'memory';
 if(/forge|creating/.test(p))return 'forge';
 if(/conversation|continuation|response_events/.test(p))return 'turn';
 if(/launch|nova_start|^workspace\/Nova|control\.js/.test(p))return 'control';
 if(/faces|nova_chat/.test(p))return 'chat';
 if(/nova_body/.test(p))return 'runtime';
 return ''
}
function contextObs(){
 if(cur==='walk'){const v=traces[tour][7][variants(tour)[variant][1][cursor]];return [whichObs(v[2]),v[1]]}
 if(cur==='map')return [whichObs(focusPath),leafName(focusPath)];
 if(cur==='past')return ['',moments[time][1]];
 if(cur==='baseline')return ['', 'Readiness'];
 if(cur==='team')return ['','Workshop'];
 if(cur==='studio')return ['chat','Studio'];
 if(cur==='future')return ['','Next moves'];
 if(cur==='home')return ['','Home'];
 const x=activeObs();
 if(x)return [obsStep[x.step][0],x.title];
 return [obs.selected,obsNodes[obs.selected][0]]
}
function orbitObs(){
 const el=$('#orbit');if(!el)return;
 const [here,title]=contextObs(),x=signalsObs.events.at(-1),node=obs.linked&&x&&!obs.frozen?obsStep[x.step][0]:'';
 const mini=obsNames.map(k=>{const [,u,v,color]=obsNodes[k];return '<i class="'+(here===k?'here ':'')+(node===k?'signal':'')+'" style="--t:'+color+';left:'+u+'%;top:'+v+'%"></i>'}).join('');
 let help=cur==='atlas'?'Viewing Atlas':cur==='home'?'Open Atlas':here?'Explore '+obsNodes[here][0]:'Explore Atlas';
 el.innerHTML=obsButton('<span class="obsMini" aria-hidden="true">'+mini+'</span><strong>Atlas</strong><span class="obsCrumb">'+esc(title)+'</span>','expand','trailObs','title="'+help+'"')+
 '<div class="obsTail">'+(obs.linked?obsButton('<i class="obsDot"></i>'+esc(obs.frozen?'View paused':x?x.title:'Listening'),'live','obsBadge'):obsButton(ic('play',14)+' Replay','again','link'))+obsButton(ic('next',15),'expand','obsForward','aria-label="'+help+'"')+'</div>';
 const l=$('#obsLink');l.textContent=obs.status;l.classList.toggle('onlineObs',obs.linked);l.title='Local NovaChat connection';
 document.body.dataset.place=cur;
}
function observatoryHome(){
 const r=obs.recent,ok=r&&r.page&&Object.hasOwn({...chapters,baseline:1,future:1},r.page)&&r.page!=='home';
 const choice=ok?obsButton(ic('clock',16)+' Continue '+esc(String(r.label).slice(0,39)),'resume','link'):obsButton(ic('dice',17)+' Surprise me','random','link');
 return `<section class="heroObs"><canvas id="skyObs" aria-hidden="true"></canvas><div class="hazeObs"></div>
  <div class="hIntro"><div class="eyebrowObs"><i></i> Project Nova &nbsp; / &nbsp; Observatory</div>
  <h1>Welcome back,<br><em>Cole.</em></h1><p>What happens if you change your mind<br class="wideObs"> halfway through Nova’s reply?</p>
  <div class="row">${obsButton(ic('play',18)+' Play the interruption','demo','btn mainBtn')}${obsButton('Explore Atlas '+next,'explore')}</div>
  <div class="obsResume">${choice}${ok?obsButton(ic('dice',16)+' Surprise me','random','link'):''}</div></div>
  <div class="heroCaption"><span>01</span> / &nbsp; PROJECT NOVA &nbsp; ✦</div></section>
  <div class="sectionLine homeTitle"><h2>Where will you start?</h2>${go('baseline','What’s ready? '+next,'link')}</div>
  <section class="obsShelf">${[
   ['first','Follow a message','Try changing a copy. Does the real message survive?','Try the queue'],
   ['explore','Inside the system','Pick a star and follow its connections down to a line of code.','Open Atlas'],
   ['history','Why did we pivot?','Revisit five decisions and see what changed in the code.','Open Chronicle']
  ].map(([action,name,p,cta],i)=>obsButton(plateObs(i)+'<strong>'+name+'</strong><span>'+p+'</span><b>'+cta+tiny+'</b>',action,'obsCard')).join('')}</section>
  <div class="sectionLine homeTitle"><h2>Six paths through Nova</h2>${go('map','Browse the files '+tiny,'link')}</div>
  <div class="six">${traces.map((_,i)=>traceCard(i)).join('')}</div>
  <div class="savepoint">${ic('branch',24)}<div><b>From a diagram to a real conversation</b><p>Use Live on Cole-PC to follow the current NovaChat session. Examples stay offline.</p></div>${obsButton('Open Live '+next,'live')}</div>
  <div class="underLinks">${go('team','Open Workshop '+tiny,'link')}${go('future','Next moves '+tiny,'link')}${media?go('studio','Visit Studio '+tiny,'link'):''}</div>`
}
function atlasView(){
 return `<section class="atlasHead"><div><div class="eyebrowObs"><i></i> Observatory &nbsp; / &nbsp; 01</div><h1>Atlas</h1></div>
 <div class="obsModes" aria-label="Atlas views">${[['explore','Explore'],['live','Live'],['replay','Replay']].map(([k,v])=>obsButton(v,k,'obsMode','aria-pressed="'+(obs.mode===k)+'"')).join('')}</div></section>
 <div id="obsSummary"></div>
 <div class="obsBench"><div class="leftObs"><section class="obsPanel obsChart" id="obsChart"></section><div id="obsTransport"></div><div id="obsInspector"></div></div>
 <section class="obsPanel rightObs"><div id="obsSide"></div>${obs.mode==='live'?chatObs():''}</section></div>
 <div class="underLinks">${go('walk','Six workflows '+tiny,'link')}${go('map','Source explorer '+tiny,'link')}${obsButton('How to read Atlas '+tiny,'help','link')}</div>`
}
function mapObs(){
 const active=activeObs(),data=itemsObs(),head=data.indexOf(active);
 const selected=obs.pin||(active?obsStep[active.step][0]:obs.mode==='explore'?obs.selected:'');
 const kNow=active?obsStep[active.step][0]:'',prev=head>0?obsStep[data[head-1].step][0]:'';
 const sameRun=head>0&&(!active.run||!data[head-1].run||data[head-1].run===active.run);
 const title=obs.mode==='explore'?'System map':obs.mode==='replay'?(obs.sample?'Example · simulated':'Replay · session'):(obs.frozen?'Paused view':obs.linked?'Live receipts':'Awaiting connection');
 const recent=obs.mode==='live'&&obs.linked&&!obs.frozen?data.slice(-7).filter(e=>e.at>Date.now()-2600):[];
 const recentKeys=new Set(recent.map(e=>obsStep[e.step][0]));
 const wires=obsLinks.map(([a,b])=>{
  const [,x,y]=obsNodes[a],[,u,v]=obsNodes[b],lit=obs.mode==='explore'&&[a,b].includes(selected);
  return `<path class="${lit?'lit':''}" d="M${x} ${y} L${u} ${v}"/>`
 }).join('');
 let path='';
 if(prev&&prev!==kNow&&sameRun){
  const [,x,y]=obsNodes[prev],[,u,v]=obsNodes[kNow];
  path=`<path class="obsArc" d="M${x} ${y} Q${(x+u)/2+4} ${(y+v)/2-8} ${u} ${v}"/>`
 }
 const nodes=obsNames.map(k=>{
  const [name,x,y,color]=obsNodes[k];
  const dim=obs.mode==='explore'&&!obsLinks.some(l=>l.includes(selected)&&l.includes(k))&&k!==selected;
  return obsButton(nodeIconObs(k,k==='runtime'?27:21)+'<span>'+name+'</span>', 'node-'+k,'orbObs '+(k==='runtime'?'sunObs ':'')+(dim?'dimObs ':'')+(recentKeys.has(k)&&k!==kNow?'echoObs ':'')+(kNow===k?'hotObs ':'')+(active?.warning&&kNow===k?'warnObs':''),'aria-pressed="'+(selected===k)+'" style="left:'+x+'%;top:'+y+'%;--t:'+color+'"')
 }).join('');
 return `<div class="obsChartTitle"><span>${title}</span>${obsButton(ic('book',15)+' Key','help','link')}</div>
 <div class="obsSystem"><div class="obsStars">${stars(84,885)}</div><svg class="obsWires" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
 <g class="obsRings"><ellipse cx="50" cy="47" rx="42" ry="37"/><ellipse cx="50" cy="47" rx="29" ry="46" transform="rotate(42 50 47)"/><ellipse cx="50" cy="47" rx="24" ry="31"/></g>${wires}${path}</svg>${nodes}</div>
 <div class="obsKey">${obs.pin?obsButton('Return to step '+next,'unpin','link'):obs.mode==='explore'?'Select a component to inspect it':path?'Dotted arc · receipt order':active?'Selected event · '+esc(active.wire):'No active signal'}</div>`
}
function inspectorObs(){
 const x=activeObs(),k=obs.pin||(x?obsStep[x.step][0]:obs.selected),[name,,,tone,file,title,info,route,step]=obsNodes[k];
 if(!obs.pin&&obs.mode!=='explore'&&!x)return '<div class="obsPanel obsInfo"><h2>Waiting for the first receipt</h2><p>Select any component above to explore its role. Offline examples are available in Replay.</p></div>';
 const dynamic=x&&!obs.pin,src=dynamic?obsStep[x.step][1]:file,line=dynamic?obsStep[x.step][2]:deep3[src]?.syms?.[deep3[src].pick]?.[1]||1;
 const peers=obsLinks.filter(l=>l.includes(k)).map(l=>l.find(c=>c!==k));
 const infoText=dynamic?x.explain:info;
 return `<article class="obsPanel obsInfo" style="--t:${tone}">
 <div class="eyebrowObs">${nodeIconObs(k,16)} ${name} ${dynamic?' / '+esc(x.wire):' / Component'}</div>
 <h2>${esc(dynamic?x.title:title)}</h2><p>${esc(infoText)}</p>
 ${dynamic?'<div class="obsFacts">'+(x.rev!==null?'<span>Revision '+x.rev+'</span>':'')+(x.run?'<span>Turn '+esc(String(x.run).slice(0,14))+'</span>':'')+'<span>'+(obs.mode==='replay'&&obs.sample?'Illustration':'Receipt')+'</span></div>':'<div class="obsFacts">'+peers.map(id=>obsButton(obsNodes[id][0]+' '+tiny,'node-'+id,'chip')).join('')+'</div>'}
 <div class="row obsPath">${fileBtn(src,esc(leafName(src))+' '+tiny,'link')}${srcBtn3(src,line,'Line '+line,'link')}${dynamic?fileBtn(['apply','steer','queue','input'].includes(x.step)?pending3:testBase+'test_conversation_segments.py','Related test '+tiny,'link'):stepBtn(route,step,'Walkthrough '+tiny)}</div>
 <details><summary>What does the code do?</summary><p>${esc(detail(src)[0])}</p>
 <p>${dynamic?'The link opens the relevant mechanism in the reference snapshot. The server does not send source line numbers.':'Lines show related parts of the architecture. Open the walkthrough for the order of operations.'}</p>
 ${fileBtn(src,'Explore functions and connections '+next,'link')}</details></article>`
}
