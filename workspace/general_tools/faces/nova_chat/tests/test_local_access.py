# Last updated: 2026-12-29 08:37:33
# @nova: Prove web pages and strangers cannot read Nova's logs or control her launcher, while her own programs can.
_NOVA_WORKSPACE_ROOT = next((_p for _p in __import__("pathlib").Path(__file__).resolve().parents if (_p / "nova_body" / "nova_paths.py").is_file()), __import__("pathlib").Path(__file__).resolve().parents[4])
__import__("sys").path.append(str(_NOVA_WORKSPACE_ROOT)) if str(_NOVA_WORKSPACE_ROOT) not in __import__("sys").path else None
from contextlib import contextmanager
import http.client
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import Mock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from general_tools.faces import local_session
from general_tools.faces.nova_chat import console_proxy, lifecycle
from general_tools.faces.nova_console import stray_janitor
from general_tools.faces.nova_console.hub import LogHub

ROOT = _NOVA_WORKSPACE_ROOT
READS = ("/api/streams", "/api/log?stream=nova", "/api/pids", "/api/show-pending")
WRITES = ("/api/show", "/api/write", "/api/shutdown", "/api/restart", "/api/nova/start", "/api/nova/stop")


class LocalAccess(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        override = patch.dict(os.environ, {"LOCALAPPDATA": folder.name})
        override.start()
        self.addCleanup(override.stop)

    @contextmanager
    def hub(self, publish=False):
        hub = LogHub(self.home)
        hub.configure_nova(True, Mock())
        hub.write("nova", "PRIVATE-LINE")
        hub.serve(0)
        try:
            if publish:
                hub.publish()
            yield hub
        finally:
            hub.shutdown()

    def ask(self, hub, method, path, headers=None, body=None):
        connection = http.client.HTTPConnection("127.0.0.1", hub._httpd.server_port, timeout=4)
        try:
            connection.request(method, path, body=body, headers=headers or {})
            response = connection.getresponse()
            text = response.read().decode()
            self.assertIsNone(response.getheader("Access-Control-Allow-Origin"))
            self.assertNotIn(hub.token, text + str(response.getheaders()))
            return response.status, text
        finally:
            connection.close()

    def untouched(self, hub):
        return not (hub._shutdown_req or hub._restart_req or hub._show_req or hub.nova_status()["pending"])

    def test_logs_and_controls_need_this_launchers_token(self):
        with self.hub() as hub:
            for headers in ({}, {"Authorization": "Bearer "}, {"Authorization": "Bearer " + local_session.new_token()},
                            {"Authorization": hub.token}, {"Authorization": "Bearer \u00e9"}, {"X-Token": hub.token}):
                for method, paths in (("GET", READS), ("POST", WRITES)):
                    for path in paths:
                        with self.subTest(path=path, headers=list(headers)):
                            body = b'{"stream":"nova","text":"FORGED"}' if method == "POST" else None
                            status, text = self.ask(hub, method, path, headers, body)
                            self.assertEqual(status, 401)
                            self.assertNotIn("PRIVATE-LINE", text)
            self.assertEqual(self.ask(hub, "GET", "/api/log?stream=nova&token=" + hub.token)[0], 401)
            self.assertTrue(self.untouched(hub))
            self.assertEqual([line["text"] for line in hub.streams["nova"].since(0)[0]], ["PRIVATE-LINE"])

    def test_pages_and_proxies_are_refused_even_with_the_token(self):
        with self.hub() as hub:
            port = hub._httpd.server_port
            for extra in ({"Origin": "https://example.invalid"}, {"Origin": "null"}, {"Origin": f"http://127.0.0.1:{port}"},
                          {"Origin": "http://127.0.0.1:8765"}, {"Sec-Fetch-Site": "cross-site"},
                          {"Sec-Fetch-Site": "same-site"}, {"Host": f"rebound.example:{port}"}, {"Host": "127.0.0.1"},
                          {"X-Forwarded-For": "203.0.113.4"}, {"Forwarded": "for=203.0.113.4"}):
                headers = {"Authorization": "Bearer " + hub.token, "Content-Type": "application/json", **extra}
                for method, paths in (("GET", (*READS, "/health", "/api/nova/status")), ("POST", WRITES)):
                    for path in paths:
                        with self.subTest(path=path, extra=extra):
                            self.assertEqual(self.ask(hub, method, path, headers, b"{}" if method == "POST" else None)[0], 403)
            self.assertGreaterEqual(self.ask(hub, "OPTIONS", "/api/log", {"Origin": "https://example.invalid"})[0], 400)
            self.assertTrue(self.untouched(hub))

    def test_only_up_and_mode_status_are_open_and_they_hold_no_logs(self):
        with self.hub() as hub:
            self.assertEqual(json.loads(self.ask(hub, "GET", "/health")[1]), {"ok": True})
            status, text = self.ask(hub, "GET", "/api/nova/status")
            self.assertEqual((status, json.loads(text)["state"]), (200, "off"))
            self.assertEqual(self.ask(hub, "POST", "/api/nova/status")[0], 401)

    def test_nova_programs_find_the_published_token(self):
        with self.hub(publish=True) as hub:
            url = f"http://127.0.0.1:{hub._httpd.server_port}"
            headers = local_session.headers("launcher")
            self.assertIn("PRIVATE-LINE", self.ask(hub, "GET", "/api/log?stream=nova", headers)[1])
            self.assertEqual(self.ask(hub, "GET", "/api/log?stream=nova&since=x", headers)[0], 400)
            self.assertEqual(self.ask(hub, "POST", "/api/write", headers, b'{"stream":["a"]}')[0], 400)
            hub.pids = [4242]
            with patch.object(stray_janitor, "HUB", url):
                self.assertEqual(stray_janitor._nova_pids(), {4242})
                stray_janitor._post("strays", "hid one")
            self.assertEqual(hub.streams["strays"].since(0)[0][0]["text"], "hid one")
            opened = lifecycle.urllib.request.urlopen
            def here(request, timeout):
                request.full_url = request.full_url.replace("http://127.0.0.1:8799", url)
                return opened(request, timeout=timeout)
            with patch.object(lifecycle.urllib.request, "urlopen", side_effect=here):
                self.assertEqual(lifecycle.launcher_request("POST", "start")[1], 202)
        self.assertEqual(local_session.headers("launcher"), {})

    def test_a_second_launch_cannot_share_the_port_or_remove_a_live_token(self):
        with self.hub(publish=True) as hub:
            second = LogHub(self.home)
            with self.assertRaises(OSError):
                second.serve(hub._httpd.server_port)
            second.shutdown()
            local_session.clear("launcher", second.token)
            self.assertEqual(local_session.headers("launcher"), {"Authorization": "Bearer " + hub.token})

    def test_serving_alone_never_replaces_the_real_launchers_file(self):
        local_session.publish("launcher", 8799, "real-token")
        with self.hub():
            pass
        self.assertEqual(local_session.headers("launcher"), {"Authorization": "Bearer real-token"})

    def test_session_file_is_private_separate_and_never_guessed(self):
        self.assertEqual(local_session.headers("launcher"), {})
        local_session.publish("launcher", 8799, local_session.new_token())
        local_session.publish("novachat", 8765, local_session.new_token())
        self.assertNotEqual(local_session.headers("launcher"), local_session.headers("novachat"))
        path = self.home / "Project_Nova" / "sessions" / "launcher.json"
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertEqual(sorted(p.name for p in path.parent.iterdir()), ["launcher.json", "novachat.json"])
        for broken in ("", "[]", '{"token": 5}', '{"token": "a\\r\\nX-Evil: 1"}', '{"token": ""}'):
            path.write_text(broken, encoding="utf-8")
            self.assertEqual(local_session.headers("launcher"), {})
        for call in (lambda: local_session.headers("../x"), lambda: local_session.publish("other", 1, "t")):
            with self.assertRaises(ValueError):
                call()

    def test_chat_page_reaches_the_console_through_nova_chat_only(self):
        with self.hub(publish=True) as hub, \
                patch.object(console_proxy, "HUB", f"http://127.0.0.1:{hub._httpd.server_port}"):
            app = FastAPI()
            app.include_router(console_proxy.create_router(allowed_clients={"testclient"}))
            client = TestClient(app, base_url="http://127.0.0.1:8765")
            page = {"Origin": "http://127.0.0.1:8765", "Sec-Fetch-Site": "same-origin"}
            self.assertEqual(client.get("/api/console/streams", headers=page).json()["streams"][0]["name"], "nova")
            log = client.get("/api/console/log", params={"stream": "nova", "since": 0}, headers=page)
            self.assertEqual(log.json()["lines"][0]["text"], "PRIVATE-LINE")
            self.assertNotIn(hub.token, log.text + str(log.headers))
            self.assertEqual(client.post("/api/console/show", json={}, headers=page).status_code, 200)
            self.assertTrue(hub._show_req)
            for bad in ({"Origin": "https://example.invalid"}, {"Sec-Fetch-Site": "cross-site"}, {"Host": "rebound.example:8765"}):
                self.assertEqual(client.get("/api/console/log?stream=nova", headers=bad).status_code, 403)
            self.assertEqual(client.get("/api/console/log?stream=nova&since=-1", headers=page).status_code, 422)
            self.assertEqual(client.get("/api/console/log?stream=a%26token%3Db", headers=page).status_code, 404)
            self.assertEqual(client.post("/api/console/shutdown", json={}, headers=page).status_code, 404)
        app = FastAPI()
        app.include_router(console_proxy.create_router(allowed_clients={"testclient"}, transport=Mock(side_effect=OSError)))
        self.assertEqual(TestClient(app, base_url="http://127.0.0.1:8765").get("/api/console/streams").status_code, 503)

    def test_no_page_calls_the_launcher_and_stop_scripts_send_its_token(self):
        static = ROOT / "general_tools/faces/nova_chat/static"
        for path in (static / "index.html", *static.glob("*.js")):
            self.assertNotIn("8799", path.read_text(encoding="utf-8"), path.name)
        for name in ("StopNova.cmd", "_admin/nova_guardian.py"):
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn("launcher.json", text)
            self.assertIn("'Bearer ' +", text)


if __name__ == "__main__":
    unittest.main()
