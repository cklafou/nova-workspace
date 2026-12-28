# @nova: Verify durable input/work recovery, uncertain action barriers and actual model delivery checkpoints in disposable bodies.
# Last updated: 2026-12-29 06:27:43
import asyncio
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

BODY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BODY))
from nova.runtime.work_owner import WorkCoordinator; from nova.runtime.work_owner import current_work_owner
from nova.runtime.recovery import RecoveryStore; from nova.runtime.recovery import RecoveryWriteError


def entry(text='original goal', suffix='0'):
    return {'role':'user', 'content':text, 'request_id':'r'+suffix, 'reply_to':'m'+suffix,
            'conversation_id':'fixture', 'register':'voice_fast'}


class RecoveryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)/'nova_body/logs/runtime/active_work.json'


    async def test_wake_budget_leaves_one_dispatched_action_its_receipt(self):
        coordinator = WorkCoordinator(self.path)
        actions = []
        async def dispatch():
            actions.append("start")
            await asyncio.sleep(0.09)
            actions.append("finish")
            return "saved"
        with self.assertRaises(TimeoutError):
            async with coordinator.lease("autonomy") as owner:
                async with asyncio.timeout(0.04) as owner.timeout:
                    await owner.run_action("write", {"id":"only once"}, dispatch)
                    await owner.run_action("next", {}, dispatch)
        self.assertEqual(actions, ["start", "finish"])
        restored = WorkCoordinator(self.path)
        self.assertFalse(restored.recovery_blocked)
        saved = restored.store.resumable()["attempts"]
        self.assertEqual([a["state"] for a in saved.values()], ["completed"])

    async def test_explicit_stop_interrupts_an_action_even_after_budget(self):
        coordinator = WorkCoordinator(self.path)
        started = asyncio.Event()
        async def dispatch():
            started.set()
            await asyncio.sleep(10)
        async def job():
            async with coordinator.lease("autonomy") as owner:
                async with asyncio.timeout(0.04) as owner.timeout:
                    await owner.run_action("write", {}, dispatch)
        task = asyncio.create_task(job())
        await asyncio.wait_for(started.wait(), 2)
        await asyncio.sleep(0.08)
        if not task.done():
            coordinator.active.request_stop()
        with self.assertRaises(asyncio.CancelledError):
            await asyncio.wait_for(task, 1)

    async def test_wake_deadline_never_starts_late_action(self):
        coordinator = WorkCoordinator(self.path)
        called = []
        async def dispatch():
            called.append(True)
        with self.assertRaises(TimeoutError):
            async with coordinator.lease("autonomy") as owner:
                async with asyncio.timeout(0) as owner.timeout:
                    await owner.run_action("write", {}, dispatch)
                    await asyncio.sleep(0)
        self.assertFalse(called)
        self.assertFalse(WorkCoordinator(self.path).recovery_blocked)

    async def test_wake_early_receipt_restores_original_budget(self):
        coordinator = WorkCoordinator(self.path)
        async def dispatch():
            return True
        async with coordinator.lease("autonomy") as owner:
            async with asyncio.timeout(30) as owner.timeout:
                original = owner.timeout.when()
                await owner.run_action("write", {}, dispatch)
                self.assertEqual(owner.timeout.when(), original)

    async def test_wake_failed_dispatch_restores_original_budget_and_stays_unknown(self):
        coordinator = WorkCoordinator(self.path)
        async def dispatch():
            raise RuntimeError("possibly changed state")
        with self.assertRaisesRegex(RuntimeError, "possibly changed"):
            async with coordinator.lease("autonomy") as owner:
                async with asyncio.timeout(30) as owner.timeout:
                    original = owner.timeout.when()
                    try:
                        await owner.run_action("write", {}, dispatch)
                    finally:
                        self.assertEqual(owner.timeout.when(), original)
        self.assertTrue(WorkCoordinator(self.path).recovery_blocked)


    async def test_skip_confirmed_same_reflection_only_after_restarting(self):
        coordinator = WorkCoordinator(self.path)
        calls = []
        async def save():
            calls.append('save')
        async with coordinator.lease('autonomy') as owner:
            await owner.run_action('save_reflection', {'reflection':'unchanged'}, save)
            owner.mark_interrupted("synthetic interruption")
        restored = WorkCoordinator(self.path)
        async with restored.lease('autonomy') as owner:
            self.assertTrue(owner.recovered)
            await owner.run_action('save_reflection', {'reflection':'unchanged'}, save)
            self.assertEqual(calls,['save'])
            await owner.run_action('save_reflection', {'reflection':'new'}, save)
            self.assertEqual(calls,['save','save'])
        self.assertFalse(restored.recovery_pending)

    async def test_same_reflection_does_not_bypass_uncertain_work(self):
        coordinator = WorkCoordinator(self.path)
        async def save():
            return None
        async with coordinator.lease('autonomy') as owner:
            await owner.run_action('save_reflection', {'reflection':''}, save)
            await owner.checkpoint(dict(type="tool_started",tool="write_file",args={},operation_id="open"))
            owner.mark_interrupted("synthetic unknown outcome")
        restored = WorkCoordinator(self.path)
        async with restored.lease('autonomy') as owner:
            with self.assertRaisesRegex(RuntimeError, "Recovery held"):
                await owner.run_action('save_reflection', {'reflection':''}, save)
        self.assertTrue(restored.recovery_blocked)

    async def test_do_not_skip_duplicate_decisions_on_recovery(self):
        coordinator = WorkCoordinator(self.path)
        async def apply():
            return {"rested":True}
        async with coordinator.lease('autonomy') as owner:
            await owner.run_action('apply_decision', {'reply':'test'}, apply)
            owner.mark_interrupted("synthetic interruption")
        async with WorkCoordinator(self.path).lease('autonomy') as owner:
            with self.assertRaisesRegex(RuntimeError, "Recovery held"):
                await owner.run_action('apply_decision', {'reply':'test'}, apply)

    async def interrupted(self, *, tool=True, complete=False, partial=False, kind='autonomy'):
        owner_id = None
        coordinator = WorkCoordinator(self.path)
        try:
            async with coordinator.lease(kind, focus='task-17') as owner:
                owner_id = owner.id
                owner.bind_inputs([entry()])
                owner.record_phase('execution', 'Verified the first file, remaining goal stays open.')
                await owner.checkpoint({'type':'generation_started','turn_id':'turn-a'})
                if partial:
                    await owner.checkpoint({'type':'segment_prepared', 'turn_id':'turn-a', 'segment_index':1,
                        'input_revision':0,'final':False,'text':'Already delivered part','audit':{'status':'INCOMPLETE'}})
                    await owner.checkpoint({'type':'segment_delivered', 'turn_id':'turn-a','segment_index':1,
                        'input_revision':0,'final':False,'text':'Already delivered part','audit':{'status':'INCOMPLETE'}})
                if tool:
                    await owner.checkpoint({'type':'tool_started','turn_id':'turn-a','tool':'write_file',
                        'args':{'path':'result.txt','content':'one'},'operation_id':'attempt-1'})
                    if complete:
                        await owner.checkpoint({'type':'tool_completed','turn_id':'turn-a','operation_id':'attempt-1',
                            'outcome':{'ok':True,'status':'completed','text':'written and checked'}})
                coordinator.receive_input(entry('follow-up stays ordered', '1'))
                raise RuntimeError('simulated abrupt interruption')
        except RuntimeError:
            pass
        return owner_id

    async def one_command(self, coordinator, number, outcome, command='node build.cjs', *, cut=False, look=False, audit=None):
        async with coordinator.lease('conversation') as owner:
            owner.bind_inputs([entry(f'part {number}', str(number))])
            turn = f'turn-{number}'
            await owner.checkpoint({'type':'generation_started','turn_id':turn})
            if look:
                await owner.checkpoint({'type':'tool_started','turn_id':turn,'tool':'list_dir','args':{},'operation_id':f'look-{number}'})
                await owner.checkpoint({'type':'tool_completed','turn_id':turn,'operation_id':f'look-{number}',
                    'outcome':{'ok':True,'status':'succeeded'}})
            started = await owner.checkpoint({'type':'tool_started','turn_id':turn,'tool':'run_command',
                'args':{'command':command},'operation_id':f'op-{number}'})
            if started['allow']:
                await owner.checkpoint({'type':'tool_completed','turn_id':turn,'operation_id':f'op-{number}','outcome':outcome})
            await owner.checkpoint({'type':'segment_delivered','turn_id':turn,'segment_index':1,'input_revision':0,
                'final':True,'text':'report','audit':audit or {}})
            await owner.checkpoint({'type':'generation_error' if cut else 'generation_finished','turn_id':turn})
        return started['allow']

    async def test_a_failure_she_saw_does_not_freeze_the_next_turn(self):
        for number, status in enumerate(('failed', 'refused')):
            with self.subTest(status):
                coordinator = WorkCoordinator(self.path.with_name(status + '.json'))
                self.assertTrue(await self.one_command(coordinator, 1, {'ok':False,'status':status,'exit_code':1}))
                self.assertFalse(coordinator.recovery_pending)
                self.assertTrue(await self.one_command(coordinator, 2, {'ok':True,'status':'succeeded'}, 'dir'))
                self.assertTrue(await self.one_command(coordinator, 3, {'ok':True,'status':'succeeded'}))

    async def test_an_unseen_or_unclear_result_still_holds(self):
        for status in ('unknown', 'partial', 'cancelled', 'timed_out'):
            with self.subTest(status):
                coordinator = WorkCoordinator(self.path.with_name(status + '.json'))
                unclear = {'ok':None if status == 'unknown' else False,'status':status}
                await self.one_command(coordinator, 1, unclear, cut=True)
                self.assertTrue(coordinator.recovery_pending)
                self.assertFalse(await self.one_command(coordinator, 2, {}, 'dir'))

    async def test_a_finished_chat_is_not_carried_into_the_next_one(self):
        """Dec 28: one refused link in a finished chat, and three later chats were told to continue it."""
        for status in ('unknown', 'partial', 'timed_out', 'failed'):
            with self.subTest(status):
                coordinator = WorkCoordinator(self.path.with_name('finished-' + status + '.json'))
                await self.one_command(coordinator, 1, {'ok':None if status == 'unknown' else False,'status':status})
                self.assertFalse(coordinator.recovery_pending)
                self.assertTrue(await self.one_command(coordinator, 2, {'ok':True,'status':'succeeded'}, 'dir'))
                self.assertFalse(await self.one_command(coordinator, 3, {}), 'the same unclear action needs a look first')
                self.assertTrue(await self.one_command(coordinator, 4, {'ok':True,'status':'succeeded'}, look=True))

    async def test_uncertain_repeat_survives_history_rollover_and_clock_reads(self):
        coordinator = WorkCoordinator(self.path)
        self.assertTrue(await self.one_command(coordinator, 1, {"ok": None, "status": "unknown"}))
        for i in range(2, 12):
            self.assertTrue(await self.one_command(coordinator, i, {"ok": True, "status": "succeeded"}, f"echo {i}"))
        fresh = WorkCoordinator(self.path)
        async with fresh.lease("conversation") as owner:
            await owner.checkpoint({"type": "generation_started", "turn_id": "new"})
            await owner.checkpoint({"type": "tool_started", "turn_id": "new", "operation_id": "clock",
                                    "tool": "get_time", "args": {}})
            await owner.checkpoint({"type": "tool_completed", "turn_id": "new", "operation_id": "clock",
                                    "outcome": {"ok": True, "status": "succeeded"}})
            result = await owner.checkpoint({"type": "tool_started", "turn_id": "new", "operation_id": "repeat",
                                             "tool": "run_command", "args": {"command": "node build.cjs"}})
            self.assertFalse(result["allow"])

    async def test_interrupted_or_unpublished_generations_cannot_be_auto_closed(self):
        coordinator = WorkCoordinator(self.path)
        await self.one_command(coordinator, 1, {"ok": False, "status": "timed_out"})
        saved = json.loads(self.path.read_text(encoding="utf-8"))
        old = dict(saved["history"].pop(), state="interrupted", needs_reconciliation=True)
        saved["active"] = old
        for field in ("interrupted", "unpublished", "unreturned", "missing-input", "continued"):
            with self.subTest(field=field):
                data = json.loads(json.dumps(saved))
                active = data["active"]
                if field == "interrupted":
                    active["interrupted"] = True
                elif field == "unpublished":
                    next(iter(active["segments"].values()))["state"] = "prepared"
                elif field == "unreturned":
                    next(iter(active["attempts"].values())).pop("completed_at")
                elif field == "missing-input":
                    data["inputs"] = []
                else:
                    next(iter(active["generations"].values()))["state"] = "continued"
                self.path.write_text(json.dumps(data), encoding="utf-8")
                self.assertTrue(WorkCoordinator(self.path).recovery_pending)

    def test_wait_without_a_frame_cannot_clear_a_replay_hold(self):
        from nova.runtime.recovery import _observed_after
        wait = dict(tool="computer_watch", state="completed", args={"until_change": 10},
                    turn_id="current", started_at="02", completed_at="03")
        for action in ("computer_action", "write_file"):
            for env in ({"watch": "unchanged"}, {}, {"watch": "unchanged", "image_size": [8, 8]}):
                wait["outcome"] = {"environment": env}
                self.assertFalse(_observed_after({"w": wait}, "current", action, {}, "01"))
        wait["outcome"] = {"environment": {"image_size": [8, 8]}}
        self.assertTrue(_observed_after({"w": wait}, "current", "computer_action", {}, "01"))

    def test_desktop_repeat_requires_matching_current_observation(self):
        from nova.runtime.recovery import _observed_after
        read = dict(tool="computer_look", state="completed", args={"target": "host"},
                    turn_id="current", started_at="02", completed_at="03")
        attempts = {"look": read}
        args = {"target": "host"}
        self.assertFalse(_observed_after(attempts, "current", "computer_action", {}, "01"))
        self.assertFalse(_observed_after(attempts, "other", "computer_action", args, "01"))
        self.assertFalse(_observed_after(attempts, "current", "computer_action", args, "04"))
        self.assertTrue(_observed_after(attempts, "current", "computer_action", args, "01"))
        attempts["changed"] = dict(read, tool="computer_action")
        self.assertFalse(_observed_after(attempts, "current", "computer_action", args, "01"))

    async def test_a_chat_an_older_version_left_open_is_closed(self):
        coordinator = WorkCoordinator(self.path)
        await self.one_command(coordinator, 1, {'ok':False,'status':'failed'})
        saved = json.loads(self.path.read_text(encoding='utf-8'))
        old = dict(saved['history'].pop(), state='interrupted', needs_reconciliation=True, recovered=True)
        saved['active'] = old
        self.path.write_text(json.dumps(saved), encoding='utf-8')
        fresh = WorkCoordinator(self.path)
        self.assertFalse(fresh.recovery_pending)
        async with fresh.lease('conversation') as owner:
            self.assertNotEqual(owner.id, old['id'])
            self.assertFalse(owner.recovered)
            self.assertNotIn('RESTART RECOVERY', owner.prompt_context())
        self.assertIn(old['id'], [work['id'] for work in fresh.store.data['history']])

    async def test_a_failed_reply_is_not_repeated_to_her_as_saved_output(self):
        coordinator = WorkCoordinator(self.path)
        await self.one_command(coordinator, 1, {'ok':None,'status':'unknown'}, cut=True, audit={'status':'CONCERN'})
        async with coordinator.lease('conversation') as owner:
            context = owner.prompt_context(12000)
        self.assertNotIn('): report', context)
        self.assertIn('Nothing in it counts as done', context)

    async def test_a_lock_saved_by_the_old_rule_is_released(self):
        await self.interrupted()
        saved = json.loads(self.path.read_text(encoding='utf-8'))
        saved['active']['attempts']['attempt-1'].update(state='uncertain', outcome={'ok':False,'status':'failed','exit_code':1})
        self.path.write_text(json.dumps(saved), encoding='utf-8')
        async with WorkCoordinator(self.path).lease('autonomy') as owner:
            allowed = await owner.checkpoint({'type':'tool_started','tool':'run_command','args':{'command':'x'},'operation_id':'new'})
        self.assertTrue(allowed['allow'])

    async def test_goal_inputs_phases_and_partial_output_survive(self):
        identity = await self.interrupted(partial=True)
        restored = WorkCoordinator(self.path)
        self.assertTrue(restored.recovery_pending)
        self.assertEqual([r['content'] for r in restored.recovery_inputs()], ['original goal','follow-up stays ordered'])
        async with restored.lease('autonomy') as owner:
            self.assertEqual(owner.id, identity)
            self.assertEqual(owner.focus, 'task-17')
            self.assertEqual(owner.goal, 'original goal')
            self.assertEqual(restored.store.data['active']['attempts']['attempt-1']['state'], 'uncertain')
            context = owner.prompt_context(12000)
            for text in ['original goal','Already delivered part','Verified the first file','uncertain']:
                self.assertIn(text, context)
        self.assertTrue(restored.recovery_pending)


    async def test_missing_board_target_does_not_freeze_the_next_wake(self):
        from nova.acting.tool_router import _execute_tool_inner
        from nova.thinking import task_board
        coord = WorkCoordinator(self.path)
        with patch.object(task_board, "_load", return_value={"tasks":{}}), patch.object(task_board, "_save") as save:
            async with coord.lease("autonomy") as owner:
                for tool, args in (("task_progress", {"note":"missing id"}),
                                   ("progress_task", {"task_id":"t404","note":"unknown id"}),
                                   ("defer_task", {"task_id":"t404"}),
                                   ("set_task_acceptance", {"task_id":"t404","checks":[]}),
                                   ("complete_task", {"task_id":"t404"})):
                    await owner.checkpoint(dict(type="tool_started",tool=tool,operation_id=tool,args=args))
                    result = _execute_tool_inner(tool,args)
                    self.assertIs(result.ok, False)
                    await owner.checkpoint(dict(type="tool_completed",operation_id=tool,outcome=result.to_dict()))
                    saved = coord.store.data["active"]["attempts"][tool]
                    self.assertEqual(saved["state"], "verified_not_applied", tool)
                save.assert_not_called()
        self.assertFalse(WorkCoordinator(self.path).recovery_blocked)

    async def test_review_receipt_survives_interrupt_without_claiming_success_or_repeating(self):
        from nova.acting.tool_router import _execute_tool_inner
        from nova.thinking import task_board as board
        with patch.object(board, "_STORE", self.path.with_name("tasks.json")):
            tid = board.create("Compare two drafts")
            args = {"task_id": tid, "result": "Draft two reads better."}
            coord = WorkCoordinator(self.path)
            async with coord.lease("autonomy") as owner:
                start = dict(type="tool_started", tool="complete_task", args=args)
                await owner.checkpoint(dict(start, operation_id="first"))
                result = _execute_tool_inner("complete_task", args)
                self.assertIs(result.ok, False)
                self.assertIn("human review", result)
                await owner.checkpoint(dict(type="tool_completed", operation_id="first", outcome=result.to_dict()))
                owner.mark_interrupted("stop after receipt")
            task = board.get(tid)
            self.assertEqual(task["status"], board.WAITING)
            self.assertEqual(task["proposed_result"], args["result"])
            self.assertNotIn("result", task)
            restored = WorkCoordinator(self.path)
            self.assertFalse(restored.recovery_blocked)
            async with restored.lease("autonomy") as owner:
                self.assertTrue(owner.recovered)
                self.assertEqual(restored.store.data["active"]["attempts"]["first"]["state"], "awaiting_review")
                replay = await owner.checkpoint(dict(start, operation_id="second"))
                self.assertFalse(replay["allow"])
                self.assertIn("review", replay["reason"])
                self.assertNotIn("already completed", replay["reason"])
                other = await owner.checkpoint(dict(type="tool_started", tool="task_progress", operation_id="other"))
                self.assertTrue(other["allow"])
                await owner.checkpoint(dict(type="tool_completed", operation_id="other",
                                            outcome={"status":"succeeded", "ok":True}))
            self.assertTrue(board.complete(tid, "Reviewed", manual=True))
            self.assertEqual(board.get(tid)["status"], board.DONE)

    async def test_review_receipt_cannot_hide_failed_save_changed_checks_or_unrelated_action(self):
        from nova.acting.tool_router import _execute_tool_inner
        from nova.checking import verification
        from nova.thinking import task_board as board
        with patch.object(board, "_STORE", self.path.with_name("tasks.json")):
            args = {"id":board.create("Fixture")}
            coord = WorkCoordinator(self.path)
            checks = [{"kind":"file","path":"missing.txt"}]
            def changed(original):
                board.set_acceptance(args["id"], checks)
                return {"state":"needs_review","checks":[],"ok":False}
            async with coord.lease("autonomy") as owner:
                async def record(op, expect, tool="task_complete", result=None):
                    await owner.checkpoint(dict(type="tool_started", tool=tool, operation_id=op, args=args))
                    if result is None:
                        result = _execute_tool_inner(tool, args)
                    self.assertIs(result.ok, False)
                    await owner.checkpoint(dict(type="tool_completed", operation_id=op, outcome=result.to_dict()))
                    self.assertEqual(coord.store.data["active"]["attempts"][op]["state"], expect)
                    return result
                receipt = await record("alias", "awaiting_review")
                await record("other", "uncertain", "run_command", receipt)
                with patch.object(board, "_save", side_effect=OSError("disk full")):
                    await record("save", "uncertain")
                with patch.object(verification, "verify", side_effect=changed):
                    await record("race", "uncertain")
                with patch.object(verification, "verify", return_value={"state":"failed","checks":[{"ok":False}],"ok":False}):
                    await record("failed", "uncertain")
            self.assertTrue(WorkCoordinator(self.path).recovery_blocked)

    async def test_board_write_failure_remains_uncertain(self):
        from nova.acting.tool_router import task_progress
        from nova.thinking import task_board
        coord = WorkCoordinator(self.path)
        with patch.object(task_board, "_load", return_value={"tasks":{"t1":{"id":"t1"}}}), \
                patch.object(task_board, "_save", side_effect=OSError("write interrupted")) as save:
            async with coord.lease("autonomy") as owner:
                await owner.checkpoint(dict(type="tool_started",tool="task_progress",operation_id="write"))
                result = task_progress("t1", "example")
                save.assert_called_once()
                self.assertIs(result.ok, False)
                await owner.checkpoint(dict(type="tool_completed",operation_id="write",outcome=result.to_dict()))
        self.assertTrue(WorkCoordinator(self.path).recovery_blocked)

    async def test_rejected_cwd_is_not_an_uncertain_shell_effect(self):
        from nova.acting.tool_router import run_command
        coord = WorkCoordinator(self.path)
        async with coord.lease("conversation") as owner:
            for oid in ("preflight", "failure"):
                await owner.checkpoint(dict(type="tool_started", tool="run_command", operation_id=oid))
                with patch("nova.acting.tool_router.run_process") as spawn:
                    result = run_command("must never run", str(self.path.parent/"absent"))
                    spawn.assert_not_called()
                outcome = result.to_dict()
                if oid == "failure":
                    outcome["environment"].pop("dispatch")
                await owner.checkpoint(dict(type="tool_completed", operation_id=oid, outcome=outcome))
            attempts = coord.store.data["active"]["attempts"]
            self.assertEqual(attempts["preflight"]["state"], "verified_not_applied")
            self.assertEqual(attempts["failure"]["state"], "uncertain")

    async def test_uncertain_effect_blocks_all_mutations_but_allows_read_and_deliberate_reconcile(self):
        await self.interrupted()
        restored = WorkCoordinator(self.path)
        async with restored.lease('autonomy') as owner:
            denied = await owner.checkpoint({'type':'tool_started','tool':'run_command',
                'args':{'command':'other mutation'},'operation_id':'attempt-2'})
            self.assertFalse(denied['allow'])
            permitted = await owner.checkpoint({'type':'tool_started','tool':'read_file',
                'args':{'path':'result.txt'},'operation_id':'read-1'})
            self.assertTrue(permitted['allow'])
            await owner.checkpoint({'type':'tool_completed','operation_id':'read-1',
                'outcome':{'ok':True,'status':'completed','text':'fixture proves file absent'}})
            restored.resolve_attempt('attempt-1','verified_not_applied','Independent fixture filesystem check: target absent')
            permitted = await owner.checkpoint({'type':'tool_started','tool':'write_file',
                'args':{'path':'result.txt','content':'one'},'operation_id':'attempt-3'})
            self.assertTrue(permitted['allow'])

    async def test_completed_identical_mutation_is_not_replayed_after_restart(self):
        await self.interrupted(complete=True)
        restored = WorkCoordinator(self.path)
        async with restored.lease('autonomy') as owner:
            result = await owner.checkpoint({'type':'tool_started','tool':'write_file',
                'args':{'path':'result.txt','content':'one'},'operation_id':'repeat'})
            self.assertFalse(result['allow'])
            self.assertNotIn('repeat', restored.store.data['active']['attempts'])

    async def test_explicit_stop_not_a_crash_and_only_bound_inputs_cancel(self):
        coordinator = WorkCoordinator(self.path)
        async with coordinator.lease('conversation') as owner:
            owner.bind_inputs([entry()])
            coordinator.receive_input(entry('independent pending', '1'))
            owner.mark_stopped()
        restored = WorkCoordinator(self.path)
        self.assertFalse(restored.recovery_pending)
        self.assertEqual(restored.store.data['history'][-1]['state'], 'stopped')
        self.assertEqual([e['content'] for e in restored.recovery_inputs()], ['independent pending'])

    async def test_final_coverage_not_partial_and_resumed_generation_can_finish(self):
        await self.interrupted(tool=False, partial=True, kind='conversation')
        coordinator = WorkCoordinator(self.path)
        async with coordinator.lease('conversation') as owner:
            owner.bind_inputs(coordinator.recovery_inputs())
            await owner.checkpoint({'type':'generation_started','turn_id':'turn-b'})
            await owner.checkpoint({'type':'segment_delivered','turn_id':'turn-b','segment_index':1,
                'input_revision':0,'final':True,'text':'remaining work done','audit':{'status':'PASS'}})
            await owner.checkpoint({'type':'generation_finished','turn_id':'turn-b'})
        self.assertEqual(coordinator.recovery_inputs(), [])
        self.assertFalse(coordinator.recovery_pending)
        self.assertEqual(coordinator.store.data['history'][-1]['generations']['turn-a']['state'], 'continued')

    async def test_conversation_attention_does_not_complete_recovered_autonomous_work(self):
        await self.interrupted(tool=False)
        coordinator = WorkCoordinator(self.path)
        async with coordinator.lease('conversation') as owner:
            self.assertEqual(owner.kind, 'autonomy')
            owner.record_phase('attention','answered human only')
        self.assertEqual(coordinator.store.data['active']['state'], 'paused')
        self.assertTrue(coordinator.recovery_pending)

    async def test_input_media_register_and_idempotency_are_preserved(self):
        coordinator = WorkCoordinator(self.path)
        value = entry('look at attachment')
        value['images'] = [{'dataUrl':'data:image/png;base64,fixture'}]
        key = coordinator.receive_input(value)
        value['content'] = 'caller mutation'
        restored = WorkCoordinator(self.path)
        accepted = restored.recovery_inputs()[0]
        self.assertEqual(accepted['content'], 'look at attachment')
        self.assertEqual(accepted['register'], 'voice_fast')
        self.assertEqual(accepted['images'][0]['dataUrl'], 'data:image/png;base64,fixture')
        self.assertEqual(restored.receive_input(accepted), key)
        self.assertEqual(len(restored.recovery_inputs()), 1)

    async def test_disk_failure_before_start_preserves_last_durable_state(self):
        coordinator = WorkCoordinator(self.path)
        async with coordinator.lease('conversation') as owner:
            before = self.path.read_bytes()
            with patch('nova.runtime.recovery.os.replace', side_effect=OSError('fixture full disk')):
                with self.assertRaises(RecoveryWriteError):
                    await owner.checkpoint({'type':'tool_started','tool':'write_file','args':{},'operation_id':'never'})
            self.assertEqual(self.path.read_bytes(), before)
            self.assertNotIn('never', coordinator.store.data['active']['attempts'])

    async def test_release_disk_failure_frees_ownership_and_stop_still_cancels(self):
        coordinator = WorkCoordinator(self.path)
        entered = asyncio.Event()
        async def run():
            async with coordinator.lease('conversation'):
                entered.set()
                await asyncio.Event().wait()
        task = asyncio.create_task(run())
        await entered.wait()
        owner = coordinator.active
        with patch('nova.runtime.recovery.os.replace', side_effect=OSError('full disk')):
            self.assertTrue(owner.request_stop())
            with self.assertRaises(RecoveryWriteError):
                await task
        self.assertIsNone(coordinator.active)
        self.assertTrue(owner.finished.is_set())
        self.assertTrue(coordinator._available.is_set())
        self.assertTrue(owner.stop_persistence_error)
        self.assertTrue(coordinator.snapshot()['persistence_error'])

    async def test_saved_final_publication_closes_only_conversation_recovery(self):
        for kind in ('conversation','autonomy'):
            path = self.path.with_name(kind+'.json')
            coordinator = WorkCoordinator(path)
            try:
                async with coordinator.lease(kind) as owner:
                    owner.bind_inputs([entry()])
                    await owner.checkpoint({'type':'generation_started','turn_id':'published'})
                    await owner.checkpoint({'type':'segment_prepared','turn_id':'published','segment_index':1,
                        'input_revision':0,'text':'durably in transcript','final':True,'audit':{'status':'PASS'}})
                    raise RuntimeError('crash after publication before acknowledgement')
            except RuntimeError: pass
            restored = WorkCoordinator(path)
            self.assertFalse(restored.confirm_publication('published',1,'different text'))
            self.assertTrue(restored.confirm_publication('published',1,'durably in transcript'))
            self.assertEqual(restored.recovery_inputs(), [])
            self.assertEqual(restored.recovery_pending, kind == 'autonomy')

    async def test_model_reconciliation_requires_real_later_read_receipts(self):
        await self.interrupted()
        coordinator = WorkCoordinator(self.path)
        async with coordinator.lease('autonomy') as owner:
            event = {'type':'reconcile_attempt','operation_id':'attempt-1','outcome':'verified_not_applied',
                     'evidence':'claimed absent','verification_operation_ids':['invented']}
            self.assertFalse((await owner.checkpoint(event))['allow'])
            await owner.checkpoint({'type':'tool_started','tool':'read_file','args':{'path':'result.txt'},'operation_id':'actual-read'})
            await owner.checkpoint({'type':'tool_completed','operation_id':'actual-read',
                'outcome':{'ok':True,'status':'completed','text':'target absent in disposable fixture'}})
            event['verification_operation_ids'] = ['actual-read']
            self.assertTrue((await owner.checkpoint(event))['allow'])
            self.assertFalse((await owner.checkpoint(event))['allow'])
            self.assertFalse(coordinator.recovery_blocked)

    async def test_unrelated_conversation_cannot_discard_original_recovery_barrier(self):
        await self.interrupted(complete=True, kind='conversation')
        coordinator = WorkCoordinator(self.path)
        new_input = {**entry('new independent request','2'), 'conversation_id':'other'}
        async with coordinator.lease('conversation') as owner:
            owner.bind_inputs([new_input])
            await owner.checkpoint({'type':'generation_started','turn_id':'other-turn'})
            await owner.checkpoint({'type':'segment_delivered','turn_id':'other-turn','segment_index':1,
                'input_revision':0,'final':True,'text':'new reply','audit':{'status':'PASS'}})
            await owner.checkpoint({'type':'generation_finished','turn_id':'other-turn'})
        self.assertTrue(coordinator.recovery_pending)
        original_key = next(row['input_key'] for row in coordinator.recovery_inputs() if row['content']=='original goal')
        async with coordinator.lease('conversation') as owner:
            self.assertTrue(owner.recovered)
            owner.bind_inputs([original_key])
            result = await owner.checkpoint({'type':'tool_started','tool':'write_file',
                'args':{'path':'result.txt','content':'one'},'operation_id':'repeat-old'})
            self.assertFalse(result['allow'])

    async def test_invalid_checkpoint_fails_without_reset(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text('{broken', encoding='utf-8')
        with self.assertRaises(RecoveryWriteError): WorkCoordinator(self.path)
        self.assertEqual(self.path.read_text(encoding='utf-8'), '{broken')


# Real stream_response/ModelClient integration, isolated with established provider/tool fakes.
import test_conversation as fixture
from test_witness_delivery import nova, call, Transcript
from nova.runtime.conversation import ActiveTurn
from nova.runtime.model.model_calls import ModelClient
from nova.runtime.operations import run_in_worker as REAL_WORKER


class RecoveryBodyTests(unittest.IsolatedAsyncioTestCase):
    worker = fixture.ContinuationTests.worker
    execute = fixture.ContinuationTests.execute
    verify = fixture.ContinuationTests.verify
    fetch = fixture.ContinuationTests.fetch
    run_body = fixture.ContinuationTests.run_body
    collect_audit = fixture.ContinuationTests.collect_audit

    def setUp(self):
        fixture.ContinuationTests.setUp(self)
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)/'body/logs/runtime/active_work.json'



    async def test_budget_expires_during_real_tool_dispatch_at_its_receipt(self):
        from nova.runtime import operations
        self.generations = [call('journal_note', text='fixture only'),
                            call('journal_note', text='never runs')]
        coordinator = WorkCoordinator(self.path)
        async def delayed(fn, *args, **kwargs):
            await asyncio.sleep(0.12)
            return fn(*args, **kwargs)
        with patch.object(operations, 'run_in_worker', side_effect=delayed):
            with self.assertRaises(TimeoutError):
                async with coordinator.lease("autonomy") as owner:
                    async with asyncio.timeout(0.065) as owner.timeout:
                        await self.run_body(ActiveTurn(turn_id='budget-on-return'))
        self.assertFalse(WorkCoordinator(self.path).recovery_blocked)
        saved = WorkCoordinator(self.path).store.resumable()["attempts"]
        self.assertEqual([a["state"] for a in saved.values()], ["completed"])
        self.assertEqual(len(self.main_calls), 1)
        self.assertEqual(len(self.tools), 1)
        self.assertEqual(self.done, [])

    async def _stop_after_dispatch(self, status, *, stall=False, wrong_id=False):
        """Race a real executor thread against cancellation, before the async caller resumes."""
        from nova.runtime import operations
        from nova.acting.tool_results import ToolResult
        import threading
        self.generations = [call('journal_note', text='fixture only')]
        coordinator = WorkCoordinator(self.path)
        loop = asyncio.get_running_loop()
        release, returned, stopped = threading.Event(), threading.Event(), threading.Event()
        def stop():
            task.cancel()
            stopped.set()
        def dispatched(tool, args, *, operation_id):
            self.tools.append((tool, args, operation_id))
            receipt = ToolResult('isolated receipt', status=status,
                                 operation_id='other' if wrong_id else operation_id)
            loop.call_soon_threadsafe(stop)
            try:
                stopped.wait(2)  # a quick worker could return before the caller waits; then no stop is raced
                if stall:
                    release.wait(3)
                return receipt
            finally:
                returned.set()
        self.router.execute_tool = dispatched
        async def run():
            async with coordinator.lease('autonomy'):
                await self.run_body(ActiveTurn(turn_id='stop-on-return'))
        try:
            with patch.object(operations, 'run_in_worker', REAL_WORKER):
                task = asyncio.create_task(run())
                with self.assertRaises(asyncio.CancelledError):
                    await asyncio.wait_for(task, timeout=2)
                if stall:
                    self.assertFalse(returned.is_set())
        finally:
            release.set()
            await asyncio.to_thread(returned.wait, 2)
        self.assertTrue(task.cancelled())
        self.assertEqual(len(self.tools), 1)
        self.assertEqual(self.done, [])
        self.assertEqual(len(self.main_calls), 1)
        recovered = WorkCoordinator(self.path)
        active = recovered.store.resumable()
        self.assertIsNotNone(active)
        attempt = active['attempts'][self.tools[0][2]]
        return recovered, attempt

    async def test_cancel_keeps_confirmed_receipt_and_restart_does_not_repeat(self):
        recovered, attempt = await self._stop_after_dispatch('succeeded')
        self.assertEqual(attempt['state'], 'completed')
        self.assertFalse(recovered.recovery_blocked)
        async with recovered.lease('autonomy') as owner:
            repeat = await owner.checkpoint(dict(type='tool_started', tool='journal_note',
                args=self.tools[0][1], operation_id='another', turn_id='next'))
            self.assertFalse(repeat['allow'])

    async def test_cancel_without_timely_return_keeps_recovery_hold(self):
        recovered, attempt = await self._stop_after_dispatch('succeeded', stall=True)
        self.assertTrue(recovered.recovery_blocked)
        self.assertEqual(attempt['state'], 'uncertain')

    async def test_cancel_ambiguous_outcome_keeps_recovery_hold(self):
        recovered, attempt = await self._stop_after_dispatch('unknown')
        self.assertTrue(recovered.recovery_blocked)
        self.assertEqual(attempt['state'], 'uncertain')

    async def test_cancel_different_operation_cannot_confirm_completion(self):
        recovered, attempt = await self._stop_after_dispatch('succeeded', wrong_id=True)
        self.assertTrue(recovered.recovery_blocked)
        self.assertEqual(attempt['state'], 'uncertain')

    async def test_actual_body_dispatch_has_durable_start_before_call_and_final_receipts(self):
        self.generations = [call('write_file',path='fixture.txt',content='test'),
                            'The fixture operation returned a recorded result; this is the completed reply.']
        self.verdicts = ['PASS']
        coordinator = WorkCoordinator(self.path)
        real_execute = self.execute
        def execute(tool,args,**kwargs):
            disk = json.loads(self.path.read_text(encoding='utf-8'))
            self.assertEqual(disk['active']['attempts'][kwargs['operation_id']]['state'], 'started')
            return real_execute(tool,args,**kwargs)
        self.router.execute_tool = execute
        async with coordinator.lease('conversation') as owner:
            owner.bind_inputs([entry()])
            await self.run_body(ActiveTurn(turn_id='actual-turn'))
        saved = coordinator.store.data['history'][-1]
        self.assertEqual(len(self.tools), 1)
        self.assertEqual(next(iter(saved['attempts'].values()))['state'], 'completed')
        self.assertEqual(saved['segments']['actual-turn:1']['state'], 'delivered')
        self.assertEqual(coordinator.recovery_inputs(), [])

    async def test_job_that_ends_on_done_is_not_left_interrupted(self):
        # Every spoken segment was progress; without a closing record recovery held the next job's tools.
        from nova.thinking.work_followthrough import ASK
        self.generations = [call('write_file',path='fixture.txt',content='test'),
                            'The fixture operation returned a recorded result; this is the completed reply.', 'DONE']
        self.verdicts = ['PASS']
        coordinator = WorkCoordinator(self.path)
        segments = []
        async def segment(text, metadata): segments.append(text)
        async with coordinator.lease('conversation') as owner:
            owner.bind_inputs([entry()])
            await self.run_body(ActiveTurn(turn_id='done-turn'), on_segment=segment)
        self.assertIn(ASK, fixture.text_of(self.main_calls[-1]))
        self.assertEqual(len(segments), 1)
        self.assertFalse(coordinator.recovery_pending)
        self.assertEqual(coordinator.recovery_inputs(), [])
        self.assertEqual(coordinator.store.data['history'][-1]['state'], 'completed')

    async def test_actual_body_disk_failure_does_not_execute_side_effect(self):
        self.generations = [call('write_file',path='fixture.txt',content='test')]
        coordinator = WorkCoordinator(self.path)
        async with coordinator.lease('conversation') as owner:
            original = owner.checkpoint
            async def checkpoint(event):
                if event['type'] == 'tool_started':
                    raise RecoveryWriteError('fixture disk failure')
                return await original(event)
            owner.checkpoint = checkpoint
            async def noop(*args): pass
            client = ModelClient(); client.register({'Nova':nova})
            await client.generate('Nova', Transcript(), on_token=noop,on_done=noop,
                on_error=lambda msg: self._error(msg))
        self.assertEqual(self.tools, [])
        self.assertTrue(self.errors)
        self.assertTrue(coordinator.recovery_pending)

    async def test_refused_reconciliation_reaches_audit_without_becoming_an_action(self):
        coordinator = WorkCoordinator(self.path)
        self.generations = [
            call("reconcile_attempt", operation_id="nonexistent", outcome="verified_completed",
                 evidence="An unsupported claim", verification_operation_ids=["missing"]),
            "The recovery request was refused. No result was confirmed."]
        self.verdicts = ["PASS"]
        async with coordinator.lease("conversation") as owner:
            owner.bind_inputs([entry()])
            await self.run_body(ActiveTurn(turn_id="refused-control"))
        self.assertEqual(self.tools, [])
        audit = fixture.text_of(self.audit_calls[-1][0])
        self.assertIn("reconcile_attempt(", audit)
        self.assertIn('"allow": false', audit)
        self.assertIn("Reconciliation requires a known attempt", audit)
        self.assertNotIn("Reconciliation recorded", audit)

    async def test_actual_reconcile_control_uses_read_receipt_then_allows_verified_retry(self):
        from nova.acting.tool_results import ToolResult
        coordinator = WorkCoordinator(self.path)
        try:
            async with coordinator.lease('conversation') as owner:
                owner.bind_inputs([entry()])
                await owner.checkpoint({'type':'tool_started','tool':'write_file','args':{'path':'result.txt'},'operation_id':'old'})
                raise RuntimeError('crash')
        except RuntimeError: pass
        restored = WorkCoordinator(self.path)
        self.generations = [call('read_file',path='result.txt'), call('write_file',path='result.txt'),
            'The inspected fixture allowed a deliberate retry; the completed result is retained.']
        self.results = [ToolResult('Verified fixture target absent',status='succeeded'),ToolResult('Fixture target written',status='succeeded')]
        self.verdicts = ['PASS']
        base_fetch = self.fetch
        reconciled = False
        resolved_snapshots = []
        async def provider(messages, on_token, **kwargs):
            nonlocal reconciled
            if self.tools and not reconciled and not kwargs.get('preserve_messages'):
                reconciled = True
                return call('reconcile_attempt',operation_id='old',outcome='verified_not_applied',
                    evidence='The later read established the fixture target is absent.',verification_operation_ids=[self.tools[0][2]])
            if reconciled and not kwargs.get("preserve_messages"):
                resolved_snapshots.append(json.loads(messages[-1]["content"].splitlines()[1]).get("resolved_attempts"))
            return await base_fetch(messages,on_token,**kwargs)
        with patch.object(nova,'_fetch_llama_streaming',side_effect=provider):
            async with restored.lease('conversation') as owner:
                owner.bind_inputs(restored.recovery_inputs())
                await self.run_body(ActiveTurn(turn_id='reconciled'))
        self.assertTrue(resolved_snapshots)
        audit = str(self.audit_calls[-1][0])
        self.assertIn("reconcile_attempt(", audit)
        self.assertIn("Reconciliation recorded", audit)
        self.assertIn(self.tools[0][2], audit)
        for snapshot in resolved_snapshots:
            self.assertEqual(snapshot, {"old":"verified_not_applied"})
        self.assertEqual([tool[0] for tool in self.tools], ['read_file','write_file'])
        self.assertFalse(restored.recovery_pending)
        saved=restored.store.data['history'][-1]
        self.assertEqual(saved['attempts']['old']['state'],'verified_not_applied')
        self.assertEqual(saved['attempts']['old']['reconciliation']['verification_operation_ids'],[self.tools[0][2]])

    async def _error(self, message): self.errors.append(message)

    async def test_actual_body_recovery_hold_blocks_uncertain_replay(self):
        coordinator = WorkCoordinator(self.path)
        try:
            async with coordinator.lease('conversation') as owner:
                owner.bind_inputs([entry()])
                await owner.checkpoint({'type':'tool_started','tool':'write_file',
                    'args':{'path':'fixture.txt','content':'test'},'operation_id':'old'})
                raise RuntimeError('crash')
        except RuntimeError: pass
        restored = WorkCoordinator(self.path)
        self.generations = [call('write_file',path='fixture.txt',content='test'),
            'The previous file change has an uncertain outcome. I retained the goal and will inspect it before retrying.']
        self.verdicts = ['PASS']
        async with restored.lease('conversation') as owner:
            owner.bind_inputs(restored.recovery_inputs())
            await self.run_body(ActiveTurn(turn_id='resumed-turn'))
        self.assertEqual(self.tools, [])
        self.assertIn('System Recovery Hold', str(self.main_calls[-1]))
        self.assertTrue(restored.recovery_blocked)


