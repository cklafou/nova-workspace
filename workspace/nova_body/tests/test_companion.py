# Last updated: 2026-12-29 04:59:40
# @nova: Check the phone's chat adapter against a stand-in NovaChat socket: follow-ups, joined turns, refusals, odd events, lost links.
"""Everything goes through enter(), act() and replies(), over a real local WebSocket. No worker, model or saved chat is used."""

import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from websockets.asyncio.client import connect
from websockets.asyncio.server import serve

from nova.gateway import companion

CHAT = "chat-a"


class Desk:
    """The part of NovaChat's /ws the phone meets. It records what arrives and says only what a test tells it to."""

    def __init__(self):
        self.active, self.got, self.links = CHAT, [], []

    async def __call__(self, link):
        self.links.append(link)
        await link.send(
            json.dumps(
                {
                    "type": "sessions_init",
                    "active_id": self.active,
                    "chat_only": False,
                    "conversation_guard": 1,
                }
            )
        )
        async for raw in link:
            self.got.append(json.loads(raw))

    async def say(self, *events):
        for event in events:
            await self.links[-1].send(
                event if isinstance(event, str) else json.dumps(event)
            )

    def sent(self, kind="message"):
        return [event for event in self.got if event["type"] == kind]


def about(messages, kind, **fields):
    """An event of the turn that answers these (request_id, message id) pairs, shaped like ResponseEvents.event()."""
    return {
        "type": kind,
        "author": "Nova",
        "id": "reply-1",
        "run_id": "turn-1",
        "turn_id": "turn-1",
        "conversation_id": CHAT,
        "request_id": messages[0][0],
        "reply_to": messages[0][1],
        "request_ids": [m[0] for m in messages],
        "reply_to_ids": [m[1] for m in messages],
        **fields,
    }


def part(messages, index, text):
    return about(
        messages,
        "message_segment",
        segment_index=index,
        content=text,
        delivery="delivered",
    )


