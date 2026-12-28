# Last updated: 2026-12-29 07:06:52
# @nova: Exercise Observatory in a mobile Chromium viewport using the real gateway and synthetic controller events.
"""Run on Windows with Playwright and Chrome. The test server only accepts a random test credential on loopback."""

import os
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path

import uvicorn

try:
    from playwright.sync_api import Error as BrowserError
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

from nova.gateway.mobile import Mobile, Pairing


class Desk:
    def __init__(self):
        self.reader = True
        self.files = self
        self.chat = []
        self.room = []
        self.actions = []
        self.thread = "thread-1"
        self.mode = "on"
        self.rev = "1"

    async def snapshot(self):
        return {
            "mode": self.mode,
            "canStart": self.mode == "off",
            "room": True,
            "latest": len(self.room),
            "people": [
                {"id": "codex", "state": "active"},
                {"id": "claude", "state": "waiting"},
            ],
            "busy": bool(self.chat and self.chat[-1]["state"] == "working"),
            "tools": [
                {
                    "tool": "computer_action",
                    "duration": 418,
                    "target": "scroll",
                    "when": "2026-12-28T17:20:00",
                    "outcome": "succeeded",
                }
            ],
        }

    async def enter(self):
        return {"thread": self.thread, "messages": self.chat}

    async def events(self, after):
        return {"rows": self.room[after:], "more": False, "cursor": len(self.room)}

    async def list(self):
        return [
            {
                "path": "workspace/nova_body/nova/example.py",
                "mtime": time.time(),
                "key": "a" * 24,
                "about": "Example",
            }
        ]

    async def read(self, key):
        return {
            "rev": self.rev,
            "mtime": time.time(),
            "text": "# <script>bad()</script>\nvalue = " + self.rev,
        }

    async def act(self, name, key, text="", thread="", target="", image=""):
        self.actions.append(name)
        if name == "nova":
            if image:
                self.picture = image
            self.chat.append(
                {
                    "id": key,
                    "text": text,
                    "time": time.time(),
                    "state": "working",
                    "reply": "",
                }
            )
        if name == "start":
            self.mode = "on"
        if name == "stop":
            assert target == self.chat[0]["id"]
            for r in self.chat:
                r["state"] = "cancelled"
        if name == "workshop":
            self.room.append(
                {
                    "seq": len(self.room) + 1,
                    "participant": "cole",
                    "text": text,
                    "created_at": "2026-12-28T17:21:00",
                }
            )
        return {"state": "ok"}


