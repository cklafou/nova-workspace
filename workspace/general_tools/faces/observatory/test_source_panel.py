# Last updated: 2026-12-29 09:37:56
# @nova: Exercise file edits, live search, guide routing, revocation and offline navigation in a disposable workspace.
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import time

HERE = Path(__file__).resolve().parent
GATEWAY = "workspace/nova_body/nova/gateway/routes.py"
DESK = "workspace/general_tools/faces/observatory/desk.js"
TEST = "workspace/nova_body/tests/test_reader.py"


def verify_reader():
    from desktop import LocalDesk
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        repo = Path(tmp)
        def git(*args):
            subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True,
                           env={k:v for k,v in os.environ.items() if not k.upper().startswith("GIT_")})
        def write(path, body):
            file = repo / path
            file.parent.mkdir(parents=True, exist_ok=True)
            pending = file.with_suffix(".tmp")
            pending.write_text(body, encoding="utf-8")
            os.replace(pending, file)
        content = "# @nova: Find the fictional clock.\n" + "".join(f"item_{i} = {i}\n" for i in range(140))
        write(GATEWAY, content)
        write(DESK, "// @nova: Handle the test desk.\nconst route = 'fixture';\n")
        write(TEST, "# @nova: Check a fixture.\ndef test_widget(): pass\n")
        write("workspace/general_tools/ignored.py", "forbidden")
        git("init", "-q")
        git("add", "--", GATEWAY, DESK, TEST)
        browser = pw.chromium.launch(channel="chrome", headless=True)
        with LocalDesk(0, repo / "workspace", check=lambda:"offline", transition=lambda:None,
                       power=lambda:None, start=lambda _:None, people=lambda:None) as service:
            threading.Thread(target=service.serve_forever, daemon=True).start()
            try:
                page = browser.new_page(viewport={"width":1340, "height":880})
                page.set_default_timeout(9000)
                errors, reads = [], []
                page.on("pageerror", lambda error: errors.append(str(error)[:120]))
                def route(request):
                    url = request.request.url
                    if not url.startswith(service.origin + "/"):
                        errors.append("Unexpected request")
                        return request.abort()
                    if url.startswith(service.origin + "/source?"):
                        reads.append(url)
                    request.continue_()
                page.route("**/*", route)
                page.goto(service.origin + "/")
                el = page.locator
                click = lambda selector: el(selector).click()
                click("#dock [data-launch=files]")
                el(".sourceLine").first.wait_for()
                assert el(".sourceResults button").count() == 3
                assert el(".sourceHeading h2").inner_text() == "routes.py"
                el(".sourceQuery input").fill("fictional clock")
                assert el(".sourceResults button").count() == 1
                el(".sourceQuery input").fill("")
                click("[data-group=Tests]")
                assert el(".sourceResults button").count() == 1
                click(".sourceResults button")
                page.wait_for_function("document.querySelector('.sourceHeading h2').textContent==='test_reader.py'")
                click("[data-group=Gateway]")
                click(".sourceResults button")
                page.wait_for_function("document.querySelector('.sourceHeading h2').textContent==='routes.py'")
                el(".sourceTools input").fill("item_70")
                assert el(".sourceMatches").inner_text() == "1 / 1"
                before = el(".sourceCode").evaluate("c=>c.scrollTop")
                assert before > 0
                start = time.monotonic()
                write(GATEWAY, content.replace("item_95 = 95", "latest_change = '<img src=x onerror=alert(1)>'"))
                el(".changedLine").first.wait_for(timeout=5000)
                seconds = time.monotonic() - start
                assert abs(el(".sourceCode").evaluate("c=>c.scrollTop") - before) < 2
                assert el(".sourceCode img").count() == 0
                assert el(".changedLine").first.get_attribute("data-n") == "97"
                click("[data-src=edit]")
                assert el(".sourceCode").evaluate("c=>c.scrollTop") > before
                click("[data-src=wrap]")
                assert el(".sourceCode").evaluate("c=>c.classList.contains('softWrap')")
                print(f"Edit visible after {seconds:.2f}s. Search, scroll, changed line, inert markup and wrap passed.", flush=True)
                click("[data-src=guide]")
                page.frame_locator('iframe[title="Source files"]').locator(".lessons3 button").first.wait_for()
                assert "No matching diagram" in el(".sourceStatus").inner_text()
                click("[data-src=live]")
                assert el(".sourceHeading h2").inner_text() == "routes.py"
                page.evaluate("path=>openPanel('files',{key:path})", DESK)
                page.wait_for_function("document.querySelector('.sourceHeading h2').textContent==='desk.js'")
                click("[data-src=guide]")
                page.wait_for_function("views.get('files').frame.contentWindow.eval('focusPath')===" + repr(DESK))
                click("[data-src=live]")
                page.wait_for_function("document.querySelector('.sourceHeading h2').textContent==='desk.js'")
                click("#dock [data-launch=files]")
                count = len(reads)
                page.wait_for_timeout(3200)
                assert len(reads) == count
                click("#dock [data-launch=files]")
                page.set_viewport_size({"width":360, "height":770})
                click("[data-src=browse]")
                click("[data-group=Tests]")
                click(".sourceResults button")
                page.wait_for_function("document.querySelector('.sourceHeading h2').textContent==='test_reader.py'")
                assert el(".sourceTools").evaluate("e=>e.scrollWidth<=e.clientWidth+1")
                git("rm", "--cached", "-q", "--", TEST)
                page.wait_for_function("!document.querySelector('.sourceCode').textContent && document.querySelector('.sourceResults button')===null", timeout=5200)
                assert not errors, errors
                print("Guided map, links, pause, compact reader and immediate untracking passed.", flush=True)
                page.close()
            finally:
                service.shutdown()
        page = browser.new_page(offline=True)
        page.goto((HERE / "Temp/Observatory.html").as_uri())
        page.locator("#dock [data-launch=files]").click()
        page.frame_locator('iframe[title="Source files"]').locator(".lessons3 button").first.wait_for()
        assert not page.locator(".sourceSwitch").count()
        assert "Dec 19" in page.locator(".guideStamp").inner_text()
        print("File opened offline with the guided source archive.", flush=True)
        browser.close()


if __name__ == "__main__":
    verify_reader()
