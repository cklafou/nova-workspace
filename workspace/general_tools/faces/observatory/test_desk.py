# @nova: Verify the local desk with disposable documents and an inert NovaChat controller.
import socket,tempfile,threading
from http.client import HTTPConnection
from pathlib import Path

def verify_desk():
    from desktop import LocalDesk,controller
    from playwright.sync_api import sync_playwright
    here=Path(__file__).resolve().parent
    with socket.socket() as unused:
        unused.bind(('127.0.0.1',0))
        port=unused.getsockname()[1]
        assert controller(port)=='offline','A closed loopback port must offer Start NovaChat'
        unused.listen(1)
        assert controller(port)=='busy','An unresponsive listener must block duplicate startup'
    print('Real closed and unresponsive loopback ports passed.',flush=True)
    calls=[]
    state=['offline']
    power=[None]
    with tempfile.TemporaryDirectory() as temp:
        ws=Path(temp).resolve()
        folder=ws/'Orient'
        folder.mkdir()
        for k in ('README','ARCHITECTURE','OPERATIONS'):
            (folder/(k+'.md')).write_text('# Example '+k+'\n\nA fictional guide.\n'+('\n\nA line of text.'*120),encoding='utf8')
        with LocalDesk(0,ws,check=lambda:state[0],start=calls.append,transition=lambda:power[0],people=lambda:{'users':['A'],'active':'A'}) as service:
            threading.Thread(target=service.serve_forever,daemon=True).start()
            try:
                def request(path,method='GET',headers=None):
                    c=HTTPConnection('127.0.0.1',service.server_port,timeout=3)
                    c.request(method,path,headers=headers or {})
                    r=c.getresponse()
                    r.read()
                    c.close()
                    return r.status
                token={'X-Observatory':service.token}
                assert request('/speakers')==403 and request('/speakers',headers=token)==200
                assert request('/docs/start')==403
                assert request('/docs/start',headers=token)==200
                assert request('/docs/other',headers=token)==404
                assert request('/open-chat','POST',token)==403
                assert request('/open-chat','POST',dict(token,Origin='http://example.invalid'))==403
                assert request('/open-chat','POST',{'Origin':service.origin})==403
                assert request('/',headers={'Host':'example.invalid'})==403
                assert not calls
                with sync_playwright() as pw:
                    chrome=pw.chromium.launch(channel='chrome',headless=True)
                    pg=chrome.new_page(viewport={'width':1360,'height':830})
                    pg.set_default_timeout(5500)
                    errors=[]
                    pg.on('pageerror',lambda e:errors.append(str(e)))
                    pg.on('websocket',lambda s:errors.append('Unexpected socket'))
                    def route(r):
                        if r.request.url.startswith(service.origin+'/'):r.continue_()
                        elif r.request.url=='http://127.0.0.1:8765/':r.fulfill(body='<h1>Test controller</h1>',content_type='text/html')
                        else:errors.append(r.request.url[:50]);r.abort()
                    pg.route('**/*',route)
                    pg.goto(service.origin)
                    find=pg.locator
                    click=pg.click
                    def drag(selector,x,y):
                        r=find(selector).bounding_box()
                        xx=r['x']+r['width']/2
                        yy=r['y']+r['height']/2
                        pg.mouse.move(xx,yy)
                        pg.mouse.down()
                        pg.mouse.move(xx+x,yy+y,steps=12)
                        pg.mouse.up()
                        pg.wait_for_timeout(140)
                    def geom():return find('[data-window=docs]').bounding_box()
                    assert find('.portal').count()==3
                    drag('#dock [data-launch=docs]',515,-150)
                    pg.get_by_role('heading',name='Example README').wait_for()
                    x=geom()['x']
                    drag('.grip',-51,20)
                    assert geom()['x']<x-30
                    width=geom()['width']
                    drag('.handle',-128,-38)
                    assert geom()['width']<width-100
                    drag('.grip',-850,0)
                    assert pg.evaluate("views.get('docs').mode==='left'")
                    click('[data-win=max]')
                    click('[data-doc=architecture]')
                    pg.get_by_role('heading',name='Example ARCHITECTURE').wait_for()
                    pg.fill('#findDoc','fictional')
                    assert find('.match').count()==1
                    pg.fill('#findDoc','')
                    pg.eval_on_selector('.docText','e=>e.scrollTop=234')
                    click('#dock [data-act=home]')
                    assert find('#welcome').is_visible()
                    click('#restore')
                    assert pg.eval_on_selector('.docText','e=>e.scrollTop')==234
                    (folder/'ARCHITECTURE.md').write_text('# Updated guide\n\n'+'A line of text.\n\n'*120,encoding='utf8')
                    pg.get_by_role('heading',name='Updated guide').wait_for(timeout=9000)
                    assert pg.eval_on_selector('.docText','e=>e.scrollTop')==234
                    print('Move, resize, snap, maximize, hide, restore, local search and polling passed.',flush=True)
                    click('[data-act=arrange]')
                    click('[data-act=study]')
                    files=pg.frame_locator('iframe[title="Source files"]')
                    files.locator('.lessons3 button').first.click()
                    click('[data-act=arrange]')
                    click('[data-act=save]')
                    click('#dock [data-act=home]')
                    click('[data-act=arrange]')
                    click('[data-act=load]')
                    assert find('.window:visible').count()==2 and geom()['width']<660
                    click('#dock [data-act=home]')
                    click('.portal[data-launch=atlas]')
                    atlas=pg.frame_locator('iframe[title="Atlas"]')
                    atlas.locator('[data-ob=node-turn]:visible').first.click()
                    atlas.locator('#obsSide .obsFile').first.click()
                    pg.wait_for_function("activeWindow().id==='files'&&views.get('files').frame.contentWindow.eval('focusPath===turn3')")
                    click('#dock [data-launch=walk]')
                    walk=pg.frame_locator('iframe[title="Workflows"]')
                    walk.locator('[data-tour="2"]').first.click()
                    walk.locator('[data-delta="1"]').first.click()
                    assert not calls
                    click('#dock [data-act=home]')
                    click('.portal[data-launch=chat]')
                    find('[data-chat=start]').wait_for()
                    pg.screenshot(path=here/'Temp'/'desktop-chat.png')
                    click('[data-chat=start]')
                    pg.wait_for_function("chatState==='starting'")
                    assert calls==[ws]
                    state[0]='controller'
                    pg.frame_locator('iframe[title="Original NovaChat controller"]').get_by_text('Test controller').wait_for()
                    click('[data-window=controller] [data-win=close]')
                    assert find('#obsInput').is_disabled()
                    power[0]='powering'
                    state[0]='offline'
                    click('[data-chat=retry]')
                    pg.get_by_role('heading',name='Starting Nova…').wait_for()
                    assert find('[data-chat=start]').count()==0
                    assert service.status(True)=='powering' and calls==[ws]
                    power[0]=None
                    state[0]='available'
                    find('[data-chat=connect]').wait_for()
                    assert calls==[ws] and not errors,errors
                    print('Saved layout, code routes, workflows, chat startup, embedded controller and availability passed.',flush=True)
                    for width in (900,390,320):
                        pg.set_viewport_size({'width':width,'height':820})
                        click('#dock [data-act=home]')
                        click('.portal[data-launch=docs]')
                        assert pg.evaluate('document.documentElement.scrollWidth<=innerWidth')
                        assert geom()['x']>=0 and geom()['x']+geom()['width']<=width+1
                        if width<700:assert find('.window:visible').count()==1
                    assert not errors,errors
                    chrome.close()
                    print('Compact layouts passed.')
            finally:
                service.shutdown()
if __name__=='__main__':
    verify_desk()
