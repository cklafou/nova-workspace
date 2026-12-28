# Last updated: 2026-12-29 02:16:22
# @nova: Check the phone's door: pairing, refused callers, fixed actions, and a Stop that always gets through.
"""Real HTTP requests into the real app. The chat side is a stand-in that only records what reached it."""

import json
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import httpx

from nova.gateway import mobile

ORIGIN = "https://observatory.example.ts.net"
PHONE, OTHER = "12345/nPhone1CNTRL", "12345/nTablet2CNTRL"
KEY = "ab" * 16


class Chat:
    """Stands in for Companion."""

    def __init__(self):
        self.acts, self.looks = [], 0
        self.files = SimpleNamespace(reader=None)
        self.now = {"mode": "on", "room": True, "busy": True, "canStart": False}

    async def snapshot(self):
        self.looks += 1
        return dict(self.now)

    async def act(self, action, key, text="", thread="", target=""):
        self.acts.append((action, key, text, thread, target))
        return {"state": "sending"}

    async def enter(self):
        return {"thread": "chat-a", "messages": []}

    async def events(self, after):
        return {"rows": [], "more": False, "cursor": after}


class Door(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.link = mobile.Pairing(self.folder)
        self.link.origin, self.link.port = ORIGIN, 9123
        self.chat = Chat()
        orient = patch.object(mobile, "orient_status", lambda body: self.orient)
        orient.start()
        self.addCleanup(orient.stop)
        self.orient = "matched"
        self.door = mobile.Mobile(self.link, self.chat, self.folder)
        self.http = httpx.AsyncClient(
            transport=httpx.ASGITransport(self.door.app(), client=("127.0.0.1", 5000)),
            base_url="http://127.0.0.1:9123",
        )
        self.addAsyncCleanup(self.http.aclose)

    async def call(
        self,
        path,
        body=None,
        token=None,
        device=PHONE,
        client="127.0.0.1",
        drop=(),
        **headers,
    ):
        """What the private transport forwards for one phone request. drop and headers change single details."""
        sent = {
            "x-internal-secret": self.link.secret,
            "x-verified-device": device,
            "x-observatory": "2",
            "sec-fetch-site": "same-origin",
        }
        if body is not None:
            sent.update({"origin": ORIGIN, "content-type": "application/json"})
        if token:
            sent["cookie"] = f"{mobile.COOKIE}={token}"
        sent.update({k.replace("_", "-"): v for k, v in headers.items()})
        sent = {k: v for k, v in sent.items() if k not in drop}
        content = (
            None
            if body is None
            else body
            if isinstance(body, (bytes, str))
            else json.dumps(body)
        )
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(self.door.app(), client=(client, 5000)),
            base_url="http://127.0.0.1:9123",
        ) as http:
            return await http.request(
                "GET" if body is None else "POST", path, content=content, headers=sent
            )

    async def pair(self, device=PHONE):
        answer = await self.call("/pair", {"code": self.link.issue()}, device=device)
        self.assertEqual(answer.status_code, 200, answer.text)
        self.cookie = answer.headers["set-cookie"]
        return self.cookie.split("=", 1)[1].split(";")[0]

    async def do(self, action, body, token, **changes):
        revision = (await self.call("/manifest", token=token)).json()["revision"]
        return await self.call(
            "/do/" + action, body, token, x_nova_revision=revision, **changes
        )

    async def test_malformed_photos_and_forged_photo_fields_never_reach_nova(self):
        token = await self.pair()
        for action, body in [
            ("nova", {"text": "show", "thread": "chat-a", "image": "not a JPEG"}),
            ("nova", {"text": "show", "thread": "chat-a", "image": "aGVsbG8="}),
            ("workshop", {"text": "show", "image": "aGVsbG8="}),
        ]:
            response = await self.do(action, {"id": KEY, **body}, token)
            self.assertEqual(response.status_code, 400)
        self.assertEqual(self.chat.acts, [])

    # Pairing
    async def test_the_code_works_once_and_the_cookie_is_locked_down(self):
        code = self.link.issue()
        self.assertRegex(code, r"\A\d{8}\Z")
        first = await self.call("/pair", {"code": code})
        self.assertEqual(first.status_code, 200)
        cookie = first.headers["set-cookie"].lower()
        for rule in ("__host-", "secure", "httponly", "samesite=strict", "path=/"):
            self.assertIn(rule, cookie)
        self.assertNotIn("domain", cookie)
        self.assertEqual(
            (await self.call("/pair", {"code": code}, device=OTHER)).status_code, 403
        )
        token = first.headers["set-cookie"].split("=", 1)[1].split(";")[0]
        self.assertFalse(
            [
                p.name
                for p in self.folder.iterdir()
                if token in p.read_text(errors="ignore")
            ],
            "token kept in clear",
        )

    async def test_guessing_ends_the_code_even_for_the_right_one(self):
        code = self.link.issue()
        for guess in range(5):
            self.assertEqual(
                (
                    await self.call(
                        "/pair", {"code": f"{(int(code) + guess + 1) % 10**8:08d}"}
                    )
                ).status_code,
                403,
            )
        self.assertEqual((await self.call("/pair", {"code": code})).status_code, 403)

    async def test_no_code_or_an_old_code_pairs_nothing(self):
        for code in ("", "00000000", "None"):
            self.assertEqual(
                (await self.call("/pair", {"code": code})).status_code, 403
            )
        code = self.link.issue()
        with patch.object(
            mobile.time, "monotonic", return_value=time.monotonic() + 601
        ):
            self.assertEqual(
                (await self.call("/pair", {"code": code})).status_code, 403
            )

    async def test_pairing_survives_a_restart_and_ends_after_30_days_or_when_the_desk_says_so(
        self,
    ):
        token = await self.pair()
        again = mobile.Pairing(self.folder)
        self.assertTrue(again.valid(PHONE, token))
        with patch.object(mobile.time, "time", return_value=time.time() + 31 * 86400):
            self.assertFalse(again.valid(PHONE, token))
        self.link.revoke()
        self.assertEqual((await self.call("/manifest", token=token)).status_code, 401)
        self.assertFalse(mobile.Pairing(self.folder).valid(PHONE, token))

    async def test_a_stolen_cookie_is_useless_on_another_device(self):
        token = await self.pair()
        self.assertEqual(
            (await self.call("/manifest", token=token, device=OTHER)).status_code, 401
        )
        self.assertEqual((await self.call("/manifest", token=token)).status_code, 200)

    # Callers
    async def test_an_unpaired_device_reaches_nothing(self):
        for path in (
            "/manifest",
            "/get/status",
            "/get/chat",
            "/get/room/0",
            "/get/files",
            "/get/source/" + "a" * 24,
        ):
            self.assertEqual((await self.call(path)).status_code, 401, path)
        for path in ("/do/nova", "/do/stop", "/do/start", "/do/workshop", "/forget"):
            self.assertEqual((await self.call(path, {})).status_code, 401, path)
        self.assertEqual((self.chat.acts, self.chat.looks), ([], 0))

    async def test_only_the_private_transport_gets_in(self):
        token = await self.pair()
        body = {"id": KEY, "text": "hi", "thread": "chat-a"}
        for why, change in {
            "no secret": {"drop": ("x-internal-secret",)},
            "wrong secret": {"x_internal_secret": "x" * 48},
            "no device": {"drop": ("x-verified-device",)},
            "odd device": {"device": "0/x"},
            "another computer": {"client": "192.168.0.9"},
            "wrong host": {"host": "evil.example"},
            "a proxy": {"x_forwarded_for": "1.2.3.4"},
            "another site": {"origin": "https://evil.example"},
            "no origin": {"drop": ("origin",)},
            "cross-site": {"sec_fetch_site": "cross-site"},
            "no app header": {"drop": ("x-observatory",)},
        }.items():
            with self.subTest(why):
                self.assertEqual(
                    (await self.do("nova", body, token, **change)).status_code, 403
                )
        self.assertEqual(
            (await self.do("nova", body, token, content_type="text/plain")).status_code,
            400,
        )
        self.assertEqual(self.chat.acts, [])

    # Actions
    async def test_a_message_goes_through_exactly_as_typed(self):
        token = await self.pair()
        self.assertEqual(
            (
                await self.do(
                    "nova",
                    {"id": KEY, "text": "  Hé 안녕 😀\n", "thread": "chat-a"},
                    token,
                )
            ).status_code,
            200,
        )
        self.assertEqual(
            self.chat.acts, [("nova", KEY, "  Hé 안녕 😀\n", "chat-a", "")]
        )

    async def test_nothing_outside_the_fixed_actions_can_be_asked_for(self):
        token = await self.pair()
        for name in (
            "autonomy",
            "autonomous_toggle",
            "switch",
            "export",
            "restart",
            "forget",
            "nova/..",
            "",
        ):
            answer = await self.do(name, {"id": KEY}, token)
            self.assertIn(answer.status_code, (400, 404), name)
        good = {"id": KEY, "text": "hi", "thread": "chat-a"}
        for body in (
            {**good, "speaker": "Claude"},
            {**good, "type": "autonomous_toggle"},
            {**good, "id": "../x"},
            {**good, "text": " "},
            {**good, "text": "x" * 6001},
            {**good, "text": 5},
            {**good, "thread": ""},
            {"id": KEY, "text": "hi"},
            [],
            "text",
            "{",
        ):
            with self.subTest(body=str(body)[:60]):
                self.assertEqual((await self.do("nova", body, token)).status_code, 400)
        self.assertEqual(self.chat.acts, [])

    async def test_the_workshop_stays_open_while_nova_is_off(self):
        token = await self.pair()
        self.chat.now = {"mode": "off", "room": True, "canStart": True}
        self.door.checked = -100
        self.assertEqual(
            (
                await self.do(
                    "nova", {"id": KEY, "text": "hi", "thread": "chat-a"}, token
                )
            ).status_code,
            404,
        )
        self.assertEqual(
            (await self.do("workshop", {"id": KEY, "text": "hi"}, token)).status_code,
            200,
        )
        self.assertEqual(
            (await self.do("start", {"id": KEY[::-1]}, token)).status_code, 200
        )

    # Stop is the one button that has to work when everything else is busy or changing.
    async def stop(self, token, revision):
        answer = await self.call(
            "/do/stop",
            {"id": KEY, "thread": "chat-a", "target": KEY[::-1]},
            token,
            x_nova_revision=revision,
        )
        self.assertEqual(
            (answer.status_code, [a[0] for a in self.chat.acts]),
            (200, ["stop"]),
            answer.text,
        )

    async def test_stop_works_with_an_outdated_page(self):
        await self.stop(await self.pair(), "an-older-revision")

    async def test_stop_works_when_the_status_check_just_failed(self):
        token = await self.pair()
        revision = (await self.call("/manifest", token=token)).json()["revision"]
        self.chat.now = {"mode": "offline", "room": False}
        self.door.checked = -100
        await self.stop(token, revision)

    async def test_stop_works_after_the_limit_for_messages_is_used_up(self):
        token = await self.pair()
        revision = (await self.call("/manifest", token=token)).json()["revision"]
        for _ in range(40):
            await self.call(
                "/do/workshop",
                {"id": "bad", "text": "x"},
                token,
                x_nova_revision=revision,
            )
        await self.stop(token, revision)

    async def test_a_documentation_refresh_does_not_block_sending(self):
        """Watcher republishes Orient while we work on the code. That says nothing about what the phone may do."""
        token = await self.pair()
        revision = (await self.call("/manifest", token=token)).json()["revision"]
        self.orient, self.door.queried = "changed", -100
        answer = await self.call(
            "/do/workshop", {"id": KEY, "text": "hi"}, token, x_nova_revision=revision
        )
        self.assertEqual(answer.status_code, 200, answer.text)

    async def test_an_open_phone_does_not_keep_the_chat_server_busy(self):
        """Each look asks NovaChat three things on the loop that also streams her reply."""
        token = await self.pair()
        revision = (await self.call("/manifest", token=token)).json()["revision"]
        self.chat.looks = 0
        for _ in range(6):
            self.assertEqual(
                (
                    await self.call("/get/chat", token=token, x_nova_revision=revision)
                ).status_code,
                200,
            )
        self.assertLessEqual(self.chat.looks, 1)


if __name__ == "__main__":
    unittest.main()
