# Last updated: 2026-12-29 00:35:18
# @nova: Follow an observed action into a live source line and back using an isolated desk and mock worker.
from pathlib import Path
import subprocess
import tempfile
import threading

from desktop import LocalDesk
from playwright.sync_api import sync_playwright

CHAT = "workspace/general_tools/faces/nova_chat/server.py"
DESK = "workspace/general_tools/faces/observatory/desktop.py"
BODY = "workspace/nova_body/nova/runtime/demo.py"


def verify_atlas():
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        root = Path(tmp)
        for path, text in [(CHAT, "# example\n"*50+"def api_version(): pass\n"),
                           (DESK, "conn.request('GET','/api/version')\n"),
                           (BODY, "import general_tools.faces.nova_chat.server\n")]:
            file = root/path
            file.parent.mkdir(exist_ok=True,parents=True)
            file.write_text(text, encoding="utf-8")
        for cmd in [["init","-q"],["add","--",CHAT,DESK,BODY]]:
            subprocess.run(["git",*cmd],cwd=root,check=True,capture_output=True)
        polls, errors, state, queue = [], [], ["online"], []
        def feed(after,epoch):
            polls.append(after)
            if state[0]!="online":
                return {"state":state[0]}
            rows=list(queue)
            queue.clear()
            return {"state":"online","chatOnly":True,"cursor":0,"epoch":"sample","functions":1,"events":rows}
        with LocalDesk(0,root/"workspace",check=lambda:"controller",transition=lambda:None,
                       people=lambda:None, power=lambda:"offline", start=lambda _:None, atlas_source=feed) as desk:
            threading.Thread(target=desk.serve_forever,daemon=True).start()
            try:
                browser = pw.chromium.launch(channel="chrome",headless=True)
                page = browser.new_page(viewport={"width":1440,"height":900})
                page.set_default_timeout(11000)
                page.on("pageerror", lambda e:errors.append(str(e)[:200]))
                page.route("**/*",lambda r:r.continue_() if r.request.url.startswith(desk.origin+"/") else r.abort())
                page.goto(desk.origin+"/")
                loc, click = page.locator, page.click
                click("#dock [data-launch=atlas]")
                loc("[data-atlas=probe]:enabled").wait_for()
                assert loc(".atStar").count()==3
                click("[data-atlas=probe]")
                loc(".atStar.lit").first.wait_for()
                last = loc(".atRecent button")
                last.hover()
                queue.append({"kind":"call","from":"","to":BODY,"symbol":"other_call","at":1,"line":1})
                page.wait_for_timeout(5200)
                assert not queue and "server.py" in last.inner_text()
                last.click()
                loc(".atTarget[data-n='51']").wait_for()
                assert "api_version" in loc(".atTarget").inner_text()
                click("[data-src=atlas]")
                loc(".atEdges h3").filter(has_text="server.py").wait_for()
                assert "Serves" in loc(".atEdges").inner_text() and "Imported by" in loc(".atEdges").inner_text()
                click("[data-atlas=activity]")
                click("[data-atlas=pause]")
                page.wait_for_timeout(350)
                count = len(polls)
                page.wait_for_timeout(1100)
                assert len(polls)==count
                state[0]="offline"
                click("[data-atlas=pause]")
                loc(".atState").filter(has_text="offline").wait_for()
                state[0]="online"
                loc("[data-atlas=probe]:enabled").wait_for()
                click("[data-atlas=guide]")
                page.frame_locator('iframe[title="Atlas"]').locator(".atlasHead").wait_for()
                click("[data-atlas=map]")
                page.set_viewport_size({"width":390,"height":825})
                click("[data-star=runtime]")
                loc(".atEdges h3").filter(has_text="Runtime").wait_for()
                assert loc(".liveAtlas").evaluate("p=>p.scrollWidth<=p.clientWidth+1")
                click("#dock [data-launch=atlas]")
                page.wait_for_timeout(400)
                count=len(polls)
                page.wait_for_timeout(1200)
                assert len(polls)==count and not errors, errors
                browser.close()
                print("Map, call, source jump, return, pause, reconnect, guide, compact and minimize passed.")
            finally:
                desk.shutdown()


if __name__=="__main__":
    verify_atlas()