class CompanionChat(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.desk = Desk()
        server = await serve(self.desk, "127.0.0.1", 0, subprotocols=["nova-chat"])
        self.addAsyncCleanup(server.wait_closed)
        self.addCleanup(server.close)
        port = server.sockets[0].getsockname()[1]
        local = patch.object(
            companion,
            "connect",
            lambda _url, **options: connect(f"ws://127.0.0.1:{port}/ws", **options),
        )
        local.start()
        self.addCleanup(local.stop)
        self.phone = companion.Companion(Path(folder.name))
        self.addAsyncCleanup(self.phone.close)

        async def bind(fresh=False):
            pass

        async def answer(path, payload=None, headers=None):
            self.assertEqual(path, "/api/local/ws-ticket")
            return {"protocol": "nova-session." + "a" * 43}

        self.phone.bind, self.phone.local = bind, answer
        await self.phone.enter()

    async def until(self, ready, why):
        for _ in range(150):
            if ready():
                return
            await asyncio.sleep(0.02)
        self.fail(f"{why}. The phone shows: {self.phone.replies()}")

    def row(self, key):
        found = [r for r in self.phone.replies()["messages"] if r["id"] == key]
        self.assertEqual(
            len(found), 1, f"{key} is missing or doubled: {self.phone.replies()}"
        )
        return found[0]

    def shown(self):
        return "\n".join(
            r["reply"] for r in self.phone.replies()["messages"] if r["reply"]
        )

    async def state(self, key, wanted):
        await self.until(
            lambda: self.row(key)["state"] == wanted, f"{key} should become {wanted}"
        )

    async def send(self, key, text="hello"):
        """Send from the phone. The desk takes it, the way NovaChat confirms a message it has stored."""
        before = len(self.desk.sent())
        await self.phone.act("nova", key, text, CHAT)
        await self.until(
            lambda: len(self.desk.sent()) == before + 1, f"{key} never reached the desk"
        )
        return self.desk.sent()[-1]["request_id"], "stored-" + key

    async def taken(self, key, text="hello"):
        request, stored = await self.send(key, text)
        await self.desk.say(
            {
                "type": "user_message",
                "author": "Cole",
                "content": text,
                "id": stored,
                "request_id": request,
                "conversation_id": CHAT,
            }
        )
        await self.state(key, "accepted")
        return request, stored

    async def test_image_only_crosses_the_active_socket_once(self):
        image = "data:image/jpeg;base64,example"
        await self.phone.act("nova", "k1", "Read the image", CHAT, image=image)
        await self.until(lambda: self.desk.sent(), "No message")
        self.assertEqual(
            self.desk.sent()[0]["images"], [{"name": "phone.jpg", "dataUrl": image}]
        )
        self.assertNotIn(image, json.dumps(self.phone.replies()))

    async def test_latest_step_follows_only_the_matching_run_and_stays_private(self):
        one = await self.taken("k1")
        await self.desk.say(about([one], "message_start"))
        await self.state("k1", "working")

        def receipt(run, second, action):
            return {"ts": f"2026-09-30T10:00:{second:02d}", "tool": "computer_action",
                    "args": {"action": action, "text": "PRIVATE"},
                    "outcome": {"run_id": run, "status": "succeeded", "stdout": "PRIVATE"}}

        receipts = [receipt("turn-1", 20, "triple_click"), receipt("turn-1", 4, "key"),
                    receipt("other-run", 50, "type_text"), receipt(None, 55, "scroll")]

        async def local(path):
            return {"/api/nova/lifecycle": {"state": "on"},
                    "/api/collaboration/state": {"latest_seq": 12, "participants": []},
                    "/api/runtime/state": {"receipts": receipts}}[path]

        with patch.object(self.phone, "local", local):
            self.assertEqual((await self.phone.snapshot())["mode"], "on")
        step = self.row("k1")["step"]
        self.assertEqual(set(step), {"at", "tool", "target", "outcome"})
        self.assertEqual(step["target"], "triple click")
        self.assertNotIn("PRIVATE", json.dumps(self.phone.replies()))
        self.assertNotIn("turn-1", json.dumps(self.phone.replies()))
        two = await self.taken("k2")
        self.assertNotIn("step", self.row("k2"))
        await self.desk.say(about([one, two], "message_start"))
        await self.state("k2", "working")
        self.assertNotIn("step", self.row("k1"))
        self.assertEqual(self.row("k2")["step"], step)
        await self.desk.say(about([one, two], "message_end", content="OK", delivery="delivered"))
        await self.state("k2", "delivered")
        self.assertNotIn("step", self.row("k2"))

    async def test_a_plain_reply_arrives_once(self):
        one = await self.taken("k1", "How are you?")
        sent = self.desk.sent()[0]
        self.assertEqual(
            (sent["content"], sent["speaker"], sent["conversation_id"]),
            ("How are you?", "Cole", CHAT),
        )
        await self.desk.say(
            about([one], "message_start"),
            about([one], "message_end", content="Fine.", delivery="delivered"),
        )
        await self.state("k1", "delivered")
        self.assertEqual(self.row("k1")["reply"], "Fine.")

    async def test_last_pass_does_not_erase_an_unverified_first_part_on_follow_up(self):
        one = await self.taken("k1")
        await self.desk.say(
            {
                **part([one], 1, "First."),
                "audit": {"status": "INCOMPLETE", "reason": "SECRET"},
            }
        )
        await self.state("k1", "working")
        self.assertEqual(self.row("k1")["audit"], "INCOMPLETE")
        two = await self.taken("k2")
        await self.desk.say(
            {**part([one, two], 2, "Second."), "audit": {"status": "PASS"}},
            about(
                [one, two],
                "message_end",
                delivery="delivered",
                segment_count=2,
                audit={"status": "PASS"},
            ),
        )
        await self.state("k2", "delivered")
        self.assertEqual(self.row("k2")["audit"], "INCOMPLETE")
        self.assertEqual(self.row("k2")["reply"], "First.\n\nSecond.")
        self.assertNotIn("SECRET", json.dumps(self.phone.replies()))

    async def test_final_only_reports_an_allowlisted_status_without_audit_context(self):
        for index, status in enumerate(
            ("INCOMPLETE", "ERROR", "CONCERN", "PASS", "SECRET", None)
        ):
            key = f"k{index}"
            pair = await self.taken(key)
            await self.desk.say(
                about(
                    [pair],
                    "message_end",
                    content="Result",
                    delivery="delivered",
                    audit={"status": status, "reason": "SECRET"},
                )
            )
            await self.state(key, "delivered")
            self.assertEqual(self.row(key)["audit"], status if index < 4 else "NOT_RUN")
        self.assertNotIn("SECRET", json.dumps(self.phone.replies()))

    async def test_missing_segment_never_receives_a_pass(self):
        one = await self.taken("k")
        await self.desk.say(
            {**part([one], 2, "Second."), "audit": {"status": "PASS"}},
            about(
                [one],
                "message_end",
                delivery="delivered",
                segment_count=2,
                audit={"status": "PASS"},
            ),
        )
        await self.state("k", "delivered")
        self.assertEqual(self.row("k")["audit"], "NOT_RUN")

    async def test_follow_up_is_sent_while_she_is_still_working(self):
        """Cole, Oct 5: a message sent mid-work joins the work. It never waits for it and never cancels it."""
        one = await self.taken("k1", "Look at the stock app")
        await self.desk.say(about([one], "message_start"))
        await self.state("k1", "working")
        two = await self.taken("k2", "the green one")
        self.assertNotEqual(one[0], two[0])
        self.assertEqual(
            [m["content"] for m in self.desk.sent()],
            ["Look at the stock app", "the green one"],
        )
        self.assertEqual(self.desk.sent("stop"), [])
        self.assertEqual(self.row("k1")["state"], "working")

    async def test_one_reply_to_two_messages_is_shown_once(self):
        one = await self.taken("k1")
        await self.desk.say(
            about([one], "message_start"), part([one], 1, "First part.")
        )
        await self.until(
            lambda: "First part." in self.shown(),
            "the first part should show while she works",
        )
        two = await self.taken("k2")
        await self.desk.say(
            part([one, two], 2, "Second part."),
            about(
                [one, two],
                "message_end",
                content="First part.\n\nSecond part.",
                delivery="delivered",
            ),
        )
        await self.state("k1", "delivered")
        await self.state("k2", "delivered")
        text = self.shown()
        self.assertEqual(
            (text.count("First part."), text.count("Second part.")), (1, 1), text
        )
        self.assertLess(text.index("First part."), text.index("Second part."))
        self.assertIn(
            "Second part.",
            self.row("k2")["reply"],
            "it belongs under the newest message it answers",
        )

    async def test_two_separate_turns_keep_their_own_replies(self):
        for key, turn, words in (
            ("k1", "turn-1", "Same words."),
            ("k2", "turn-2", "Same words."),
        ):
            pair = await self.taken(key)
            await self.desk.say(
                dict(
                    about([pair], "message_end", content=words, delivery="delivered"),
                    id="r-" + turn,
                    turn_id=turn,
                    run_id=turn,
                )
            )
            await self.state(key, "delivered")
        self.assertEqual(
            [self.row(k)["reply"] for k in ("k1", "k2")], ["Same words."] * 2
        )

    async def test_a_refusal_says_not_sent_and_a_new_message_still_works(self):
        """These outcomes are known, so Cole may send again. "Uncertain" would leave him guessing."""
        refusals = {
            "off": [{"type": "request_end", "delivery": "unavailable"}],
            "unsaved": [
                {"type": "error", "code": "input_not_durable"},
                {"type": "request_end", "delivery": "error"},
            ],
            "repeated": [{"type": "error", "code": "duplicate_request_id"}],
        }
        for key, events in refusals.items():
            with self.subTest(key):
                request, _ = await self.send(key)
                await self.desk.say(
                    *[dict(event, request_id=request) for event in events]
                )
                await self.state(key, "not_sent")
        request, _ = await self.send("moved")
        await self.desk.say(
            {"type": "error", "code": "conversation_changed", "request_id": request}
        )
        await self.until(
            lambda: self.row("moved")["state"] in ("conversation_changed", "not_sent"),
            "the desk moved on",
        )
        await self.taken("after")

    async def test_odd_events_are_skipped_and_the_reply_still_arrives(self):
        one = await self.taken("k1")
        odd = [
            "not json",
            "null",
            "5",
            "[]",
            '"text"',
            {},
            {"type": None},
            {"type": ["message_end"]},
            part([one], [1], "x"),
            part([one], None, "x"),
            {k: v for k, v in part([one], 1, "x").items() if k != "segment_index"},
            dict(part([one], 1, "x"), request_ids=5),
            dict(part([one], 1, "x"), request_ids=[{}], reply_to_ids=[[]]),
            dict(part([one], 1, "x"), request_ids=None, reply_to_ids=None),
            {"type": "session_switched"},
            {
                "type": "user_message",
                "author": "Cole",
                "conversation_id": CHAT,
                "request_id": one[0],
            },
        ]
        for event in odd:
            with self.subTest(event=str(event)[:90]):
                await self.desk.say(event)
        await self.desk.say(
            about([one], "message_end", content="Here it is.", delivery="delivered")
        )
        await self.state("k1", "delivered")
        self.assertEqual(self.row("k1")["reply"], "Here it is.")
        self.assertEqual(
            len(self.desk.links), 1, "it should have stayed on the same link"
        )

    async def test_a_lost_link_is_uncertain_and_nothing_is_sent_twice(self):
        done = await self.taken("k1")
        await self.desk.say(
            about([done], "message_end", content="Done.", delivery="delivered")
        )
        await self.state("k1", "delivered")
        refused, _ = await self.send("k2")
        await self.desk.say(
            {"type": "request_end", "delivery": "unavailable", "request_id": refused}
        )
        await self.state("k2", "not_sent")
        await self.taken("k3")
        await self.desk.links[0].close()
        for _ in range(100):
            await self.phone.enter()
            if len(self.desk.links) == 2:
                break
            await asyncio.sleep(0.02)
        self.assertEqual(
            [self.row(k)["state"] for k in ("k1", "k2", "k3")],
            ["delivered", "not_sent", "uncertain"],
        )
        with self.assertRaises(companion.Problem):
            await self.phone.act("nova", "k3", "hello", CHAT)
        await self.taken("k4")
        self.assertEqual((len(self.desk.links), len(self.desk.sent())), (2, 4))

    async def test_other_peoples_talk_never_reaches_the_phone(self):
        one = await self.taken("k1")
        desk_message = ("typed-at-the-desk", "stored-desk")
        await self.desk.say(
            part([desk_message], 1, "SECRET"),
            about(
                [desk_message], "message_end", content="SECRET", delivery="delivered"
            ),
            dict(part([one], 1, "SECRET"), conversation_id="chat-b"),
            dict(part([one], 1, "SECRET"), author="Codex"),
            dict(
                about([one], "message_end", content="SECRET", delivery="unsolicited"),
                request_ids=[],
                reply_to_ids=[],
            ),
            dict(part([(one[0], "stored-other")], 1, "SECRET")),
            {"type": "history", "author": "Nova", "content": "SECRET"},
            {"type": "think_token", "token": "SECRET"},
            about([one], "token", token="SECRET"),
            about([one], "message_end", content="For you.", delivery="delivered"),
        )
        await self.state("k1", "delivered")
        self.assertEqual(self.row("k1")["reply"], "For you.")
        self.assertNotIn("SECRET", json.dumps(self.phone.replies()))

    async def test_stop_names_that_message_and_ends_as_cancelled(self):
        one = await self.taken("k1")
        await self.phone.act("stop", "s1", thread=CHAT, target="k1")
        await self.until(lambda: self.desk.sent("stop"), "stop never reached the desk")
        self.assertEqual(self.desk.sent("stop")[0]["request_id"], one[0])
        await self.desk.say(
            about([one], "message_end", content="", delivery="cancelled"),
            {"type": "stopped", "request_id": one[0], "matched": True},
        )
        await self.state("k1", "cancelled")

    async def test_pressing_send_twice_sends_once(self):
        results = await asyncio.gather(
            *[self.phone.act("nova", "k1", "hello", CHAT) for _ in range(3)],
            return_exceptions=True,
        )
        await self.until(lambda: self.desk.sent(), "it never reached the desk")
        await asyncio.sleep(0.1)
        self.assertEqual(
            sum(isinstance(r, companion.Problem) for r in results), 2, results
        )
        self.assertEqual(len(self.desk.sent()), 1)

    async def test_nothing_is_sent_after_the_desk_opened_another_chat(self):
        await self.desk.say(
            {
                "type": "session_switched",
                "session_id": "chat-b",
                "sessions": [],
                "history": [],
            }
        )
        await self.until(
            lambda: self.phone.replies()["thread"] == "chat-b",
            "the phone should see the new chat",
        )
        with self.assertRaises(companion.Problem) as refused:
            await self.phone.act("nova", "k1", "hello", CHAT)
        self.assertEqual(refused.exception.key, "conversation_changed")
        self.assertEqual(self.desk.sent(), [])


if __name__ == "__main__":
    unittest.main()
