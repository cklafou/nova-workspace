# Last updated: 2026-12-29 01:36:23
# @nova: Verify the phone gateway with isolated credentials, optional Orient data and no personal records.
import hashlib
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

from starlette.testclient import TestClient

from nova.gateway.access import GoogleOwner, PreviewAccess
from nova.gateway.routes import Gateway, chat_status
from nova.gateway.server import create_app


class GatewayTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.body = self.root / "moved"
        self.clock = self.body / "nova/senses/clock.py"
        self.router = self.body / "nova/gateway/routes.py"
        self.map = self.root / "Orient/Architecture/inventory.json"
        for path in (self.clock, self.router, self.map):
            path.parent.mkdir(parents=True, exist_ok=True)
        self.clock.write_text("# clock", encoding="utf-8")
        self.router.write_text("# routes", encoding="utf-8")
        self.reader = Mock(return_value={"local": "2026-01-01T09:00:00"})
        self.gateway = Gateway(self.body, self.reader, lambda: {"state": "offline"})
        self.access = PreviewAccess()
        self.client = self.client_for(self.access)
        self.auth = {"Authorization": "Bearer " + self.access.token}

    def client_for(self, access, host="127.0.0.1"):
        return TestClient(create_app(8768, access, self.gateway),
                          base_url="http://127.0.0.1:8768", client=(host, 32102))

    def manifest(self):
        response = self.client.get("/v1/manifest", headers=self.auth)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["cache-control"], "no-store")
        return response.json()

    def test_credentials_required_before_discovery_or_read(self):
        for route in ("/v1/manifest", "/v1/read/body.clock", "/v1/read/run_command", "/ws"):
            self.assertEqual(self.client.get(route).status_code, 401)
            self.assertEqual(self.client.get(route, headers={"Authorization": "Bearer wrong"}).status_code, 401)
        self.assertEqual(self.client.get("/v1/manifest?token=anything", headers=self.auth).status_code, 400)
        self.access.expires = 0
        self.assertEqual(self.client.get("/v1/manifest", headers=self.auth).status_code, 401)
        self.reader.assert_not_called()

    def test_no_forwarded_or_cross_origin_requests(self):
        for header in ({"X-Forwarded-For": "127.0.0.1"}, {"Forwarded": "for=127.0.0.1"},
                       {"Host": "example.invalid"}, {"Origin": "https://example.invalid"},
                       {"Sec-Fetch-Site": "cross-site"}):
            response = self.client.get("/v1/manifest", headers={**self.auth, **header})
            self.assertEqual(response.status_code, 403)
        other = self.client_for(self.access, "192.0.2.1")
        self.assertEqual(other.get("/v1/manifest", headers=self.auth).status_code, 403)
        self.assertNotIn(self.access.token, self.client.get("/").text)

    def test_explicit_reads_only(self):
        snap = self.manifest()
        self.assertEqual(snap["actions"], ["body.clock", "chat.status"])
        self.assertEqual(snap["orient"], "unavailable")
        header = {**self.auth, "X-Nova-Revision": snap["revision"]}
        self.assertEqual(self.client.get("/v1/read/body.clock", headers=header).json(), self.reader.return_value)
        for key in ("run_command", "chat", "body.clock/other", "body.clock.extra", "read_file"):
            response = self.client.get("/v1/read/" + key, headers=header)
            self.assertEqual((response.status_code, response.json()), (404, {"error": "missing"}))
        self.assertEqual(self.client.post("/v1/read/body.clock", headers=header).status_code, 405)
        self.assertEqual(self.client.get("/v1/read/body%2eclock", headers=header).status_code, 400)
        self.reader.assert_called_once_with()

    def test_inventory_is_advisory_and_cannot_grant_access(self):
        old = self.manifest()
        hashes = {"nova_body/" + path.relative_to(self.body).as_posix():
                  hashlib.sha256(path.read_bytes()).hexdigest() for path in (self.clock, self.router)}
        self.map.write_text(json.dumps({"schema": 2, "source_hashes": hashes, "actions": ["run_command"],
                                        "files": ["not for the phone"]}), encoding="utf-8")
        current = self.manifest()
        self.assertEqual(current["orient"], "matched")
        self.assertEqual(current["actions"], old["actions"])
        self.assertNotIn("not for the phone", json.dumps(current))
        self.assertEqual(self.gateway.read("body.clock", old["revision"]), (409, {"error": "refresh"}))
        self.clock.write_text("# changed", encoding="utf-8")
        self.assertEqual(self.manifest()["orient"], "changed")
        self.map.write_bytes(b"not-json")
        self.assertEqual(self.manifest()["orient"], "unavailable")
        self.clock.unlink()
        self.assertEqual(self.gateway.read("body.clock", current["revision"]), (404, {"error": "missing"}))
        self.assertEqual(self.manifest()["actions"], ["chat.status"])
        self.reader.assert_not_called()

    def test_google_enrollment_is_explicit(self):
        for args in [("", "owner"), ("app", " ")]:
            with self.assertRaises(ValueError):
                GoogleOwner(*args)
        with self.assertRaises(ValueError):
            create_app(8768, None)
        app = self.client_for(GoogleOwner("app", "owner"))
        self.assertEqual(app.get("/").status_code, 401)
        self.assertEqual(app.get("/v1/manifest").status_code, 401)

    def test_google_verifier_contract_no_live_google_requests(self):
        app = self.client_for(GoogleOwner("app", "owner"))
        claims = {"iss": "https://accounts.google.com", "aud": "app", "sub": "owner",
                  "exp": int(time.time()) + 300}
        headers = {"Authorization": "Bearer synthetic"}
        with patch("google.oauth2.id_token.verify_oauth2_token") as verify:
            verify.return_value = claims
            self.assertEqual(app.get("/v1/manifest", headers=headers).status_code, 200)
            self.assertEqual(verify.call_args.args[2], "app")
            for diff in ({"iss": "other"}, {"aud": "other"}, {"sub": "other"}, {"exp": 0},
                         {"sub": None, "email": "owner"}):
                verify.return_value = dict(claims, **diff)
                self.assertEqual(app.get("/v1/manifest", headers=headers).status_code, 401)
            verify.side_effect = ValueError("bad credential")
            self.assertEqual(app.get("/v1/read/body.clock", headers=headers).status_code, 401)
        self.reader.assert_not_called()

    @patch("nova.gateway.routes.HTTPConnection")
    def test_controller_status_is_a_projection(self, connection):
        client = connection.return_value
        response = client.getresponse.return_value
        response.status = 200
        for chat_only, state in ((True, "controller"), (False, "enabled")):
            response.read.return_value = json.dumps({"loaded_at_boot": {"private": "details"},
                "pid": 32, "chat_only": chat_only, "nova_enabled": not chat_only}).encode()
            self.assertEqual(chat_status(), {"state": state})
        self.assertEqual(client.request.call_args.args, ("GET", "/api/version"))
        response.read.return_value = b'{"chat_only":false}'
        self.assertEqual(chat_status(), {"state": "unknown"})
        client.request.side_effect = TimeoutError()
        self.assertEqual(chat_status(), {"state": "unknown"})
        client.request.side_effect = ConnectionRefusedError()
        self.assertEqual(chat_status(), {"state": "offline"})

    def test_unavailable_is_not_a_private_error(self):
        self.reader.side_effect = RuntimeError("secret detail")
        self.assertEqual(self.gateway.read("body.clock", self.manifest()["revision"]),
                         (503, {"error": "unavailable"}))
        self.assertEqual(self.gateway.read("chat.status", self.manifest()["revision"]),
                         (200, {"state": "offline"}))
