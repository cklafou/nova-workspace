// @nova: Normalize a chosen conversation's confirmed NovaChat receipts for bounded, in-memory Atlas playback.
class ObsSignals {
 constructor(){this.reset()}
 reset(session=null){
  this.session=session;this.events=[];this.lines=[];this.turns=new Map();this.requests=new Map();
  this.seen=new Set();this.sequence=0;this.ready=false;this.chatOnly=false;this.omitted=0
 }
 remember(map,k,v,limit=120){
  map.set(k,v);if(map.size>limit)map.delete(map.keys().next().value)
 }
 record(step,title,explain,d,extra={}){
  const item={step,title,explain,at:Date.now(),num:++this.sequence,wire:d.type,run:d.turn_id||d.run_id||'',rev:Number.isInteger(d.input_revision)?d.input_revision:null,...extra};
  this.events.push(item);if(this.events.length>160){this.events.shift();this.omitted++}
 }
 line(author,content){
  if(typeof content!=='string'||!content.trim())return;
  this.lines.push({author:String(author||'Participant').slice(0,60),content:content.slice(0,6000)+(content.length>6000?' …':'')});
  if(this.lines.length>30)this.lines.shift()
 }
 audit(d){
  const a=d.audit,rev=d.input_revision;
  if(!a||a.status==='NOT_RUN'){
   this.record('skipped','No approval reported','This receipt has no Witness verdict. A missing check cannot establish a pass.',d);return
  }
  if(!Number.isInteger(rev)||rev!==a.input_revision||a.turn_id!==(d.turn_id||d.run_id)||!['PASS','CONCERN','ERROR','INCOMPLETE'].includes(a.status)){
   this.record('unknown','Unverified audit','This result lacks a matching turn and revision, or its status is unknown. Atlas leaves the verdict open.',d,{warning:true});return
  }
  const reason={PASS:'The candidate cleared this check. A pass cannot prove every claim is true.',CONCERN:'The checker flagged a concern about this version.',ERROR:'The check reported an error. No approval can be inferred.',INCOMPLETE:'The check did not finish conclusively.'};
  this.record('audit','Witness · '+a.status,reason[a.status]+' Reported with the receipt for revision '+rev+'.',d,{warning:a.status!=='PASS'})
 }
 accept(d){
  const prev=this.sequence;
  if(!d||typeof d!=='object')return false;
  const t=d.type,q=d.request_id;
  if(t==='sessions_init'||t==='session_switched'){
   const chatOnly=t==='sessions_init'?!!d.chat_only:this.chatOnly;
   this.reset(t==='sessions_init'?d.active_id:d.session_id);
   this.ready=true;this.chatOnly=chatOnly;return true
  }
  if(!this.ready||!this.session||this.chatOnly)return false;
  if(t==='queued'||t==='request_end'||t==='error'){
   if(!q||!this.requests.has(q))return false;
   const req=this.requests.get(q);
   if(d.reply_to&&req.id&&d.reply_to!==req.id)return false;
   if(t==='queued'){
    if(req.applied||req.queued||req.finished)return false;
    req.queued=true;
    if(d.mode==='steer')this.record('steer','Waiting at the boundary','This input joined active work. Only a later context event can confirm that the loop applied it.',d);
    else this.record('queue','Waiting in the queue','NovaChat queued the message. It may start a separate turn.',d)
   }else{
    if(req.finished)return false;req.finished=true;
    this.record('end','Request · '+(t==='error'?'error':String(d.delivery||'ended').slice(0,30)),'The server reported the result for this input. Check the conversation before retrying.',d,{warning:d.delivery!=='delivered'})
   }
   return true
  }
  if(d.conversation_id!==this.session)return false;
  if(t==='user_message'){
   if(!d.id||this.seen.has(d.id))return false;
   this.seen.add(d.id);if(this.seen.size>150)this.seen.delete(this.seen.values().next().value);
   if(q)this.remember(this.requests,q,{id:d.id});
   this.line(d.author,d.content);
   this.record('input','Message received','The active conversation acknowledged an input. Whether it steers the current turn is still open.',d);
   return true
  }
  const run=d.turn_id||d.run_id;
  if(!run||!d.id||d.author!=='Nova'||(d.turn_id&&d.run_id&&d.turn_id!==d.run_id))return false;
  if(!['message_start','message_context','message_segment','message_end'].includes(t))return false;
  let turn=this.turns.get(run);
  if(!turn){
   if(!d.reply_to&&!q&&!d.reply_to_ids?.some(Boolean)&&!d.request_ids?.some(Boolean))return false;
   turn={id:d.id,rev:-1,segments:0,closed:false};
   this.remember(this.turns,run,turn,60)
  }
  if(turn.closed||d.id!==turn.id)return false;
  const revision=Number.isInteger(d.input_revision)?d.input_revision:-1;
  if(t==='message_start'){
   if(turn.started||turn.rev>=0)return false;
   turn.started=true;turn.rev=revision;
   this.record('start','Reply started','NovaChat associated this reply with a specific turn. Individual model calls are outside this signal.',d)
  }else if(t==='message_context'){
   if(revision<=turn.rev)return false;
   turn.rev=revision;
   for(const key of Array.isArray(d.request_ids)?d.request_ids:[]){
    const r=this.requests.get(key);if(r)r.applied=true
   }
   this.record('apply','Revision '+revision+' applied','Pending input is now part of this turn. Approval of an earlier draft cannot cover the new version.',d)
  }else if(t==='message_segment'){
   if(!Number.isInteger(d.segment_index)||d.segment_index<=turn.segments||d.delivery!=='delivered')return false;
   turn.segments=d.segment_index;
   this.audit(d);
   this.line('Nova',d.content);
   this.record('segment','Part '+d.segment_index+' delivered','This committed segment belongs to its own input revision. The turn may continue.',d)
  }else{
   turn.closed=true;
   if(d.delivery==='delivered'){
    if(!turn.segments){
     if(d.segment_count>0)this.record('unknown','Earlier segments unavailable','This observer joined after part of the reply. Segment verdicts are unavailable.',d);
     else this.audit(d);
     this.line('Nova',d.content)
    }else if(d.segment_count>turn.segments)this.record('unknown','Receipt gap','Some segments were outside this connection. Check NovaChat for the complete reply.',d);
    this.record('delivered','Reply delivered','NovaChat confirmed delivery. This receipt alone cannot prove a requested action happened.',d)
   }else{
    const label={empty:'No reply',suppressed:'Reply suppressed',error:'Reply failed',cancelled:'Reply cancelled',unavailable:'Nova unavailable'}[d.delivery]||'No confirmed delivery';
    this.record('end',label,'There is no normal final delivery for this turn. Already delivered parts keep their own receipts.',d,{warning:true})
   }
   for(const key of Array.isArray(d.request_ids)?d.request_ids:[])if(this.requests.has(key))this.requests.get(key).finished=true
  }
  return prev!==this.sequence
 }
}
if(typeof module!=='undefined'&&module.exports)module.exports=ObsSignals;
