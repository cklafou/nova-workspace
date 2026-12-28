# Last updated: 2026-12-29 04:36:41
# @nova: Verify navigation, example branches, source anchors and Atlas layout offline.
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
if __name__!='__main__':
    __test__=False

def run_ui():
 from playwright.sync_api import sync_playwright
 out=here/'Temp';out.mkdir(exist_ok=True)
 with sync_playwright() as pw:
  browser=pw.chromium.launch(channel='chrome',headless=True)
  for width in map(int,sys.argv[1:] or [-1360,-390,-1040,-320]):
   path=here.parent/'Observatory.html' if width>0 else out/'legacy'/'Observatory.html'
   w=abs(width)
   pg=browser.new_page(viewport={'width':w,'height':970},offline=True)
   pg.set_default_timeout(3500)
   issues=[]
   def error(e):
    print('Browser error',ascii(e.stack),flush=True);issues.append(str(e))
   pg.on('pageerror',error)
   pg.on('websocket',lambda s:issues.append('WebSocket opened'))
   pg.on('request',lambda q:issues.append(q.url[:50]) if q.url.startswith('http') else None)
   pg.goto(path.as_uri())
   loc,ev=pg.locator,pg.evaluate
   def shot(name):
    assert not issues,issues
    if w in (320,390,1360):pg.screenshot(path=out/(name+str(w)+'.png'))
    layout=ev("""()=>[document.documentElement.scrollWidth,innerWidth, [...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().right>innerWidth+3&&!e.closest('.rail,.pathway,.routeList,.codeRow3,.obsSteps,.obsCard,.heroObs,.matches,.skyBox')).slice(0,4).map(e=>e.className)]""")
    if layout[0]>w+1:print('OVER',name,w,layout,flush=True);issues.append(name)
   def click(s):loc(s).first.click()
   def a(k):click('[data-ob="'+k+'"]')
   def nav(k):click('nav [data-go='+k+']')
   shot('home')
   a('demo');shot('demo')
   if ev('!!obs.playing'):a('play')
   assert ev("activeObs().step==='input'")
   a('next');a('play');a('play')
   ev("""()=>{const el=$('#seekObs');el.value=4;el.dispatchEvent(new Event('input',{bubbles:true}));if(el!==$('#seekObs')||obs.pos!==4)throw Error('Lost slider')}""")
   a('case-queue');a('seek-3');assert 'Too late' in loc('.obsInfo h2').text_content()
   assert loc('.obsStep[aria-pressed=true]').count()==1 and loc('.obsArc').count()==1
   a('case-skip');a('seek-5');assert 'verdict' in loc('.obsInfo h2').text_content()
   a('case-correct');a('seek-4');ev("window.scrollTo(0,0)");shot('applied')
   click('.obsPath [data-view3]');pg.wait_for_selector('.hot3')
   assert 'steering.consume' in loc('.hot3').text_content()
   pg.keyboard.press('Escape')
   a('explore');shot('explore')
   for k in ev('obsNames'):
    a('node-'+k)
    assert ev("!!document.querySelector('.obsPath [data-file]')&&!!document.querySelector('.obsPath [data-view3]')"),k
   a('node-turn');click('#obsSide .obsFile')
   assert ev('focusPath===turn3')
   click('#orbit .trailObs');assert ev("obs.selected==='turn'")
   a('live');shot('live')
   nav('home');a('history');shot('past')
   nav('walk');click('[data-tour="2"]');click('[data-delta="1"]');shot('walk')
   nav('map');click('.lessons3 button');shot('files')
   nav('team');a('more');click('#overlayBody [data-file$="/observatory"]')
   assert ev("focusPath===obsBase.slice(0,-1)")
   for k in ev("Object.keys(blobs3).filter(k=>blobs3[k].obs)"):
    ev("k=>jump3(k)",k);click('.toggles3 [data-view3]');pg.wait_for_selector('.hot3')
    assert 'Observatory' in loc('.meta3').text_content()
    pg.keyboard.press('Escape')
   nav('team');a('more');click('#overlayBody [data-go="baseline"]')
   nav('home');a('resume');assert ev("cur==='baseline'")
   nav('atlas');a('demo');a('seek-5');nav('home');a('resume');assert ev("obs.pos===5&&cur==='atlas'")
   nav('atlas');a('explore');a('node-control')
   click('#obsSide [data-file$="/observatory.js"]');click('[data-ob=return-atlas]')
   assert ev("cur==='atlas'&&obs.selected==='control'")
   assert not issues,issues
   print('passed',width,flush=True)
   pg.close()
  browser.close()

if __name__=="__main__":run_ui()
