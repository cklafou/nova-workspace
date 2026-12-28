# Last updated: 2026-12-29 04:59:40
# @nova: Verify that a long job with many pictures fits the model window, keeps what matters and stays cheap to re-read.
import base64
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nova.checking import witness
from nova.context.budget import fit_messages, message_size, anchor_current_request, KEEP_STEPS
from nova.runtime.conversation import ANCHOR, BODY_RECORD, completed_action_message
from nova.thinking import reply_loop

HEAD = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR"


def picture(number, width=1600, height=900):
    raw = HEAD + width.to_bytes(4, "big") + height.to_bytes(4, "big") + bytes([number % 256]) * 40
    return {"role": "user", "content": [
        {"type": "text", "text": f"Screenshot from computer_look, operation op-{number}; target=guest."},
        {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(raw).decode()}}]}


def step(number):
    args = {"action": "click", "x": number, "y": 5}
    receipt = completed_action_message("computer_action", args, "ok", operation_id=f"op-{number}", run_id="r",
                                       status="succeeded", ok=True, exit_code=0)
    return [{"role": "assistant", "content": f'Move {number} is made. {json.dumps({"tool": "computer_action", "args": args})}'},
            receipt, {"role": "user", "content": "[System Result from computer_action]\nGuest input dispatched (click)."},
            picture(number)]


def job(steps, system=60000, history=20):
    messages = [{"role": "system", "content": "S" * system}]
    for n in range(history):
        messages.append({"role": "assistant" if n % 2 else "user", "content": f"old {n} " + "h" * 1000})
    messages.append({"role": "user", "content": "Cole \u2192 you: stay at the table until it is over"})
    anchor_current_request(messages)
    messages.append({"role": "user", BODY_RECORD: "live", "content": "[Live]\nclock\n[End System Live Context]"})
    for n in range(steps):
        messages += step(n)
    return messages


def text(messages):
    return "\n".join(m["content"] if isinstance(m["content"], str) else m["content"][0]["text"] for m in messages)


class LongJobs(unittest.TestCase):
    def test_a_picture_costs_what_the_model_reads(self):
        # 1447 tokens for 1600x900 in the llama.cpp log of 2026-12-29, 3.4 characters a token
        self.assertAlmostEqual(message_size(picture(1)) / 3.4, 1450, delta=30)
        self.assertLess(message_size(picture(1, 560, 230)) / 3.4, 200)

    def test_a_job_that_fits_is_left_alone(self):
        messages = job(3)
        self.assertEqual(fit_messages(messages), messages)

    def test_two_hundred_steps_fit_and_keep_what_matters(self):
        messages = job(200)
        messages.insert(-8, {"role": "user", "content": "Cole \u2192 you: and play a bit faster", ANCHOR: True})
        fitted = fit_messages(messages)
        self.assertLessEqual(sum(map(message_size, fitted)), 174000)
        self.assertEqual(fitted[-4 * 1:], messages[-4 * 1:])
        whole = text(fitted)
        self.assertIn("stay at the table until it is over", whole)
        self.assertIn("play a bit faster", whole)
        self.assertIn("old 0 ", whole)  # the job makes room for itself first, not at the cost of the conversation
        self.assertIn('You wrote: "Move 180 is made."', whole)
        self.assertIn("still earlier steps are only in the Tools tab", whole)
        self.assertGreaterEqual(sum(1 for m in fitted if isinstance(m["content"], list)), KEEP_STEPS - 1)

    def test_the_start_of_the_prompt_holds_still_between_steps(self):
        starts = []
        for steps in range(30, 60):
            fitted = fit_messages(job(steps))
            starts.append(next(m["content"] for m in fitted if "Earlier steps of this same job" in str(m["content"])))
        self.assertLessEqual(len(set(starts)), 9)  # it moves once in four steps, not on every one

    def test_a_full_conversation_gives_way_once_before_the_job_shortens_itself(self):
        cuts = set()
        for steps in range(1, 40):
            fitted = fit_messages(job(steps, system=100000, history=48))
            self.assertLessEqual(sum(map(message_size, fitted)), 174000)
            cuts.add(sum(str(m["content"]).startswith("old ") for m in fitted))
        self.assertLessEqual(len(cuts), 3, cuts)

    def test_the_last_picture_stays_even_when_it_is_old(self):
        messages = job(30)
        for n in range(100, 140):
            messages += step(n)[:3]
            messages[-1]["content"] += "x" * 3000
        fitted = fit_messages(messages)
        self.assertEqual([m for m in fitted if isinstance(m["content"], list)], [picture(29)])

    def test_last_image_survives_a_second_history_cut_and_new_input(self):
        messages = job(1, system=89000, history=0)
        for n in range(2, 28):
            messages += step(n)[:3]
        prompt = {"role": "user", "content": "[System] This literal prefix is from a person.", ANCHOR: True}
        messages.insert(8, prompt)
        fitted = fit_messages(messages, max_chars=40000)
        self.assertIn(picture(0), fitted)
        self.assertIn(prompt, fitted)
        self.assertLessEqual(sum(map(message_size, fitted)), 40000)

    def test_old_unsuccessful_attempts_stay_distinct(self):
        messages = job(100)
        i = next(i for i, m in enumerate(messages) if m.get("_nova_receipt_anchor"))
        messages[i] = completed_action_message("write_file", {}, "uncertain", operation_id="first",
                                                run_id="r", status="unknown", ok=None, exit_code=None)
        self.assertIn("write_file unknown x1", text(fit_messages(messages)))

    def test_explicit_request_cannot_silently_lose_its_picture(self):
        with self.assertRaisesRegex(ValueError, "budget"):
            fit_messages([dict(picture(2), **{ANCHOR: True})], max_chars=1500)

    def test_the_audit_of_a_long_job_stays_bounded_and_says_so(self):
        receipts = [("computer_action", {"x": n}, "ok") for n in range(300)]
        shown = witness.render_audit_receipts(receipts)
        self.assertIn("250 earlier steps of this same turn also ran and are not shown (computer_action 250)", shown)
        self.assertNotIn('"x": 249', shown)
        self.assertEqual(shown.count("-> ok"), 50)
        self.assertNotIn("not shown", witness.render_audit_receipts(receipts[:60]))


class TooLong(unittest.IsolatedAsyncioTestCase):
    async def test_a_prompt_the_model_calls_too_long_is_sent_shorter(self):
        sizes, said = [], []

        def answer(request):
            self.assertEqual(json.loads(request.content)["max_tokens"], 8192)
            sizes.append(len(request.content))
            if len(sizes) < 3:
                return httpx.Response(400, json={"error": {"message": "the request exceeds the available context size"}})
            return httpx.Response(200, content=b'data: {"choices":[{"delta":{"content":"hello"}}]}\n\ndata: [DONE]\n\n')

        real = httpx.AsyncClient

        async def token(value):
            said.append(value)

        with patch.object(reply_loop.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(answer))), \
                patch.object(reply_loop, "body_path", side_effect=OSError("no files in a test")), patch("builtins.print"):
            result = await reply_loop._fetch_llama_streaming(job(200), token, max_tokens=16384)
        self.assertEqual((result, said), ("hello", ["hello"]))
        self.assertTrue(sizes[0] > sizes[1] > sizes[2], sizes)


if __name__ == "__main__":
    unittest.main()
