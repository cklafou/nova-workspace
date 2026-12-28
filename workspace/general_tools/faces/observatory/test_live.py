# Last updated: 2026-12-29 00:35:18
# @nova: Exercise the real ResponseEvents contract over a disposable loopback socket with invented messages only.
from pathlib import Path
import asyncio,importlib.util,json,sys
here=Path(__file__).resolve().parent
if __name__=='__main__':
    from playwright.async_api import async_playwright
    from websockets.asyncio.server import serve
    face=Path(sys.argv[1])/'workspace/general_tools/faces/nova_chat' if len(sys.argv)>1 else here.parent/'nova_chat'
    spec=importlib.util.spec_from_file_location('response_events',face/'response_events.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
async def main(stack):
    testfile=here/'Temp'/'Observatory.html'
    sent=asyncio.Queue()
    outgoing=[]
    async def handler(ws):
        assert ws.request.path=='/ws'
        assert ws.request.headers['Sec-WebSocket-Protocol']=='nova-chat, nova-session.fixture'
        outgoing.append(ws)
        for event in [{'type':'sessions_init','active_id':'fiction','sessions':[],'chat_only':False},{'type':'history','content':'do not show'}]:
            await ws.send(json.dumps(event))
        async for txt in ws:
            await sent.put(json.loads(txt))
    async with serve(handler,'127.0.0.1',0,subprotocols=['nova-chat']) as listener, async_playwright() as pw:
        port=listener.sockets[0].getsockname()[1]
        chrome=await pw.chromium.launch(channel='chrome',headless=True)
        page=await chrome.new_page(viewport={'width':1320,'height':970})
        page.set_default_timeout(3800)
        # Only the test page sees the ephemeral server. No connection to port 8765.
        await page.add_init_script("""window.WebSocket=class extends WebSocket{constructor(address,protocols){
          if(address!=='ws://127.0.0.1:8765/ws')throw Error('Unrecognized address');
          super('ws://127.0.0.1:%d/ws',protocols)}}"""%port)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        await page.goto(testfile.as_uri())
        await page.locator('.portal[data-launch=chat]').click()
        await page.locator('[data-chat=launcher]').click()
        assert 'Observatory.cmd' in await page.inner_text('#choices') and not outgoing
        await page.get_by_role('button',name='Got it').click()
        assert not await page.locator('[data-chat=connect]').count()
        # Use an ephemeral loopback origin with all real controller hooks replaced.
        import desktop,threading
        from unittest.mock import patch
        mode=['available']
        desk=desktop.LocalDesk(0,workspace=here/'Temp',page=testfile,check=lambda:mode[0],
            start=lambda:False,transition=lambda:False,power=lambda:'offline',
            people=lambda:{'users':['Example','Codex'],'active':'Example'})
        stack.enter_context(desk)
        stack.enter_context(patch.object(desktop,'socket_protocol',return_value='nova-session.fixture'))
        threading.Thread(target=desk.serve_forever,daemon=True).start()
        stack.callback(desk.shutdown)
        await page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(desk.origin+'/') else r.abort())
        await page.goto(desk.origin+'/')
        await page.locator('.portal[data-launch=chat]').click()
        await page.locator('[data-chat=pair]').click()
        await page.frame_locator('iframe[title="Atlas"]').locator('.atlasHead').wait_for()
        atlas=next(f for f in page.frames if f.parent_frame is page.main_frame)
        async def a(k):
            if k in ('connect','disconnect'):
                await page.locator('[data-chat="'+k+'"]').click()
            else:
                await atlas.locator('[data-ob="'+k+'"]:visible').first.click()
        def target(expr):
            return atlas if 'activeObs()' in expr or 'obs.replay' in expr else page
        async def ev(expr):return await target(expr).evaluate(expr.replace('signalsObs.','feed.'))
        async def wait(expr):await target(expr).wait_for_function(expr.replace('signalsObs.','feed.'))
        await a('live');assert not outgoing
        await a('connect');await wait('obs.linked')
        socket=outgoing[0]
        async def send(data):await socket.send(json.dumps(data))
        async def say(message,n):
            await page.fill('#obsInput',message)
            await page.press('#obsInput','Enter')
            req=await asyncio.wait_for(sent.get(),2)
            assert req['content']==message and req['type']=='message' and req['register']=='text'
            assert req['speaker']=='Codex'
            key=req['request_id']
            await send(dict(type='user_message',request_id=key,id=n,conversation_id='fiction',content=message,author=req['speaker']))
            return key
        await send(dict(type='users_changed',users=['Example','Codex'],active='Example'))
        await page.select_option('#whoDesk','Codex')
        q1=await say('Ten minutes',1)
        stream=module.ResponseEvents(author='Nova',message_id='m',run_id='synthetic',reply_to=1,request_id=q1,conversation_id='fiction')
        await send(stream.event('message_start'))
        await send(dict(type='user_message',id=333,conversation_id='other',content='private'))
        await send(dict(type='nova_activity',id='m',directive='write',detail='private'))
        await send(dict(type='think_token',token='private'))
        await wait('signalsObs.events.length===2')
        assert 'replying' in await page.inner_text('#replyStatus')
        q2=await say('Make it five',2)
        await send(dict(type='queued',request_id=q2,reply_to=2,mode='steer'))
        await wait("activeObs().step==='steer'")
        await a('freeze')
        stream.apply_inputs([dict(request_id=q2,reply_to=2)],1)
        await send(stream.event('message_context'))
        await wait("signalsObs.events.at(-1).step==='apply'")
        assert await ev("activeObs().step==='steer'")
        await a('thaw')
        assert await ev("activeObs().step==='apply'")
        await stream.on_audit(dict(status='PASS',input_revision=1))
        receipt=stream.prepare_segment('Five.',dict(turn_id='synthetic',segment_index=1,input_revision=1,audit=stream.audit))
        stream.commit_segment(receipt)
        await send(receipt)
        await send(receipt)
        await send(stream.event('message_end',content='Five.',delivery='delivered'))
        await wait("activeObs().step==='delivered'")
        assert not await page.inner_text('#replyStatus')
        assert await ev("signalsObs.lines.length===3 && signalsObs.events.length===8 && signalsObs.events[5].title==='Witness · PASS'")
        assert not await ev("document.body.innerText.includes('private') || document.body.innerText.includes('do not show') || JSON.stringify(localStorage).includes('Make it five')")
        await page.screenshot(path=here/'Temp'/'socket.png')
        await a('captured');await a('seek-5')
        assert await ev("activeObs().title==='Witness · PASS'")
        await a('live');await page.fill('#obsInput','discard draft')
        for tool in ['chat','atlas']:
            button=page.locator('#dock [data-launch='+tool+']')
            await button.click()
            assert await page.locator('[data-window='+tool+']').is_hidden()
            await button.click()
            assert await page.locator('[data-window='+tool+']').is_visible()
        assert await ev("obs.linked&&feed.events.length===8") and await page.input_value('#obsInput')=='discard draft'
        await page.locator('#dock [data-act=home]').click()
        await page.locator('#restore').click()
        assert await page.input_value('#obsInput')=='discard draft' and len(outgoing)==1
        await send(dict(type='session_switched',session_id='new',history=[]))
        await wait("signalsObs.session==='new'")
        await wait("!obs.replay.length")
        assert await ev("!obs.draft&&!signalsObs.lines.length&&!signalsObs.events.length")
        assert sent.empty()
        mode[0]='controller'
        await send(dict(type='sessions_init',active_id=None,chat_only=True))
        await wait("signalsObs.chatOnly")
        assert await page.is_disabled('#obsInput')
        assert 'Choose Start Nova' in await page.inner_text('#obsLines')
        await a('disconnect');assert not await ev('obs.linked')
        await page.locator('[data-chat=power]:visible').first.wait_for()
        assert sent.empty() and not errors,errors
        print('Loopback passed. Two explicit messages, eight receipts, no duplicates, paused view, replay, switch, chat-only and disconnect.')
        await chrome.close()
if __name__=='__main__':
    from contextlib import ExitStack
    with ExitStack() as stack:
        asyncio.run(main(stack))
