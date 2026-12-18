# Last updated: 2026-10-06 03:19:20
# @nova: Guards the watcher and git rules that keep agent transport, task copies, avatar files and the work queue out of autosave.
"""Exclusion rules shared by the sync watcher and workspace/.gitignore (2026-10-03)."""
_NOVA_WORKSPACE_ROOT = next((_p for _p in __import__("pathlib").Path(__file__).resolve().parents if (_p / "nova_body" / "nova_paths.py").is_file()), __import__("pathlib").Path(__file__).resolve().parents[4])
__import__("sys").path.append(str(_NOVA_WORKSPACE_ROOT)) if str(_NOVA_WORKSPACE_ROOT) not in __import__("sys").path else None
from pathlib import Path
import sys
import unittest

ROOT = _NOVA_WORKSPACE_ROOT  # workspace/
sys.path.insert(0, str(ROOT / 'general_tools'))


class Exclusions(unittest.TestCase):
    def test_watcher_skips_private_temp_areas(self):
        from general_tools.upkeep.nova_sync import watcher
        for sub in ('Temp/collaboration', 'Temp/task-workspaces'):
            self.assertIn(sub, watcher.EXCLUDE_SUBPATHS)

    def test_gitignore_excludes_temp_avatar_and_work_queue(self):
        rules = (ROOT / '.gitignore').read_text(encoding='utf-8').splitlines()
        for rule in ('**/Temp/', 'nova_body/SELF/Avatar/', 'nova_body/memory/runtime_work.sqlite3*'):
            self.assertIn(rule, rules)


if __name__ == '__main__':
    unittest.main()
