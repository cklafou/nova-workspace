# Last updated: 2026-12-28 20:32:13
# @nova: Check local HTTP and WebSocket admission using an in-memory worker with fictional data only.
import asyncio
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
try:
    from general_tools.faces.nova_chat.chat_access import ChatAccess, DESK, PROTOCOL, TICKET_PATH, socket_protocol
finally:
    sys.path.pop(0)

HOST = "127.0.0.1:8765"
OWN = "http://" + HOST


class AccessTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        async def app(scope, receive, send):
            self.calls.append(scope["path"])
            self.last_scope = scope
            if scope["type"] == "websocket":
                await send({"type": "websocket.accept"})
                await send({"type": "websocket.send", "text": "history"})
            else:
                await send({"type": "http.response.start", "status": 200})
        self.worker = ChatAccess(app)

    def call(self, path=TICKET_PATH, *, host=HOST, client="127.0.0.1", headers=(), method="GET",
             protocols=None, worker=None):
        scope = {"type": "websocket" if protocols is not None else "http",
                 "method": method, "path": path, "client": (client, 10000),
                 "headers": [(k.encode(), v.encode()) for k, v in [("host", host), *headers]],
                 "subprotocols": protocols}
        sent = []
        async def send(msg):
            sent.append(msg)
        asyncio.run((worker or self.worker)(scope, None, send))
        return sent

    def credentials(self):
        start, body = self.call(headers=[("x-nova-socket", "1"), ("sec-fetch-site", "same-origin")])
        self.assertEqual(start["status"], 200)
        self.assertEqual(dict(start["headers"])[b"cache-control"], b"no-store")
        self.assertNotIn(b"access-control-allow-origin", dict(start["headers"]))
        return ["nova-chat", json.loads(body["body"])["protocol"]]

    def test_collaboration_credentials_bind_the_socket_and_are_not_forwarded(self):
        from tempfile import TemporaryDirectory
        from general_tools.faces.nova_chat import collaboration
        with TemporaryDirectory() as t, patch.object(collaboration, "default_directory", return_value=Path(t)):
            good = self.credentials()
            tokens = {"claude": "a"*42, "codex": "b"*42}
            (Path(t)/"credentials.json").write_text(json.dumps({"tokens":tokens}), encoding="utf-8")
            for who, token in tokens.items():
                claim = ("x-nova-peer", who)
                proof = ("authorization", "Bearer " + token)
                def dial(*headers):
                    return self.call("/ws", protocols=good, headers=headers)[0]["type"]
                self.assertEqual(dial(claim, proof), "websocket.accept")
                self.assertEqual(self.last_scope["nova_peer"], who.title())
                self.assertNotIn(token, str(self.last_scope))
                for bad in [(claim,), (claim, proof, proof), (claim, claim, proof),
                            (claim, proof, ("origin", OWN)),
                            (claim, ("authorization", "Bearer " + "wrong"*9))]:
                    self.assertEqual(dial(*bad), "websocket.close")
                other = "codex" if who == "claude" else "claude"
                self.assertEqual(dial(("x-nova-peer", other), proof), "websocket.close")
            self.assertEqual(dial(("origin", OWN)), "websocket.accept")
            self.assertTrue(self.last_scope["nova_local_page"])
            self.assertNotIn("nova_peer", self.last_scope)

    def test_ticket_only_issued_to_local_clients(self):
        for kwargs in [{}, {"method":"OPTIONS"}, {"client":"192.0.2.1"}, {"host":"example.invalid:8765"},
                       {"headers":[("origin", DESK)]}, {"headers":[("sec-fetch-site", "cross-site")]},
                       {"headers":[("origin", "null")]}, {"headers":[("x-forwarded-for", "127.0.0.1")]}]:
            if kwargs:
                kwargs.setdefault("headers", []).append(("x-nova-socket", "1"))
            self.assertEqual(self.call(**kwargs)[0]["status"], 403)
        self.assertFalse(self.calls)

    def test_no_history_on_rejection(self):
        valid = self.credentials()
        for protocols in [[], ["nova-chat"], list(reversed(valid)), ["nova-chat","nova-session.fake"], valid*2]:
            self.assertEqual(self.call("/ws", protocols=protocols), [{"type":"websocket.close","code":1008}])
        for kwargs in [{"client":"192.0.2.1"}, {"host":"invalid.example"}, {"worker": ChatAccess(self.worker.app)},
                       {"headers":[("origin", "null")]}, {"headers":[("origin", "http://127.0.0.1:9876")]},
                       {"headers":[("origin", OWN), ("origin", OWN)]}, {"headers":[("host", HOST)]},
                       {"headers":[("forwarded", "host=localhost")]}, {"headers":[("sec-fetch-site","cross-site")]}]:
            self.assertEqual(self.call("/ws", protocols=valid, **kwargs), [{"type":"websocket.close","code":1008}])
        self.assertFalse(self.calls)

    def test_native_chat_and_desk_negotiate_public_protocol(self):
        valid = self.credentials()
        for headers in [[], [("origin", OWN)], [("origin", DESK), ("sec-fetch-site","same-site")]]:
            accepted, data = self.call("/ws", protocols=valid, headers=headers)
            self.assertEqual(accepted, {"type":"websocket.accept","subprotocol":"nova-chat"})
            self.assertEqual(data["text"], "history")

    def test_http_gate_runs_before_actions(self):
        rejected = self.call("/api/example", client="192.0.2.1", method="POST")
        self.assertEqual(rejected[0]["status"], 403)
        self.assertEqual(self.worker.rejected_nonlocal, 1)
        for headers in [[("origin", DESK)], [("sec-fetch-site","same-site")], [("origin","null")],
                        [("origin", "https://example.invalid")], [("x-forwarded-host", HOST)]]:
            self.assertEqual(self.call("/api/example", method="POST", headers=headers)[0]["status"],403)
        self.assertFalse(self.calls)
        self.call("/api/example", method="POST", headers=[("origin", OWN)])
        self.call("/api/example", method="POST")
        self.assertEqual(len(self.calls),2)
        root = self.call("/", headers=[("sec-fetch-dest","iframe"),("sec-fetch-site","same-site")])[0]
        self.assertIn(DESK.encode(), dict(root["headers"])[b"content-security-policy"])

    @patch("http.client.HTTPConnection")
    def test_native_bootstrap_never_follows_a_redirect(self, connect):
        conn = connect.return_value
        response = conn.getresponse.return_value
        response.status = 302
        with self.assertRaises(OSError):
            socket_protocol()
        connect.assert_called_once_with("127.0.0.1",8765,timeout=4)
        conn.close.assert_called_once()
        response.status = 200
        expected = PROTOCOL + "x"*43
        response.read.return_value = json.dumps({"protocol":expected}).encode()
        self.assertEqual(socket_protocol(),expected)

    def test_controller_registers_guard_outside_http_middleware(self):
        source = (Path(__file__).resolve().parents[1]/"server.py").read_text(encoding="utf8")
        self.assertGreater(source.index("app.add_middleware(ChatAccess)"),source.index("async def _auth_gate("))


if __name__ == "__main__":
    unittest.main()
