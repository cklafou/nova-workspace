# Last updated: 2026-12-29 04:27:12
# @nova: Verify that a promised-for-later work reply is delivered and then continued, and that real endings still end the turn.
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import test_conversation_segments as segments
from test_witness_delivery import call, text_of
from nova.runtime.conversation import ActiveTurn
from nova.thinking.work_followthrough import ASK, CONTINUE, WORDS_ONLY, FollowThrough, is_done, leaves_work_for_later

# The real last sentences of her 04:36 reply on 2026-12-27.
REAL = ("My new tooling version adds the lash correction at that layer, then I build it and read the open and "
        "closed frames through my own eyes before calling it fixed. No git, nothing published. Give me a bit and "
        "I'll come back with real frames instead of promises.")


class Detection(unittest.TestCase):
    def test_promises_of_later_work(self):
        for text in (REAL, "Let me actually look.",
                     "I found the layer. I'll build the split version now.", "Hang tight, rendering is next.",
                     "The source is clear. Next I'll edit the mesh.", "I'm going to open Cubism and split it."):
            self.assertTrue(leaves_work_for_later(text), text)

    def test_real_endings(self):
        for text in ("Done. Both eyes close cleanly and the files are in preview/lash.",
                     "I'll build it if you want me to.", "I can split the layer. Want me to start?",
                     "I'm blocked: Cubism is not installed. I'll build it once you install it.",
                     "I'll remember that.", "Good night, Cole. I'll be here.", "",
                     "I'll fix the lash first, that was the plan. It is fixed. Open and closed both look right. "
                     "The package is saved."):
            self.assertFalse(leaves_work_for_later(text), text)

    def test_done_is_only_the_word(self):
        for text in ('DONE', 'Done.', ' **DONE** '):
            self.assertTrue(is_done(text), text)
        for text in ('Done. Both eyes close cleanly.', 'Not done', 'I am done with part one', ''):
            self.assertFalse(is_done(text), text)

    def test_a_private_remark_stays_private_and_a_report_does_not(self):
        follow, remark = FollowThrough(), 'He asked two things and got both. That is his question answered.\n\nDONE'
        self.assertFalse(follow.is_private('DONE', 1))      # nobody asked her anything
        self.assertEqual(follow.next_message('It is saved.', asked_to_act=True, tools_forbidden=False, tools_done=1, loops_left=9), ASK)
        self.assertTrue(follow.is_private('Done.', 1))
        self.assertTrue(follow.is_private(remark, 1))
        self.assertFalse(follow.is_private('The second file is saved too.\nDone.', 2))  # new work since: a report
        self.assertTrue(follow.is_private("There isn't one, and I'd rather tell you that than invent one.", 1))
        self.assertFalse(follow.is_private('Correction: the file says 7, not 4.', 1))
        self.assertFalse(follow.is_private('**Correction:** it says 7.\n\nDONE', 1))
        self.assertFalse(follow.is_private('', 1))
        promised = FollowThrough()
        self.assertEqual(promised.next_message(REAL, asked_to_act=True, tools_forbidden=False, tools_done=1, loops_left=9), CONTINUE)
        self.assertFalse(promised.is_private('I am blocked: the file is locked.', 1))  # a promise she could not keep: he should know

    def test_which_question_and_bounds(self):
        base = dict(asked_to_act=True, tools_forbidden=False, tools_done=1, loops_left=20)
        listing = 'Reading the actual .cjs now, not the grep. I want the real geometry first.'  # her 04:53 stop
        self.assertEqual(FollowThrough().next_message(listing, **base), ASK)
        self.assertEqual(FollowThrough().next_message(REAL, **base), CONTINUE)
        self.assertIsNone(FollowThrough().next_message('Both are built. Which one do you want?', **base))
        self.assertIsNone(FollowThrough().next_message(  # her real ending on 2026-12-29, 02:14
            "That one's doing its job. So: do you want me to tick-and-go, or leave it and count this a wall I hit honestly? "
            "Mine's the second.", **base))
        self.assertEqual(FollowThrough().next_message('Why did it fail? The path was wrong. It is fixed now.', **base), ASK)
        self.assertIsNone(FollowThrough().next_message('Good night, Cole.', **{**base, 'tools_done': 0}))
        f = FollowThrough()
        self.assertEqual([f.next_message(REAL, **base) for _ in range(3)], [CONTINUE, CONTINUE, None])
        self.assertEqual(f.next_message(REAL, **{**base, 'tools_done': 2}), CONTINUE)  # real progress resets it
        f = FollowThrough()
        self.assertEqual([f.next_message('It is built.', **base) for _ in range(2)], [ASK, None])
        self.assertIsNone(FollowThrough().next_message('It is built.', **base, spoken=True))
        self.assertEqual(FollowThrough().next_message(REAL, **base, spoken=True), CONTINUE)
        for change in ({'tools_forbidden': True}, {'loops_left': 1}):
            self.assertIsNone(FollowThrough().next_message(REAL, **{**base, **change}), change)


