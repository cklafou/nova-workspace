# Last updated: 2026-12-29 00:35:18
# @nova: Exercise gateway discovery, phone layouts, the watch preview and session expiry with a disposable browser.
from __future__ import annotations

import socket
import threading
import time
from pathlib import Path


def main():
    import uvicorn
    from playwright.sync_api import sync_playwright
    from nova.gateway.access import PreviewAccess
    from nova.gateway.routes import Gateway
    from nova.gateway.server import create_app

    temp = Path(__file__).parent / "Temp"
    temp.mkdir(exist_ok=True)
    access = PreviewAccess()
    with socket.socket() as sock, sync_playwright() as pw:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        origin = f"http://127.0.0.1:{port}"
        gateway = Gateway(status=lambda: {"state": "offline"})
        app = create_app(port, access, gateway)
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning", access_log=False,
                                              proxy_headers=False, ws="none", lifespan="off"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(.03)
            assert server.started
            chrome = pw.chromium.launch(channel="chrome", headless=True)
            page = chrome.new_page()
            page.set_default_timeout(4500)
            requests = []
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("request", lambda req: requests.append(req.url))
            page.on("websocket", lambda _: errors.append("Unexpected WebSocket"))
            page.goto(origin + "/#preview=" + access.token)
            page.get_by_text("Clock responded", exact=True).wait_for()
            assert page.url == origin + "/"
            assert page.locator("#overview [data-chat]").inner_text() == "Offline"
            assert not page.evaluate("localStorage.length || sessionStorage.length")
            assert next(url for url in requests if "/v1/" in url).endswith("/v1/manifest")
            def tap(selector):
                page.locator(selector).click()
                page.locator("#missing:enabled").wait_for(state="attached")
            def capture(name):
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert page.locator("nav button[aria-current]").is_visible()
                page.screenshot(path=temp / (name + ".png"), full_page=True, animations="disabled")
            for width, height in [(390,844), (320,625), (1360,840)]:
                page.set_viewport_size({"width": width, "height": height})
                tap("nav [data-to=overview]")
                capture(f"home{width}")
                tap("#chatInfo")
                assert page.locator("#chatNote").is_visible()
                tap("#chatInfo")
                tap("[data-to=routes].row")
                tap("#missing")
                assert "Missing" in page.locator("#result").inner_text()
                capture(f"routes{width}")
                tap("nav [data-to=glance]")
                tap(".round")
                assert page.locator("#glance [data-body]").inner_text() == "Reached"
                capture(f"watch{width}")
            gateway.clock = lambda: (_ for _ in ()).throw(ImportError())
            gateway.status = lambda: {"state": "enabled"}
            tap("nav [data-to=overview]")
            assert page.locator("#overview [data-body]").inner_text() == "Missing"
            assert page.locator("#overview [data-chat]").inner_text() == "Enabled"
            access.expires = 0
            page.locator("#overview .cta").click()
            page.locator("#alert").wait_for()
            assert "Session closed" in page.locator("#alert").inner_text()
            assert page.locator("#overview [data-chat]").inner_text() == "Unknown"
            assert all(url.startswith(origin + "/") and "?" not in url for url in requests)
            assert not errors, errors
            chrome.close()
            print("Passed phone, route map, watch, missing capability and session expiry at 320/390/1360.")
        finally:
            server.should_exit = True
            thread.join(4)


if __name__ == "__main__":
    main()
