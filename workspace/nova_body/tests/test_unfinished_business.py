# Last updated: 2026-12-28 21:44:43
# @nova: What Cole asked, what is set aside and what Nova wants all survive a change of subject.
"""Unfinished business. Subjects here are deliberately unrelated to each other; nothing may depend on one."""
from datetime import datetime, timedelta
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from nova.acting import tool_router
from nova.checking import witness
from nova.senses import environment
from nova.thinking import drives, principals, reply_loop, task_board, wake_cycle

ASK = 'Compare those three heat pumps and tell me which one you would pick.'
ASIDE = 'Fair. I am going to walk the dog before I decide.'


def ago(**delta):
    return (datetime.now() - timedelta(**delta)).isoformat()


class Isolated(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.said = []
        for target, name, value in (
                (environment, '_COLE_INTENT', root / 'cole_intent.json'), (drives, '_STATE', root / 'drives.json'),
                (environment, '_INTERRUPT', root / 'interrupt.json'), (task_board, '_STORE', root / 'tasks.json'),
                (wake_cycle, '_STATE', root / 'autonomy.json'), (principals, '_STATE', root / 'users.json'),
                (witness, '_rows', lambda tail=200: list(self.said))):
            patcher = patch.object(target, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def hear(self, author, content, **when):
        self.said.append({'author': author, 'content': content, 'timestamp': ago(**when)})

    def tool(self, tool, **args):
        return tool_router._execute_tool_inner(tool, args)


class WhatColeAsked(Isolated):
    def test_an_aside_does_not_replace_the_request_before_it(self):
        environment.record_cole_directive(ASK)
        environment.record_cole_directive(ASIDE)
        self.assertEqual([a['text'] for a in environment.cole_asks()], [ASK, ASIDE])
        for prompt in (wake_cycle.build_reflection(False, 'directive'), wake_cycle.build_decision('ok', False, 'directive')):
            self.assertIn(ASK, prompt)
            self.assertLess(prompt.index(ASK), prompt.index(ASIDE))
            self.assertNotIn('NOT yet been done', prompt)  # nobody checked, so nobody may say so

    def test_settling_one_keeps_the_other(self):
        environment.record_cole_directive(ASK)
        environment.record_cole_directive(ASIDE)
        first, second = [a['id'] for a in environment.cole_asks()]
        wake_cycle.apply_decision('ACTIONS: ' + json.dumps({'settled': [second]}))
        self.assertEqual([a['id'] for a in environment.cole_asks()], [first])

    def test_a_task_for_one_of_several_does_not_silently_settle_all(self):
        environment.record_cole_directive(ASK)
        environment.record_cole_directive(ASIDE)
        wake_cycle.apply_decision('ACTIONS: {"create":[{"title":"Heat pump comparison"}]}')
        self.assertEqual(len(environment.cole_asks()), 2)

    def test_a_task_settles_the_only_one(self):
        environment.record_cole_directive(ASK)
        wake_cycle.apply_decision('ACTIONS: {"create":[{"title":"Heat pump comparison"}]}')
        self.assertEqual(environment.cole_asks(), [])

    def test_each_message_wakes_her_at_most_three_times(self):
        environment.record_cole_directive(ASK)
        for _ in range(2):
            wake_cycle.apply_decision('nothing to do')
        environment.record_cole_directive(ASIDE)
        wake_cycle.apply_decision('nothing to do')
        self.assertEqual([a['text'] for a in environment.cole_asks()], [ASIDE])  # the newer one keeps its own count
        for _ in range(2):
            wake_cycle.apply_decision('nothing to do')
        self.assertEqual(environment.cole_asks(), [])

    def test_only_cole_is_cole(self):
        for speaker in ('Cowork Claude', 'Codex', 'GPT Astra', ''):
            environment.record_cole_directive(ASK, speaker)
        self.assertEqual(environment.cole_asks(), [])
        self.assertEqual(environment.cole_directive(), '')
        environment.record_cole_directive(ASK)
        for speaker in ('Cowork Claude', 'Codex', ''):
            environment.record_cole_directive(ASK, speaker)  # someone repeating him must not remove his words
        self.assertEqual([a['text'] for a in environment.cole_asks()], [ASK])

    def test_the_old_file_still_reads(self):
        old = {'text': ASK, 'speaker': 'Cole', 'ts': ago(minutes=5), 'consumed': False}
        environment._COLE_INTENT.write_text(json.dumps(old), encoding='utf-8')
        self.assertEqual(environment.cole_directive(), ASK)
        environment.record_cole_directive(ASIDE)
        self.assertEqual([a['text'] for a in environment.cole_asks()], [ASK, ASIDE])
        environment._COLE_INTENT.write_text(json.dumps({**old, 'consumed': True}), encoding='utf-8')
        self.assertEqual(environment.cole_asks(), [])

    def test_bad_or_old_records_are_ignored(self):
        for text in ('not json', '[]', '{"asks": [1, {"text": 5}, {"text": "x", "speaker": "Cole", "id": "a1", "ts": "never"}]}',
                     json.dumps({'text': ASK, 'speaker': 'Cole', 'ts': ago(hours=7), 'consumed': False})):
            environment._COLE_INTENT.write_text(text, encoding='utf-8')
            self.assertEqual(environment.cole_asks(), [], text)
            environment.record_cole_directive(ASIDE)
            self.assertEqual(environment.cole_directive(), ASIDE)

    def test_the_list_stays_short(self):
        for n in range(12):
            environment.record_cole_directive(f'Message number {n}')
        self.assertEqual([a['text'] for a in environment.cole_asks()], [f'Message number {n}' for n in range(7, 12)])


class SetAside(Isolated):
    def park(self, **more):
        result = self.tool('create_task', title='Which heat pump', whose_move='Cole', waiting_on='he is deciding',
                           resume_when='he brings up heating again', **more)
        self.assertEqual(result.status, 'succeeded')
        return next(iter(task_board.all_tasks()))

    def test_repeated_wait_does_not_erase_who_decides(self):
        tid = self.park()
        original = task_board.get(tid)
        for who in ('', 'me', 'Cole'):
            result = self.tool('defer_task', task_id=tid, reason='he wants to think', whose_move=who)
            self.assertEqual(result.status, 'succeeded')
            self.assertIn("Cole's move", result)
            self.assertEqual(original, task_board.get(tid))
            self.assertEqual(self.tool('resume_task', task_id=tid, because='I feel ready').status, 'refused')

    def test_repeated_wait_keeps_a_new_condition_and_the_answer_marker(self):
        tid = self.park()
        before = task_board.get(tid)
        result = self.tool('defer_task', task_id=tid, reason='he said so', whose_move='Cole', resume_when='Friday')
        self.assertEqual(result.status, 'succeeded')
        self.assertIn('Comes back when: Friday', result)
        after = task_board.get(tid)
        changed = {key for key in after if after[key] != before.get(key)} - {'updated', 'updated_at'}
        self.assertEqual(changed, {'resume_when'})

    def test_handing_a_waiting_item_to_someone_else_is_refused_out_loud(self):
        tid = self.park()
        before = task_board.get(tid)
        result = self.tool('defer_task', task_id=tid, reason='ask Codex instead', whose_move='Codex')
        self.assertEqual(result.status, 'failed')
        self.assertIn('Nothing changed', result)
        log, _ = task_board.apply_actions({'wait': [{'id': tid, 'waiting_on': 'review', 'whose_move': 'Codex'}]})
        self.assertIn('not handed on', str(log))
        self.assertEqual(task_board.get(tid), before)

    def test_repeated_wait_keeps_an_answer_that_already_arrived(self):
        self.hear('Cole', "I'll decide later.", seconds=-20)
        tid = self.park()
        self.hear('Cole', 'Go with the second heat pump.', seconds=-2)
        before = task_board.get(tid)
        log, _ = task_board.apply_actions({'wait':[{'id':tid, 'waiting_on':'ask again', 'whose_move':'Cole'}]})
        self.assertNotIn('ask again', str(log))
        self.assertEqual(task_board.get(tid), before)
        self.assertEqual(self.resume(tid, 'Go with the second heat pump').status, 'succeeded')
        self.assertTrue(task_board.wait(tid, 'Code review', whose_move='Codex'))
        self.assertEqual(task_board.waits_for(task_board.get(tid)), 'Astra')

    def test_repeated_wait_preserves_legacy_named_reason_but_allows_outside_updates(self):
        tid = task_board.create('Review the drawing')
        task_board.wait(tid, "Waiting for Cole's answer")
        task_board.wait(tid, 'later')
        self.assertEqual(task_board.waits_for(task_board.get(tid)), 'Cole')
        parcel = task_board.create('Track a delivery')
        task_board.wait(parcel, 'not here yet')
        task_board.wait(parcel, 'delayed until Friday')
        self.assertEqual(task_board.get(parcel)['waiting_on'], 'delayed until Friday')

    def test_an_open_question_is_kept_but_is_not_work(self):
        tid = self.park()
        self.assertEqual(task_board.get(tid)['status'], 'waiting')
        self.assertIsNone(wake_cycle.pick_execution_target())
        shown = task_board.render_resume_context(None, 6000)
        for part in ('Which heat pump', "Cole's move", 'he brings up heating again', 'no reason to remind anyone'):
            self.assertIn(part, shown)
        self.assertNotIn('unfinished tasks: 1', shown)
        decision = wake_cycle.build_decision('ok', False, 'scheduled')
        self.assertIn("someone else's move", decision)
        self.assertNotIn('you have OPEN work', decision)

    def test_an_aside_from_him_does_not_make_it_work(self):
        tid = self.park()
        self.hear('Cole', 'The second heat pump looks fine to me.', minutes=5)  # before it was set aside
        result = self.tool('resume_task', task_id=tid, because='he answered', quote='The second heat pump looks fine to me.')
        self.assertEqual((result.status, task_board.get(tid)['status']), ('refused', 'waiting'))
        self.assertEqual(self.tool('resume_task', task_id=tid, because='he is back').status, 'refused')

    def test_his_answer_makes_it_work_again(self):
        tid = self.park()
        self.hear('Cole', '[Cole is speaking to you]\nOkay, go with the second heat pump.', seconds=-1)
        result = self.tool('resume_task', task_id=tid, because='he chose', quote='go with the second heat pump')
        self.assertEqual(result.status, 'succeeded', str(result))
        task = task_board.get(tid)
        self.assertEqual((task['status'], task['whose_move'], task['resume_when']), ('open', '', ''))
        self.assertIn('go with the second heat pump', task['progress'][-1]['note'])
        self.assertEqual(wake_cycle.pick_execution_target(), tid)

    def test_claude_and_codex_cannot_answer_for_cole(self):
        tid = self.park()
        for author in ('Cowork Claude', 'Codex', 'GPT Astra', 'Nova', 'Visitor', 'Colette'):
            self.hear(author, 'Okay, go with the second heat pump.', seconds=-1)
        result = self.tool('resume_task', task_id=tid, because='answered', quote='go with the second heat pump')
        self.assertEqual((result.status, task_board.get(tid)['status']), ('refused', 'waiting'))

    def resume(self, tid, quote):
        return self.tool('resume_task', task_id=tid, because='he answered', quote=quote)

    def test_a_short_yes_counts_only_after_my_question_about_it(self):
        tid = self.park()
        self.hear('Cole', 'Look at the yesterday photos.', seconds=-1)
        self.assertEqual(self.resume(tid, 'yes').status, 'refused')       # letters inside another word
        self.hear('Nova', 'Are you coming to the book club on Friday?', seconds=-2)
        self.hear('Cole', '[Cole is speaking to you]\nYes!', seconds=-3)
        refused = self.resume(tid, 'yes')
        self.assertEqual((refused.status, task_board.get(tid)['status']), ('refused', 'waiting'))
        self.assertIn('ask them about this item by name', str(refused))
        self.hear('Cowork Claude', 'Did the heat pump brochure arrive?', seconds=-4)
        self.hear('Cole', 'Yes!', seconds=-5)
        self.assertEqual(self.resume(tid, 'yes').status, 'refused')       # he answered Claude, not her
        self.hear('Nova', 'So the quiet heat pump it is?', seconds=-6)
        self.hear('Cole', 'Yes!', seconds=-7)
        self.assertEqual(self.resume(tid, 'yes').status, 'succeeded')
        self.assertIn('So the quiet heat pump it is?', task_board.get(tid)['progress'][-1]['note'])

    def test_a_full_answer_to_something_else_is_not_an_answer(self):
        tid = self.park()
        self.hear('Nova', 'What did you think of the book?', seconds=-1)
        self.hear('Cole', 'The second one was better than the first, I would go with that.', seconds=-2)
        self.assertEqual(self.resume(tid, 'I would go with that').status, 'refused')

    def test_the_same_second_is_not_after(self):
        moment = datetime.now().replace(microsecond=0)
        self.said.append({'author': 'Nova', 'content': 'Shall I order the heat pump?', 'timestamp': moment.isoformat()})
        self.said.append({'author': 'Cole', 'content': 'yes', 'timestamp': moment.isoformat()})
        tid = self.park()
        self.assertEqual(self.resume(tid, 'yes').status, 'refused')

    def test_a_do_not_in_front_of_the_quote_is_kept(self):
        tid = self.park()
        self.hear('Cole', 'Do not go with the second heat pump, it is too loud.', seconds=-1)
        result = self.resume(tid, 'go with the second heat pump')
        self.assertEqual(result.status, 'succeeded')  # he did answer; what he said must survive whole
        for text in (str(result), task_board.get(tid)['progress'][-1]['note']):
            self.assertIn('Do not go with the second heat pump, it is too loud.', text)
        self.assertIn('not a yes to anything', str(result))

    def test_codex_counts_for_what_codex_owes(self):
        tid = task_board.create('Review the drawing')
        self.tool('defer_task', task_id=tid, reason='Codex is checking it', whose_move='Codex')
        self.hear('GPT Astra', 'The drawing is fine, carry on.', seconds=-1)
        self.assertEqual(self.tool('resume_task', task_id=tid, because='checked', quote='The drawing is fine').status, 'succeeded')

    def test_her_own_and_outside_waits_need_only_a_reason(self):
        for move in ('', 'me', 'the delivery'):
            tid = task_board.create('Something')
            self.tool('defer_task', task_id=tid, reason='not now', whose_move=move, resume_when='the parcel arrives')
            self.assertEqual(self.tool('resume_task', task_id=tid).status, 'refused')
            self.assertEqual(self.tool('resume_task', task_id=tid, because='it arrived').status, 'succeeded')

    def test_items_parked_before_this_existed(self):
        old, other = task_board.create('Old question'), task_board.create('Old blocker')
        for tid, reason in ((old, "Waiting for Cole's approval"), (other, 'Need source access')):
            store = task_board._load()
            store['tasks'][tid].update(status='waiting', waiting_on=reason)
            task_board._save(store)
        self.assertEqual(self.tool('resume_task', task_id=old, because='it is time').status, 'refused')
        self.assertEqual(self.tool('resume_task', task_id=other, because='access granted').status, 'succeeded')

    def test_the_same_question_is_kept_once(self):
        first = self.tool('defer_task', title='Workshop: garage or attic', reason='his call', whose_move='Cole', resume_when='he is back')
        before = dict(task_board.all_tasks())
        again = self.tool('defer_task', title=' workshop:  Garage or attic', reason='he wants to sleep on it', whose_move='Cole')
        self.assertEqual((first.status, again.status), ('succeeded', 'succeeded'))
        self.assertIn('Already set aside', str(again))
        self.assertEqual(task_board.all_tasks(), before)  # the first one, its marker and its condition are untouched
        self.tool('defer_task', title='Workshop: garage or attic', reason='Codex measures it', whose_move='Codex')
        self.tool('defer_task', title='Workshop heating', reason='his call', whose_move='Cole')
        self.assertEqual(len(task_board.all_tasks()), 3)
        self.hear('Cole', 'The garage for the workshop.', seconds=-1)
        self.assertEqual(self.resume('t1', 'The garage for the workshop').status, 'succeeded')
        self.tool('defer_task', title='Workshop: garage or attic', reason='he doubts it', whose_move='Cole')
        self.assertEqual(len(task_board.all_tasks()), 4)  # an open item is not a parked one

    def test_a_different_question_is_never_swallowed(self):
        pairs = (('Paint the shed', 'Do not paint the shed'), ('Pick option 1', 'Pick option 2'),
                 ('Move workshop to attic', 'Move attic to workshop'))
        for n, (one, other) in enumerate(pairs, 1):
            for title in (one, other):
                self.tool('defer_task', title=title, reason='his call', whose_move='Cole')
            self.assertEqual(len(task_board.all_tasks()), 2 * n, other)
        for name in ('Anna', 'Taylor', ' anna '):
            self.tool('defer_task', title='Call about the roof', reason='waiting', whose_move=name)
        self.assertEqual(len(task_board.all_tasks()), 2 * len(pairs) + 2)

    def test_one_shared_word_is_chance(self):
        tid = task_board.create('Choose the blue banner')
        self.tool('defer_task', task_id=tid, reason='his call', whose_move='Cole')
        self.hear('Cole', 'I finished the blue book.', seconds=-1)
        self.assertEqual(self.resume(tid, 'I finished the blue book').status, 'refused')
        self.hear('Cole', 'Blue banner, yes.', seconds=-2)
        self.assertEqual(self.resume(tid, 'Blue banner, yes').status, 'succeeded')

    def test_a_message_too_long_to_keep_whole_is_not_kept_in_part(self):
        tid = self.park()
        self.hear('Cole', 'About the heat pump, ' + 'and so on ' * 100 + 'do not go ahead.', seconds=-1)
        result = self.resume(tid, 'About the heat pump')
        self.assertEqual((result.status, task_board.get(tid)['status']), ('refused', 'waiting'))
        self.assertIn('too long to keep whole', str(result))

    def test_a_failed_set_aside_says_so(self):
        """She read "Task deferred: ..." on a failed call and told him it was set aside."""
        result = self.tool('defer_task', task_id='02b3095a', reason='he should choose', whose_move='Cole')
        self.assertEqual(result.status, 'failed')
        self.assertIn('Nothing was set aside', str(result))
        self.assertEqual(task_board.all_tasks(), {})

    def test_keeping_a_new_question_open_takes_one_step(self):
        """She went straight to defer_task with a guessed id, twice in three runs on the real model."""
        for extra in ({}, {'task_id': 't147'}):
            result = self.tool('defer_task', title='Name for the boat', reason='he has not picked', whose_move='Cole',
                               resume_when='he picks', **extra)
            self.assertEqual(result.status, 'succeeded', str(result))
        for task in task_board.all_tasks().values():
            self.assertEqual((task['title'], task['status'], task_board.waits_for(task)), ('Name for the boat', 'waiting', 'Cole'))

    def test_a_question_created_in_her_own_time_is_not_work_either(self):
        wake_cycle.apply_decision('ACTIONS: ' + json.dumps({'create': [
            {'title': 'Which heat pump', 'whose_move': 'Cole', 'resume_when': 'he brings it up'}]}))
        (task,) = task_board.all_tasks().values()
        self.assertEqual((task['status'], task_board.waits_for(task)), ('waiting', 'Cole'))

    def test_the_same_from_her_own_time(self):
        tid = task_board.create('Which heat pump')
        wake_cycle.apply_decision('ACTIONS: ' + json.dumps({'wait': [
            {'id': tid, 'waiting_on': 'deciding', 'whose_move': 'Cole', 'resume_when': 'he raises it'}]}))
        self.assertEqual(task_board.waits_for(task_board.get(tid)), 'Cole')
        wake_cycle.apply_decision('ACTIONS: ' + json.dumps({'resume': [{'id': tid, 'because': 'I want to'}]}))
        self.assertEqual(task_board.get(tid)['status'], 'waiting')

    def test_many_set_aside_do_not_crowd_out_open_work(self):
        for n in range(15):
            task_board.wait(task_board.create(f'Parked {n} ' + 'words ' * 60), 'x' * 400, whose_move='Cole', resume_when='y' * 400)
        task_board.create('The open job', 'details of it')
        shown = task_board.render_resume_context(None, 6000)
        self.assertLessEqual(len(shown), 6000)
        self.assertIn('The open job', shown)
        self.assertIn('details of it', shown)
        listed = shown.count("Cole's move:")
        self.assertIn(f'and {15 - listed} more on the board', shown)
        self.assertGreaterEqual(listed, 3)


class HerOwnTime(Isolated):
    def test_leaving_the_board_alone_is_not_choosing_to_rest(self):
        """The decision prompt promises a pass with live tools. Only a stated rest may skip it."""
        self.assertIn('you get a pass where your TOOLS ARE LIVE', wake_cycle.build_decision('ok', False, 'scheduled'))
        self.assertFalse(wake_cycle.apply_decision('I keep thinking about tides.')['rested'])
        for fine in ('Tides again. ACTIONS: {}', 'Tides. ACTIONS: none', 'Tides.\nACTIONS:\n```json\n{}\n```', 'Tides. ACTIONS:'):
            self.assertFalse(wake_cycle.apply_decision(fine)['rested'], fine)
        self.assertTrue(wake_cycle.apply_decision('ACTIONS: {"rest":"it was a long day"}')['rested'])

    def test_no_answer_and_a_broken_block_are_failures_not_free_time(self):
        for reply in ('', '  \n', 'ACTIONS: corrupted', 'ACTIONS: [', 'I will write. ACTIONS: {"create":[{"title":"x"}', 'ACTIONS: {"rest": nope}'):
            outcome = wake_cycle.apply_decision(reply)
            self.assertTrue(outcome['rested'], reply)
            self.assertRegex(outcome['summary'], 'no decision came back|could not be read')

    def test_nothing_set_aside_becomes_a_message(self):
        task_board.wait(task_board.create('Which heat pump'), 'deciding', whose_move='Cole')
        self.assertIn("Cole's move", wake_cycle.build_reflection(False, 'scheduled'))
        self.assertIn('not a reason to message anyone', wake_cycle.build_decision('ok', False, 'scheduled'))


class WhatSheIsTold(unittest.TestCase):
    def test_every_tool_she_has_is_described_to_her(self):
        """Web search worked for months and was never mentioned. She never once used it."""
        source = Path(reply_loop.__file__).read_text(encoding='utf-8')
        described = source.split('\nAvailable Tools:')[1].split('When you output a JSON tool call')[0]
        missing = [name for name in tool_router.AVAILABLE_TOOLS if f'"{name}"' not in described]
        self.assertEqual(missing, [])


class WhatSheWants(Isolated):
    WISHES = ('learn to whistle in tune', 'paint the harbour at night', 'read every tide table once', 'build a tiny clockwork bird',
              'map the stars above the harbour', 'write one honest poem', 'grow basil from seed', 'understand sourdough starters',
              'fold a thousand paper cranes', 'draw comics about weather', 'compose a lullaby', 'restore an old radio',
              'visit a lighthouse', 'learn knots from sailors', 'photograph frost crystals')

    def test_none_disappear_without_her(self):
        for wish in self.WISHES:
            self.assertTrue(drives.add_want(wish))
        self.assertEqual([w['text'] for w in drives.wants()], list(self.WISHES))
        shown = drives.describe()
        self.assertIn(self.WISHES[-1], shown)
        self.assertIn('11 from before', shown)

    def test_she_can_let_one_go(self):
        for wish in self.WISHES[:4]:
            drives.add_want(wish)
        drives.note_wake('I thought about it.\nLET GO: painting the harbour at night')
        self.assertEqual([w['text'] for w in drives.wants()], [w for w in self.WISHES[:4] if 'harbour' not in w])
        drives.note_wake('LET GO: something I never wanted')
        self.assertEqual(len(drives.wants()), 3)

    def test_a_want_meets_its_open_task_and_nothing_else(self):
        drives.add_want(self.WISHES[3])
        task_board.create('Build a clockwork bird from the brass kit')
        task_board.create('Read the server logs')
        text = wake_cycle.build_reflection(False, 'scheduled')
        self.assertIn('close to an open task', text)
        self.assertIn('Build a clockwork bird', text.split('close to an open task')[1][:300])
        self.assertNotIn('Read the server logs', text.split('close to an open task')[1][:300])

    def test_one_broken_entry_does_not_hide_the_rest(self):
        drives._STATE.write_text(json.dumps({'wants': [5, {'fp': 'x'}, {'text': 'restore an old radio', 'since': ago(days=2)}]}),
                                 encoding='utf-8')
        self.assertIn('restore an old radio', drives.describe())
        task_board.create('Restore the old radio')
        self.assertIn('close to an open task', wake_cycle.build_reflection(False, 'scheduled'))


if __name__ == '__main__':
    unittest.main()
