// @nova: Browse the live Git-tracked workspace, follow edits and revisit the guided source snapshot.
function makeSourcePanel(w){
 const pane=w.surface;
 pane.classList.add('sourcePanel');
 pane.innerHTML=`<div class="sourceSwitch">
  <button data-src="live" aria-pressed="true"><i></i>Live source</button>
  <button data-src="guide" aria-pressed="false">${icon('walk',17)} Guided map</button>
  <span class="sourceStatus" role="status">Checking the workspace…</span>
  <button data-src="refresh" aria-label="Refresh source" title="Refresh source">${icon('refresh',18)}</button>
 </div>
 <div class="sourceGrid">
  <aside class="sourceShelf" aria-label="Tracked files">
   <label class="sourceQuery">${icon('files',19)}<input type="search" aria-label="Find a file" placeholder="Name, path or purpose" autocomplete="off"></label>
   <div class="sourceFilters">${['All','Recent','Tests','Gateway'].map((s,i)=>'<button data-group="'+s+'" aria-pressed="'+(!i)+'">'+s+'</button>').join('')}</div>
   <div class="sourceCount"></div>
   <div class="sourceResults"></div>
  </aside>
  <section class="sourceReader" aria-label="Live source reader">
   <button class="sourceBack" data-src="browse">← Browse files</button>
   <div class="sourceBlank">Looking up tracked source on this PC…</div>
   <div class="sourceDetails" hidden>
    <div class="sourceHeading">
     <div class="sourcePath"></div>
     <h2></h2>
     <p class="sourcePurpose"></p>
    </div>
    <div class="sourceTools">
     <input type="search" placeholder="Find in code" aria-label="Find in code" autocomplete="off">
     <span class="sourceMatches" role="status"></span>
     <button data-src="previous" title="Previous match" aria-label="Previous match">↑</button>
     <button data-src="next" title="Next match" aria-label="Next match">↓</button>
     <button data-src="wrap" title="Wrap long lines" aria-pressed="false">Wrap</button>
     <button data-src="atlas" title="See connections in Atlas" hidden>Atlas</button>
     <button data-src="copy" title="Copy file contents">Copy</button>
    </div>
    <pre class="sourceCode" tabindex="0" aria-label="Source code"></pre>
    <div class="sourceMeta"><span></span><button data-src="edit" hidden></button></div>
   </div>
  </section>
 </div>`;
 const q=s=>pane.querySelector(s),grid=q('.sourceGrid'),results=q('.sourceResults');
 const search=q('.sourceQuery input'),find=q('.sourceTools input'),code=q('.sourceCode'),status=q('.sourceStatus');
 const tab=k=>q('[data-src="'+k+'"]');
 const state={files:[],index:new Map(),listRev:'',path:'',text:null,rev:'',group:'All',guide:false,
  reading:false,listing:false,load:0,hits:[],hit:0,rows:[],pending:'',error:'',edited:'',unmapped:false};
 const testPath=p=>/(^|\/)(tests?\/|test_|[^/]+\.test\.)/.test(p);
 const current=()=>views.get('files')===w&&shownInDesk(w)&&!document.hidden;
 const visible=()=>current()&&!state.guide;
 const cut=p=>p.replace(/^workspace\//,'');
 const fileName=p=>p.split('/').pop();
 const clock=t=>new Date(t*1000).toLocaleString([],{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit'});
 const size=n=>n<1024?n+' B':(n/1024).toFixed(1)+' KB';
 const entry='workspace/nova_body/nova/gateway/routes.py';
 const showStatus=()=>{
  const text=state.guide?(state.unmapped?'No matching diagram · Dec 19 guide':'Map · Dec 19 snapshot'):state.error||state.edited||(state.files.length?'Live · '+state.files.length+' files':'Checking the workspace…');
  status.textContent=text;status.title=text;
  pane.classList.toggle('srcError',!!state.error&&!state.guide);
  tab('refresh').hidden=state.guide
 };
 function mode(guide){
  state.guide=guide;grid.hidden=guide;
  tab('live').setAttribute('aria-pressed',String(!guide));
  tab('guide').setAttribute('aria-pressed',String(guide));
  if(guide&&!w.frame)guidePanel(w);
  if(w.frame)w.frame.hidden=!guide;
  showStatus()
 }
 function guideFor(path){
  state.unmapped=!!(path&&state.index.has(path)&&!library.paths.includes(path));
  mode(true);
  if(state.unmapped){
   noteDesk('No guided entry for this file yet. Showing the reference library.');
   return
  }
  const route={key:path};
  if(w.ready)post(w,'route',{state:route});else w.pending=route
 }
 function renderList(reset=false){
  const terms=search.value.trim().toLowerCase().split(/\s+/);
  let rows=state.files.filter(f=>terms.every(word=>(f.path+' '+f.about).toLowerCase().includes(word)));
  if(state.group==='Tests')rows=rows.filter(f=>testPath(f.path));
  if(state.group==='Gateway')rows=rows.filter(f=>f.path.includes('/nova/gateway/'));
  if(state.group==='Recent')rows=rows.sort((a,b)=>b.mtime-a.mtime).slice(0,30);
  const previous=reset?0:results.scrollTop;
  const active=results.contains(document.activeElement)?document.activeElement.dataset.path:null;
  q('.sourceCount').textContent=state.group==='Recent'?'Last edited · '+rows.length:rows.length+' of '+state.files.length+' tracked files';
  results.innerHTML=rows.map(f=>{
   const path=cut(f.path),name=fileName(path),kind=testPath(path)?'test':name.endsWith('.md')?'doc':name.split('.').pop().slice(0,4);
   return `<button data-path="${safe(f.path)}" title="${safe(f.path)}" aria-pressed="${state.path===f.path}">
    <i data-kind="${safe(kind)}">${safe(kind)}</i><span><b>${safe(name)}</b><small dir="rtl">${safe(path.slice(0,-name.length-1)||'Project root')}</small></span></button>`
  }).join('')||'<p class="sourceEmpty">'+(state.error?'Source list unavailable.':'No matches here. Try All or a shorter search.')+'</p>';
  results.scrollTop=previous;
  if(active)[...results.children].find(b=>b.dataset.path===active)?.focus({preventScroll:true})
 }
 function showActive(reveal){
  for(const b of results.querySelectorAll('[aria-pressed=true]'))b.setAttribute('aria-pressed','false');
  const row=[...results.children].find(b=>b.dataset.path===state.path);
  if(row){
   row.setAttribute('aria-pressed','true');
   if(reveal)row.scrollIntoView({block:'center'})
  }
 }
 function blank(message){
  q('.sourceBlank').hidden=false;q('.sourceBlank').textContent=message;
  q('.sourceDetails').hidden=true;state.text=null;state.rev='';state.edited='';state.rows=[];state.hits=[];
  code.replaceChildren();q('.sourcePurpose').textContent='';q('.sourcePath').textContent='';q('.sourceHeading h2').textContent=''
 }
 function moveTo(i){
  const row=code.children[i];if(!row)return;
  code.scrollTop=Math.max(0,row.offsetTop-code.clientHeight*.32);
  row.animate?.([{backgroundColor:'#8fe7e84a'},{backgroundColor:'transparent'}],{duration:650})
 }
 function findInSource(step=0,reveal=true){
  const needle=find.value.toLowerCase();
  if(!step){
   state.hit=0;state.hits=[];
   for(const el of code.querySelectorAll('.sourceMatch,.sourceHere'))el.classList.remove('sourceMatch','sourceHere');
   if(needle)state.rows.forEach((s,i)=>{
    if(s.toLowerCase().includes(needle)){state.hits.push(i);code.children[i]?.classList.add('sourceMatch')}
   })
  }
  const n=state.hits.length;
  if(n){
   code.querySelector('.sourceHere')?.classList.remove('sourceHere');
   state.hit=(state.hit+step+n)%n;
   const i=state.hits[state.hit];code.children[i].classList.add('sourceHere');if(reveal)moveTo(i)
  }
  q('.sourceMatches').textContent=needle?(n?(state.hit+1)+' / '+n:'0 lines'):'';
  for(const button of [tab('previous'),tab('next')])button.disabled=!n
 }
 function paintSource(r){
  const before=state.rows,old=state.text,rows=r.text.replace(/\r\n?/g,'\n').split('\n');
  const y=code.scrollTop,x=code.scrollLeft;
  state.text=r.text;state.rev=r.rev;state.rows=rows;state.edited='Edited '+clock(r.mtime);
  q('.sourceBlank').hidden=true;q('.sourceDetails').hidden=false;
  tab('atlas').hidden=!r.path.endsWith('.py');
  const f=state.index.get(r.path);
  q('.sourcePath').textContent=r.path.slice(0,r.path.lastIndexOf('/')+1)||'Project root';
  q('.sourceHeading h2').textContent=fileName(r.path);
  q('.sourcePurpose').textContent=f?.about||(testPath(r.path)?'This test checks expected behavior during development.':'');
  q('.sourceMeta span').textContent=rows.length.toLocaleString()+' lines · '+size(new Blob([r.text]).size)+' · UTF-8';
  let first=0,end=0;
  if(old!==null&&old!==r.text){
   while(first<rows.length&&before[first]===rows[first])first++;
   let a=before.length,b=rows.length;
   while(a>first&&b>first&&before[a-1]===rows[b-1]){a--;b--}
   first=Math.min(first,rows.length-1);end=Math.max(first+1,b)
  }
  tab('edit').hidden=!end;
  if(end){tab('edit').textContent='Latest edit · L'+(first+1)+' ↗';tab('edit').onclick=()=>moveTo(first)}
  const color=/\.(py|js|cjs|mjs|json|css|ps1|sh)$/.test(r.path);
  code.innerHTML=rows.map((line,i)=>{
   const changed=i>=first&&i<end;
   return '<span class="sourceLine'+(changed?' changedLine':'')+'" data-n="'+(i+1)+'">'+
    (color&&line.length<1400?tintSource(line):safe(line))+'</span>'
  }).join('');
  findInSource(0,false);code.scrollTop=old===null?0:y;code.scrollLeft=old===null?0:x
 }
 async function revealLine(){
  const anchor=state.anchor;
  if(!anchor||anchor.path!==state.path||!state.text)return;
  state.anchor=null;
  code.querySelector('.atTarget')?.classList.remove('atTarget');
  if(!anchor.line)return;
  const text=state.text.replace(/\r\n/g,'\n').split('\n').filter((s,i)=>i>=8||!s.startsWith('# Last updated:')).join('\n');
  const bytes=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(text));
  const hash=Array.from(new Uint8Array(bytes),n=>n.toString(16).padStart(2,'0')).join('');
  if(anchor.path!==state.path||!visible())return;
  const row=code.children[anchor.line-1];
  if(!row||hash!==anchor.hash){noteDesk('Source changed. Refresh Atlas for the current line.');return}
  row.classList.add('atTarget');moveTo(anchor.line-1)
 }
 async function readSource(){
  if(!visible()||state.reading||!state.path||!state.index.has(state.path))return;
  const seq=++state.load,path=state.path;state.reading=true;
  try{
   const r=await apiDesk('/source?path='+encodeURIComponent(path),state.rev);
   if(seq!==state.load||!visible())return;
   if(!r.same){
    if(r.path!==path||typeof r.text!=='string')throw Error();
    paintSource(r)
   }
   state.error='';await revealLine()
  }catch{
   if(seq===state.load&&visible()){
    blank('File unavailable. It may have moved or left the tracked source list.');
    state.error='Source unavailable'
   }
  }finally{
   if(seq===state.load){state.reading=false;showStatus()}
  }
 }
 function choose(path,reveal=false){
  if(!state.index.has(path))return;
  if(path!==state.path){
   state.path=path;state.load++;state.reading=false;find.value='';
   blank('Reading '+fileName(path)+'…')
  }
  grid.classList.add('reading');showActive(reveal);readSource()
 }
 function routeFile(path){
  if(!state.listRev){state.pending=path;return}
  if(!state.index.has(path)){
   if(state.anchor){state.anchor=null;noteDesk('This file is no longer in the live index.');return}
   if(path){guideFor(path);noteDesk('Showing the guide. This path has no live source.')}
   return
  }
  mode(false);search.value='';selectGroup('All');choose(path,true)
 }
 async function listSource(){
  if(!visible()||state.listing)return;
  state.listing=true;
  try{
   const r=await apiDesk('/files',state.listRev);
   if(!visible())return;
   if(!r.same){
    if(!Array.isArray(r.files)||!r.rev)throw Error();
    state.files=r.files;state.listRev=r.rev;state.index=new Map(r.files.map(f=>[f.path,f]));
    state.error='';renderList();
    if(state.pending){const path=state.pending;state.pending='';routeFile(path);return}
    if(!state.path&&state.files.length){
     const name=state.index.has(entry)?entry:state.files[0].path;
     choose(name,true);grid.classList.remove('reading')
    }else if(state.path&&!state.index.has(state.path)){
     state.load++;state.reading=false;state.path='';state.error='';blank('This file left the live source list. Pick another file.');grid.classList.remove('reading')
    }else if(!state.files.length)blank('No tracked source is available.')
   }
   if(state.path&&state.text!==null&&state.index.has(state.path)){
    const about=state.index.get(state.path).about;
    if(about)q('.sourcePurpose').textContent=about
   }
   if(!state.path&&state.files.length)state.error='';
  }catch{
   if(visible()){
    state.load++;state.reading=false;state.files=[];state.index.clear();state.listRev='';
    state.path='';state.error='Live list unavailable';renderList();blank('Could not verify the workspace. Retry or open the guided map.');
    grid.classList.remove('reading');
    if(!w.frame){guideFor(state.pending);state.pending='';noteDesk('Live files unavailable. Showing the guided map.')}
   }
  }finally{state.listing=false;showStatus()}
 }
 function selectGroup(group){
  state.group=group;
  pane.querySelectorAll('[data-group]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.group===group)));
  renderList(true)
 }
 search.oninput=()=>renderList(true);
 search.onkeydown=e=>{if(e.key==='Enter')results.querySelector('button')?.click()};
 find.oninput=()=>findInSource();
 find.onkeydown=e=>{if(e.key==='Enter')findInSource(e.shiftKey?-1:1)};
 tab('next').onclick=()=>findInSource(1);tab('previous').onclick=()=>findInSource(-1);
 tab('wrap').onclick=()=>tab('wrap').setAttribute('aria-pressed',String(code.classList.toggle('softWrap')));
 tab('copy').onclick=async()=>{
  try{await navigator.clipboard.writeText(state.text);noteDesk('Source copied.')}catch{noteDesk('Select the code and use Copy.')}
 };
 tab('browse').onclick=()=>{grid.classList.remove('reading');search.focus()};
 tab('refresh').onclick=()=>{listSource();readSource()};
 tab('guide').onclick=()=>guideFor(state.path);
 tab('live').onclick=()=>{
  if(!state.guide)return;
  mode(false);listSource();
  if(w.ready&&!state.unmapped)post(w,'selectSource');else readSource()
 };
 pane.addEventListener('click',e=>{
  const b=e.target.closest('button');if(!b)return;
  if(b.dataset.path)choose(b.dataset.path);
  if(b.dataset.group)selectGroup(b.dataset.group)
 });
 tab('atlas').onclick=()=>openPanel('atlas',{path:state.path});
 w.routeSource=(path,line,hash)=>{
  state.anchor=hash?{path,line,hash}:null;
  if(hash)mode(false);
  if(!state.listRev&&state.guide)guideFor(path);else routeFile(path)
 };
 w.resumeSource=()=>{if(visible()){listSource();readSource()}};
 w.timer=setInterval(()=>{if(visible()){listSource();readSource()}},3000);
 const resume=()=>w.resumeSource();
 document.addEventListener('visibilitychange',resume);
 w.closeSource=()=>{state.load++;document.removeEventListener('visibilitychange',resume)};
 w.fromGuide=path=>{
  if(state.guide)return;
  if(state.index.has(path))routeFile(path);
  else{readSource();if(path)noteDesk('This guide entry has no live source.')}
 }
}
// Render only known token classes. All user and source text is escaped before insertion.
function tintSource(line){
 const parts=/("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|#.*|\/\/.*|\b(?:async|await|def|class|function|const|let|var|return|yield|raise|import|from|export|for|while|if|elif|else|in|of|with|as|try|catch|except|finally|new|self|not|and|or|None|True|False|true|false|null)\b|\b\d+(?:\.\d+)?\b)/g;
 return line.split(parts).map((p,i)=>{
  if(i%2===0)return safe(p);
  const c=/^(?:#|\/\/)/.test(p)?'comment':/^["']/.test(p)?'string':/^\d/.test(p)?'number':'keyword';
  return '<i class="tok-'+c+'">'+safe(p)+'</i>'
 }).join('')
}
