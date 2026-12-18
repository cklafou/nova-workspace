// @nova: Check event isolation, candidate identity, queue races, limits and delivery without a running model.
const assert=require('node:assert/strict');
const Signals=require('./signals.js');
const feed=new Signals();
const push=d=>feed.accept(d);
const start=()=>push({type:'sessions_init',active_id:'conversation'});
const msg=(type,more={})=>({type,author:'Nova',id:'message',request_id:'q',conversation_id:'conversation',turn_id:'turn',run_id:'turn',input_revision:0,...more});
const last=()=>feed.events.at(-1);
const verdict={input_revision:0,status:'PASS',turn_id:'turn'};
const delivery={delivery:'delivered',content:'Example'};
const end=(audit,more={})=>push(msg('message_end',{...delivery,audit,...more}));
assert.equal(push(msg('message_start')),false);
start();
for(const type of ['history','nova_activity','tool_call','token','think_token','processing_end','auto_think_start','queue_cleared'])assert.equal(push(msg(type)),false);
assert.equal(push(msg('user_message',{conversation_id:'another'})),false);
assert.equal(push(msg('message_start',{register:'voice',run_id:'other'})),false);
assert.equal(push({type:'queued',request_id:'unknown',mode:'steer'}),false);
assert.equal(feed.events.length,0);
push(msg('user_message',{id:'m1',content:'First',author:'User'}));
push(msg('message_start'));
push(msg('user_message',{id:'m2',request_id:'q2',content:'Next',author:'User'}));
push({type:'queued',mode:'steer',reply_to:'m2',request_id:'q2'});
assert.equal(last().step,'steer');
push(msg('message_context',{input_revision:1,request_ids:['q','q2']}));
assert.equal(last().step,'apply');
assert.equal(push({type:'queued',mode:'steer',reply_to:'m2',request_id:'q2'}),false);
assert.equal(push(msg('message_context',{input_revision:1})),false);
end(verdict,{input_revision:1});
assert.equal(feed.events.at(-2).step,'unknown');
assert.equal(push(msg('message_end',{...delivery,audit:verdict})),false);
for(const status of ['PASS','NOT_RUN','INCOMPLETE','ERROR','CONCERN','???']){
 start();end({...verdict,status});
 assert.equal(feed.events[0].step,status==='NOT_RUN'?'skipped':status==='???'?'unknown':'audit');
 assert.equal(last().step,'delivered')
}
for(const audit of [null,{status:'PASS'},{...verdict,turn_id:'other'}]){
 start();end(audit);assert.notEqual(feed.events[0].step,'audit')
}
for(const result of ['empty','error','cancelled','suppressed','unavailable']){
 start();end(verdict,{delivery:result});
 assert.equal(feed.events.length,1);assert.equal(last().step,'end');assert.equal(feed.lines.length,0)
}
start();push(msg('message_start'));
const segment=msg('message_segment',{...delivery,audit:verdict,segment_index:1});
push(segment);push(segment);end(verdict,{segment_count:1});
assert.equal(feed.lines.length,1);assert.equal(feed.events.filter(e=>e.step==='audit').length,1);
start();
for(let id=1;id<=192;id++)push(msg('user_message',{id,content:'User text',request_id:'q'+id}));
assert.equal(feed.events.length,160);assert.equal(feed.omitted,32);assert.equal(feed.lines.length,30);
assert.equal(JSON.stringify(feed.events).includes('User text'),false);
push({type:'session_switched',session_id:'another'});
assert.equal(feed.lines.length+feed.events.length+feed.requests.size+feed.turns.size,0);
assert.equal(push(msg('message_start')),false);
console.log('Receipt checks passed');