class InTheReplyLoop(unittest.IsolatedAsyncioTestCase):
    setUp = segments.SegmentTests.setUp
    fetch = segments.SegmentTests.fetch
    worker = segments.SegmentTests.worker
    execute = segments.SegmentTests.execute
    verify = segments.SegmentTests.verify
    run_body = segments.SegmentTests.run_body
    collect_audit = segments.SegmentTests.collect_audit
    collect = segments.SegmentTests.collect

    async def run_job(self, *generations, audits):
        self.segments = []
        self.generations = list(generations)
        self.verdicts = ['PASS'] * audits
        await self.run_body(ActiveTurn(), on_segment=self.collect)

    async def test_unfinished_reply_is_delivered_then_work_goes_on(self):
        listing = 'The folder listing came back. Reading the actual source file now, not the grep.'
        final = 'The fixture was read and its actual receipt is available here.'
        await self.run_job(call('read_file', path='one'), listing, call('read_file', path='two'), final, 'DONE', audits=2)
        self.assertEqual([t for t, _ in self.segments], [listing, final])
        self.assertEqual(len(self.tools), 2)
        self.assertIn(ASK, text_of(self.main_calls[2]))
        self.assertEqual(self.done, [listing + '\n\n' + final])  # DONE is never shown

    async def test_promise_gets_the_firm_message(self):
        final = 'The fixture was read and its actual receipt is available here.'
        await self.run_job(call('read_file', path='one'), REAL, call('read_file', path='two'), final, 'DONE', audits=2)
        self.assertIn(CONTINUE, text_of(self.main_calls[2]))
        self.assertEqual(len(self.tools), 2)

    async def test_repeated_promises_still_end(self):
        await self.run_job(call('read_file', path='one'), *[f'Still on part {n}. Give me a bit.' for n in range(3)], audits=3)
        self.assertEqual([m['final'] for _, m in self.segments], [False, False, True])
        self.assertEqual(len(self.main_calls), 4)

    async def test_private_done_keeps_only_the_visible_audit(self):
        final = 'The fixture was read and its actual receipt is available here.'
        self.segments = []
        self.generations = [call('read_file', path='one'), final, 'DONE']
        self.verdicts = ['PASS']
        await self.run_body(ActiveTurn(), on_audit=self.collect_audit, on_segment=self.collect)
        self.assertEqual(self.done, [final])
        self.assertEqual(self.segments[0][1]['audit']['status'], 'PASS')
        self.assertEqual(self.delivery_audits, [self.segments[0][1]['audit']])

    async def test_a_remark_above_done_is_not_sent(self):
        final = 'The fixture was read and its actual receipt is available here.'
        await self.run_job(call('read_file', path='one'), final, 'He got his answer.\n\nDONE', audits=1)
        self.assertEqual([t for t, _ in self.segments], [final])
        self.assertEqual(self.done, [final])

    async def test_a_report_that_ends_in_done_after_more_work_is_sent(self):
        first, report = 'The first file says 4. Reading the second one now.', 'The second file says 7, so they differ.\n\nDone.'
        await self.run_job(call('read_file', path='one'), first, call('read_file', path='two'), report, 'DONE', audits=2)
        self.assertEqual([t for t, _ in self.segments], [first, report])

    async def test_words_instead_of_done_or_a_step_do_not_end_the_job(self):
        first = "Password's made up and typed. House rules box next, then the join button. Looking for them."  # Dec 29, 01:41
        final = 'The fixture was read and its actual receipt is available here.'
        await self.run_job(call('read_file', path='one'), first, 'Not finished. The checkbox and the button are still open.',
                           call('read_file', path='two'), final, 'DONE', audits=2)
        self.assertIn(WORDS_ONLY, text_of(self.main_calls[3]))
        self.assertEqual(len(self.tools), 2)
        self.assertEqual([t for t, _ in self.segments], [first, final])  # the private words stay private

    async def test_what_stops_her_is_delivered_and_ends_the_job(self):
        first, stopped = 'The first part is typed.', 'The join button does nothing. I clicked it twice and the page stays the same.'
        await self.run_job(call('read_file', path='one'), first, 'It is still open.', stopped, audits=2)
        self.assertEqual([t for t, _ in self.segments], [first, stopped])
        self.assertEqual(len(self.main_calls), 4)

    async def test_a_job_that_keeps_moving_is_not_cut_off(self):
        self.config.update(max_tool_loops=4, max_job_steps=40)
        final = 'All twelve parts were read and their receipts are available here.'
        await self.run_job(*[call('read_file', path=str(n)) for n in range(12)], final, 'DONE', audits=1)
        self.assertEqual(len(self.tools), 12)
        self.assertEqual([t for t, _ in self.segments], [final])

    async def test_the_same_result_again_and_again_still_ends(self):
        self.config.update(max_tool_loops=4, max_job_steps=40)
        await self.run_job(*[call('read_file', path='same') for _ in range(30)], audits=0)
        self.assertEqual(len(self.tools), 5)  # one new result, then four without news

    async def test_a_job_has_a_last_step(self):
        self.config.update(max_tool_loops=4, max_job_steps=9)
        await self.run_job(*[call('read_file', path=str(n)) for n in range(30)], audits=0)
        self.assertEqual(len(self.tools), 9)

    async def test_plain_chat_is_not_asked(self):
        await self.run_job('Good night, Cole. Sleep well, and I will be right here in the morning.', audits=1)
        self.assertEqual(len(self.main_calls), 1)


if __name__ == '__main__':
    unittest.main()