class RelocationAcceptanceTests(unittest.TestCase):
    def test_fresh_process_recovers_relocated_synthetic_body_with_old_tree_unavailable(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            old_workspace = root/'old-workspace'
            original = old_workspace/'nova_body'
            original.mkdir(parents=True)
            for package in ('nova','nova_runtime','nova_cortex','nova_voice','nova_senses'):
                for source in (BODY/package).rglob('*.py'):
                    if '__pycache__' in source.parts: continue
                    target = original/source.relative_to(BODY)
                    target.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(source,target)
            shutil.copyfile(BODY/'nova_paths.py',original/'nova_paths.py')
            fixtures = {
                'SELF/core/00_fixture.md':'<!-- @nova: Synthetic identity used only in relocation tests. -->\nSYNTHETIC_IDENTITY',
                'memory/STATUS.md':'<!-- @nova: Synthetic remembered fact used only in relocation tests. -->\nSYNTHETIC_MEMORY',
                'dependencies.json':json.dumps({'@nova':'Declare synthetic relocation dependencies honestly',
                    'model':{'required':True,'bundled':False,'provider':'external llama.cpp-compatible endpoint'},
                    'test_transport':'injected receipt fixture; no live weights or inference'}),
            }
            for name,value in fixtures.items():
                target=original/name; target.parent.mkdir(parents=True,exist_ok=True); target.write_text(value,encoding='utf-8')
            script=root/'probe.py'; shutil.copyfile(BODY/'tests/recovery_relocation_probe.py',script)
            forbidden_repo=str(BODY.parents[1])
            env=dict(os.environ, PYTHONPATH='', PYTHONDONTWRITEBYTECODE='1')
            crash=subprocess.run([sys.executable,'-B',str(script),'crash',str(original),json.dumps([forbidden_repo])],
                cwd=original,env=env,text=True,capture_output=True,timeout=30)
            self.assertEqual(crash.returncode,23,crash.stdout+crash.stderr)
            relocated=root/'new-machine'/'NovaPortable'
            relocated.parent.mkdir()
            self.assertTrue(original.resolve().is_relative_to(root) and relocated.resolve().is_relative_to(root))
            os.replace(original,relocated)
            old_workspace.rmdir()  # Checked disposable parent; no original body remains available.
            resumed=subprocess.run([sys.executable,'-B',str(script),'resume',str(relocated),
                json.dumps([forbidden_repo,str(old_workspace)])],cwd=relocated,env=env,text=True,capture_output=True,timeout=40)
            self.assertEqual(resumed.returncode,0,resumed.stdout+resumed.stderr)
            receipt=json.loads(resumed.stdout.splitlines()[-1])
            self.assertTrue(receipt['ok'])
            self.assertTrue(receipt['uncertain_action_not_replayed'])
            self.assertTrue(receipt['headless_human_then_original_task'])
            output=os.environ.get('NOVA_RECOVERY_RECEIPT')
            if output:
                import hashlib
                receipt={'@nova':'Disposable hard-crash and relocated-body acceptance receipt', **receipt,
                    'source_sha256':{name:hashlib.sha256((BODY/name).read_bytes()).hexdigest() for name in
                        ['nova/runtime/runtime.py','nova/runtime/work_owner.py','nova/runtime/recovery.py',
                         'nova/runtime/conversation_store.py','nova/runtime/model/model_calls.py','nova/thinking/reply_loop.py']}}
                destination=Path(output); destination.parent.mkdir(parents=True,exist_ok=True)
                temporary=destination.with_name(destination.name+'.tmp')
                temporary.write_text(json.dumps(receipt,indent=2),encoding='utf-8'); os.replace(temporary,destination)


if __name__ == '__main__': unittest.main()
