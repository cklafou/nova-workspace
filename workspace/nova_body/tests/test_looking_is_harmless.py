# Last updated: 2026-12-28 22:35:19
# @nova: Looking something up reports what happened and never holds Nova's next action.
"""The first web lookup she ever made (2026-12-28) came back "unknown" and would have frozen her next turn."""
import ast
import asyncio
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from nova.acting import tool_router
from nova.acting.tool_results import ToolResult
from nova.runtime.recovery import READ_ONLY_TOOLS
from nova.runtime.work_owner import WorkCoordinator

LOOKS = {'read_file', 'list_dir', 'list_tools', 'search_web', 'read_web', 'memory_search', 'look_at', 'my_art', 'my_shelf',
         'what_can_i_paint_with'}


def names_answered_by_the_router():
    """{function: every tool name that reaches it}, read from the dispatcher itself."""
    tree, found = ast.parse(Path(tool_router.__file__).read_text(encoding='utf-8')), {}
    for node in ast.walk(tree):
        if not (isinstance(node, ast.If) and isinstance(node.test, ast.Compare) and isinstance(node.test.left, ast.Name)
                and node.test.left.id == 'tool_name' and isinstance(node.test.ops[0], (ast.Eq, ast.In))
                and len(node.body) == 1 and isinstance(node.body[0], ast.Return) and isinstance(node.body[0].value, ast.Call)):
            continue
        target = node.body[0].value.func
        if isinstance(target, ast.Name) and target.id in LOOKS:
            named = ast.literal_eval(node.test.comparators[0])
            found.setdefault(target.id, set()).update([named] if isinstance(named, str) else named)
    return found


class LookingIsHarmless(unittest.TestCase):
    def test_every_name_for_looking_is_known_to_recovery(self):
        names = names_answered_by_the_router()
        self.assertEqual(set(names), LOOKS)
        self.assertEqual({name for group in names.values() for name in group} - READ_ONLY_TOOLS, set())

    def test_results_say_whether_they_worked(self):
        from nova.creating import curio
        from nova.senses import sight, web
        hit = {'ok': True, 'detail': '1 result', 'results': [{'title': 'T', 'url': 'https://example.org', 'snippet': 's'}]}
        cases = (
            (web, 'search_web', hit, 'search_web', {'query': 'x'}, True),
            (web, 'search_web', {'ok': False, 'detail': 'blocked', 'results': []}, 'search_web', {'query': 'x'}, False),
            (web, 'read_web', {'ok': True, 'text': 'page'}, 'read_web', {'url': 'https://example.org'}, True),
            (web, 'read_web', {'ok': False, 'detail': '403', 'text': ''}, 'read_web', {'url': 'https://example.org'}, False),
            (sight, 'look', {'ok': True, 'saw': 'a boat'}, 'look_at', {'image': 'a.png'}, True),
            (sight, 'look', {'ok': False, 'detail': 'no such picture'}, 'look_at', {'image': 'a.png'}, False),
            (curio, 'surprise', {'ok': True, 'detail': 'fun', 'body': 'fact'}, 'surprise_me', {}, True),
            (curio, 'keep', {'ok': False, 'detail': 'nothing yet'}, 'keep_curio', {}, False),
            (curio, 'shelf', {'ok': True, 'count': 0, 'items': [], 'detail': 'empty'}, 'my_shelf', {}, True))
        for module, function, answer, tool, args, ok in cases:
            with patch.object(module, function, return_value=answer):
                result = tool_router._execute_tool_inner(tool, args)
            self.assertIsInstance(result, ToolResult, tool)
            self.assertIs(result.ok, ok, f'{tool}: {result}')

    def test_a_lookup_that_failed_or_was_cut_off_does_not_hold_her_next_action(self):
        async def run(path):
            coordinator = WorkCoordinator(path)
            async with coordinator.lease('conversation') as owner:
                for name, outcome in (('search_web', {'status': 'unknown', 'ok': None}), ('read_web', {'status': 'failed', 'ok': False}),
                                      ('look_at', None)):
                    await owner.checkpoint({'type': 'tool_started', 'tool': name, 'args': {}, 'operation_id': name})
                    if outcome:
                        await owner.checkpoint({'type': 'tool_completed', 'operation_id': name, 'outcome': outcome})
                owner.mark_interrupted('synthetic stop')
            return WorkCoordinator(path).recovery_blocked
        with tempfile.TemporaryDirectory() as folder:
            self.assertFalse(asyncio.run(run(Path(folder) / 'logs/runtime/active_work.json')))


if __name__ == '__main__':
    unittest.main()