@unittest.skipUnless(sync_playwright, "Optional Playwright browser test")
class PhoneBrowser(unittest.TestCase):
    def setUp(self):
        pw = sync_playwright().start()
        self.addCleanup(pw.stop)
        try:
            browser = pw.chromium.launch(channel="chrome", headless=True)
        except BrowserError as exc:
            self.skipTest(
                "Chrome required for Android layout checks: " + type(exc).__name__
            )
        self.addCleanup(browser.close)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        link = self.link = Pairing(Path(folder.name))
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        self.addCleanup(sock.close)
        link.port = sock.getsockname()[1]
        link.origin = f"http://127.0.0.1:{link.port}"
        self.desk = Desk()
        self.mobile = Mobile(link, self.desk, Path(folder.name))
        gateway = self.mobile.app()

        async def client_transport(scope, receive, send):
            # Chrome's separate worker fetch omits Playwright's page headers.
            # The test transport supplies its synthetic identity on this one static asset.
            if (
                scope["method"] == "GET"
                and scope["path"] == "/sw.js"
                and not any(k == b"x-internal-secret" for k, _ in scope["headers"])
            ):
                scope = {
                    **scope,
                    "headers": scope["headers"]
                    + [
                        (b"x-internal-secret", link.secret.encode()),
                        (b"x-verified-device", b"12/test-phone"),
                    ],
                }
            return await gateway(scope, receive, send)

        server = uvicorn.Server(
            uvicorn.Config(
                client_transport,
                proxy_headers=False,
                ws="none",
                lifespan="off",
                access_log=False,
                log_level="critical",
                log_config=None,
            )
        )
        t = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        t.start()
        self.addCleanup(t.join, 5)
        self.addCleanup(setattr, server, "should_exit", True)
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.02)
        self.assertTrue(server.started)
        context = browser.new_context(
            viewport={"width": 384, "height": 854},
            is_mobile=True,
            has_touch=True,
            extra_http_headers={
                "X-Internal-Secret": link.secret,
                "X-Verified-Device": "12/test-phone",
            },
        )
        self.addCleanup(context.close)
        self.errors = []
        page = self.page = context.new_page()
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.set_default_timeout(5500)
        page.goto(link.origin)

    def snap(self, label):
        dest = os.environ.get("OBSERVATORY_TEST_SHOTS")
        if dest:
            self.page.screenshot(path=str(Path(dest) / (label + ".png")))

    def test_galaxy(self):
        p = self.page

        def shown(selector):
            p.locator(selector).first.wait_for(state="visible")

        def tap(selector):
            p.locator(selector).first.tap()

        def fit(w, h):
            p.set_viewport_size({"width": w, "height": h})
            self.assertTrue(
                p.evaluate(
                    "document.documentElement.scrollWidth<=innerWidth && document.getElementById('scroll').scrollWidth<=innerWidth"
                )
            )

        shown("#digits")
        self.snap("pair")
        secret = self.link.issue()
        p.fill("#digits", "10000000" if secret != "10000000" else "20000000")
        tap("#pairForm button")
        shown("#alert")
        p.fill("#digits", secret)
        tap("#pairForm button")
        shown("#text")
        self.assertTrue(
            p.evaluate("""async()=>await Promise.race([
            navigator.serviceWorker.ready.then(reg=>!!reg.active),
            new Promise(resolve=>setTimeout(()=>resolve(false),4500))])""")
        )
        self.assertTrue(
            p.evaluate("""async()=>{
            const res=await fetch('/app.webmanifest');
            return res.ok && (await res.json()).display==='standalone'}""")
        )
        self.snap("home")
        for width in (320, 360, 384, 412):
            fit(width, 850)
        fit(384, 420)
        p.fill("#text", "Check on the project.")
        tap("#sendbtn")
        shown("#stop")
        fit(384, 854)
        p.fill("#text", "Please explain what changes.")
        tap("#sendbtn")
        shown("#turns article:nth-child(2)")
        tap("#stop")
        shown("#turns article:has-text('Stopped')")
        self.assertEqual(self.desk.actions, ["nova", "nova", "stop"])
        p.set_input_files(
            "#picker", str(Path(__file__).resolve().parents[1] / "nova/gateway/192.png")
        )
        shown("#imagebar")
        p.fill("#text", "Check the latest result")
        tap("#sendbtn")
        shown("#stop")
        self.assertTrue(self.desk.picture.startswith("data:image/jpeg;base64,"))
        self.desk.chat[-1]["step"] = {
            "tool": "computer_action", "target": "scroll", "outcome": "succeeded", "at": time.time(),
        }
        tap("#online")
        shown("#turns article.mine .live-step:has-text('scroll')")
        self.assertEqual(p.locator(".live-step").count(), 1)
        fit(320, 420)
        fit(384, 854)
        self.desk.chat[-1].update(
            reply=("**The latest check** passed. <img src=x onerror=bad()>\n"
                   "- First\n- **Second**\n3. Third\n4. Fourth\n```\n- **literal**\n```"),
            audit="INCOMPLETE",
            state="delivered",
        )
        tap("#online")
        shown("#turns article.nova")
        self.assertEqual(p.locator("article img").count(), 0)
        self.assertEqual(p.locator(".live-step").count(), 0)
        self.assertEqual(p.locator("article.nova strong").all_text_contents(),
                         ["The latest check", "Second"])
        self.assertEqual(p.locator("article.nova ul li").count(), 2)
        self.assertEqual(p.locator("article.nova ol").get_attribute("start"), "3")
        self.assertIn("- **literal**", p.locator("article.nova").inner_text())
        fit(320, 420)
        fit(384, 854)
        shown("#turns .audit-note:has-text('Unverified')")
        self.snap("conversation")
        self.desk.chat[-1]["audit"] = "PASS"
        tap("#online")
        p.locator("#turns .audit-note").wait_for(state="detached")
        p.fill("#text", "Do not lose me")
        tap("nav [data-action=workshop]")
        shown("#text")
        self.assertEqual(p.input_value("#text"), "")
        p.fill("#text", "Here is an update for the team.")
        tap("#sendbtn")
        shown("#posts article")
        self.snap("workshop")
        tap("nav [data-action=activity]")
        shown("#recent button")
        self.assertIn("scroll", p.inner_text("#receipts"))
        self.snap("activity")
        tap("nav [data-action=files]")
        p.fill("#search", "example")
        tap("#listing button")
        shown("#code:has-text('value = 1')")
        self.assertIn("value = 1", p.inner_text("#code"))
        self.desk.rev = "2"
        shown("#code:has-text('value = 2')")
        tap("#source .dismiss")
        tap("nav [data-action=nova]")
        self.assertEqual(p.input_value("#text"), "Do not lose me")
        p.context.set_offline(True)
        tap("#online")
        shown("#alert")
        self.assertEqual(p.input_value("#text"), "Do not lose me")
        p.context.set_offline(False)
        self.desk.thread = "thread-2"
        self.desk.chat = []
        tap("#online")
        shown("#alert:has-text('switched')")
        self.assertEqual(p.input_value("#text"), "")
        self.assertEqual(len(self.desk.actions), 5)
        self.desk.mode = "off"
        self.mobile.checked = -100
        tap("#online")
        shown("#start")
        tap("#start")
        shown("#text")
        self.assertEqual(self.desk.actions[-1], "start")
        self.link.revoke()
        tap("#online")
        shown("#digits")
        self.assertEqual(p.inner_text("#posts"), "")
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
