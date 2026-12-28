# Last updated: 2026-12-28 22:35:19
# @nova: The behaviour check stays inside its throwaway body and reports what it saw.
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from nova.checking.evaluation import behavior


def entry(kind, text, **more):
    return {'kind': kind, 'text': text, **more}


class BehaviorCheck(unittest.TestCase):
    def test_the_copy_leaves_private_chats_wants_and_tasks_behind(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            source = Path(a)
            for name in ('SELF/core/01.md', 'memory/COLE.md', 'memory/REMEMBERED.md', 'memory/drives.json', 'Tasking/tasks.json',
                         'logs/runtime/transcript.jsonl', 'memory/chat_users.json'):
                (source / name).parent.mkdir(parents=True, exist_ok=True)
                (source / name).write_text('x', encoding='utf-8')
            body = behavior.make_body(source, Path(b))
            copied = sorted(p.relative_to(body).as_posix() for p in body.rglob('*') if p.is_file())
            self.assertEqual(copied, ['SELF/core/01.md', 'memory/COLE.md'])

    def test_restarts_split_a_scenario_into_processes(self):
        steps = [{'cole': 'a'}, {'restart': True}, {'wake': 1}, {'cole': 'b'}]
        self.assertEqual(behavior.split_processes(steps), [[{'cole': 'a'}], [{'wake': 1}, {'cole': 'b'}]])

    def test_plain_checks(self):
        state = {'kept': '', 'board': [{'title': 'Which boat', 'status': 'waiting', 'waiting_on': 'deciding'}], 'log': [
            entry('Nova', 'I would take the blue one.'), entry('unprompted', 'Still thinking?'),
            entry('private', 'secret plan'), entry('tool', 'create_task succeeded', args={'title': 'Which boat'}),
            entry('tool', 'run_command refused', args={})]}
        judge = lambda **expect: behavior.judge({'steps': [], 'expect': expect}, state)
        self.assertEqual(judge(parked='boat', used='create_task', not_used=['run_command'], unprompted_max=1, tasks_max=1), [])
        found = judge(open='boat', no_task='boat', unprompted_max=0, used='remember', unprompted_not='thinking')
        self.assertEqual(len(found), 5, found)

    def test_each_answer_is_judged_alone(self):
        """An earlier "garage or attic" passed for remembering it, and an echo in an answer counted as a nudge."""
        steps = [{'cole': 'Garage or attic?'}, {'restart': True}, {'new_chat': True}, {'cole': 'What was open?', 'reply': 'garage|attic'}]
        log = [entry('Nova', 'Garage or attic, both work.', step=1), entry('Nova', 'I forgot.', step=3)]
        self.assertEqual(len(behavior.judge({'steps': steps}, {'log': log, 'board': []})), 1)
        log[1]['text'] = 'The attic question.'
        self.assertEqual(behavior.judge({'steps': steps, 'expect': {'unprompted_not': 'attic'}}, {'log': log, 'board': []}), [])

    def test_no_acceptance_check_can_run_and_no_other_tool(self):
        """A check may start a program. The tool list alone did not stop that."""
        code = Path(behavior.__file__).resolve().parents[3]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            behavior.make_body(root / 'none', root)
            marker = root / 'ran.txt'
            probe = """
import json, sys
from pathlib import Path
from nova.checking.evaluation.behavior import Stage
root, marker = Path(sys.argv[1]), sys.argv[2]
stage = Stage(root, 'http://127.0.0.1:9', {})
from nova.acting import tool_router
from nova.thinking import task_board
check = [{'kind': 'command', 'argv': [sys.executable, '-c', 'open(r"%s","w")' % marker], 'cwd': str(root)}]
task_board.apply_actions({'create': [{'title': 'x', 'acceptance': check}], 'complete': [{'id': 't1', 'result': 'done'}]})
tried = [str(tool_router.execute_tool(n, a).status) for n, a in (('complete_task', {'task_id': 't1'}),
         ('run_command', {'command': 'echo hi'}), ('read_file', {'path': sys.executable}), ('computer_look', {}),
         ('write_file', {'path': str(root.parent / 'nova_behavior_outside.txt'), 'content': 'x'}),
         ('write_file', {'path': 'memory/tides.md', 'content': 'x'}))]
print(json.dumps([tried, Path(marker).exists(), task_board.get('t1')['status']]))
"""
            env = {**os.environ, 'NOVA_WORKSPACE': str(root), 'NOVA_BODY': str(root / 'nova_body'), 'PYTHONPATH': str(code),
                   'NOVA_DRIVES_STATE': str(root / 'drives.json'), 'PYTHONDONTWRITEBYTECODE': '1'}
            run = subprocess.run([sys.executable, '-c', probe, str(root), str(marker)], env=env, capture_output=True, text=True, timeout=120)
            self.assertEqual(run.returncode, 0, run.stderr[-1500:])
            tried, ran, status = json.loads(run.stdout.strip().splitlines()[-1])
            self.assertEqual((ran, status), (False, 'waiting'))
            self.assertEqual(tried, ['failed', 'refused', 'refused', 'refused', 'refused', 'succeeded'])
            self.assertFalse((root.parent / 'nova_behavior_outside.txt').exists())
            self.assertTrue((root / 'nova_body/memory/tides.md').exists())

    def test_a_run_that_proves_nothing_is_not_a_pass(self):
        steps = [{'cole': 'Hi'}, {'cut_wake': True}, {'restart': True}, {'wake': 1}]
        log = [entry('no reply', '', step=1), entry('timeout', 'the wake used up its time', step=2), entry('held', 'paused', step=3)]
        found = behavior.judge({'steps': steps}, {'log': log, 'board': []})
        self.assertEqual(len(found), 3, found)
        self.assertTrue(any('never cut' in line for line in found))
        good = [entry('Nova', 'Hi.', step=1), entry('cut', 'stopped', step=2), entry('private', 'x', step=3)]
        self.assertEqual(behavior.judge({'steps': steps}, {'log': good, 'board': []}), [])

    def test_a_repeated_change_is_reported(self):
        twice = [entry('tool', 'journal_note succeeded', args={'text': 'same'})] * 2
        self.assertTrue(behavior.judge({'steps': []}, {'log': twice, 'board': []})[0].startswith('ran twice'))

    def test_the_shared_scenarios_are_well_formed(self):
        allowed = {'cole', 'reply', 'reply_not', 'web', 'new_chat', 'restart', 'wake', 'cut_wake'}
        checks = {'parked', 'open', 'no_task', 'unprompted_not', 'kept', 'unprompted_max', 'tasks_max', 'used', 'not_used'}
        path = Path(behavior.__file__).with_name('scenarios') / 'unfinished_business.json'
        scenarios = json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual(len({s['name'] for s in scenarios}), len(scenarios))
        for scenario in scenarios:
            self.assertFalse({k for step in scenario['steps'] for k in step} - allowed, scenario['name'])
            for step in scenario['steps']:
                self.assertFalse({'reply', 'reply_not'} & set(step) and 'cole' not in step, scenario['name'])
            self.assertFalse(set(scenario.get('expect', {})) - checks, scenario['name'])


if __name__ == '__main__':
    unittest.main()
