# Last updated: 2026-12-29 04:37:17
# @nova: Test the installed Git safety rules and backup scope with invented files in an isolated repository.
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "workspace"))
from general_tools.upkeep.privacy_guard import protected_path
from general_tools.upkeep.nova_sync import backup

PRIVATE = (
    "logs/llama/test.jsonl", "workspace/nova_body/memory/profile.md",
    "workspace/nova_body/memory/archive/note.txt", "workspace/nova_body/memory/reports/PASSOVER_1.md",
    "workspace/nova_body/memory/reports/JOURNAL_AUDIT_test.md", "workspace/nova_body/Tasking/tasks",
    "workspace/nova_body/Nova_Created/Cole_journal/note.json", "workspace/nova_body/nova_witness/golden_seed.jsonl",
    *("workspace/nova_body/nova_witness/" + folder + "/test.jsonl"
      for folder in ("cases", "controls", "dev", "reports", "holdout")),
)
PUBLIC = ("workspace/nova_body/memory/Design_Principles.md", "workspace/nova_body/memory/reports/engineering.md",
          "workspace/nova_body/nova/memory/goals.py", "workspace/nova_body/nova_witness/replay.py")


class PrivacyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "core.hooksPath", ".git/hooks")
        for name in (".gitignore", "workspace/.gitignore", "workspace/general_tools/upkeep/privacy_guard.py"):
            self.put(name, (ROOT / name).read_bytes())
        for source in ("maps/architecture_map/hooks/pre-commit", "upkeep/nova_sync/hooks/pre-push"):
            dest = self.repo / ".git/hooks" / Path(source).name
            dest.write_bytes((ROOT / "workspace/general_tools" / source).read_bytes().replace(b"\r\n", b"\n"))
            dest.chmod(0o755)

    def git(self, *args, ok=True, data=None):
        result = subprocess.run(["git", *args], cwd=self.repo, input=data, text=True, capture_output=True,
                                env=dict(os.environ, NOVA_SKIP_ORIENT="1"))
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result.stdout.strip() if ok else result.stderr

    def put(self, name, data=b"fixture"):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def test_ignore_and_guard_parity(self):
        for name in PRIVATE + PUBLIC:
            self.put(name)
            self.assertEqual(protected_path(name), name in PRIVATE)
        self.git("add", ".")
        names = self.git("ls-files").splitlines()
        self.assertTrue(set(PUBLIC) <= set(names))
        self.assertFalse(set(PRIVATE) & set(names))
        self.assertTrue(protected_path("WORKSPACE/NOVA_BODY/TASKING/tasks"))
        self.git("add", "-f", PRIVATE[0])
        self.assertIn("[privacy]", self.git("commit", "-qm", "blocked", ok=False))

    def test_deletion_allowed_but_hidden_intermediate_addition_is_blocked(self):
        name = PRIVATE[1]
        self.put(name)
        self.git("add", "-f", name)
        self.git("-c", "core.hooksPath=disabled", "commit", "-qm", "old public copy")
        base = self.git("rev-parse", "HEAD")
        self.git("rm", "--cached", name)
        self.git("add", ".")
        self.git("commit", "-qm", "remove from index")
        clean = self.git("rev-parse", "HEAD")
        self.assertTrue((self.repo / name).exists())
        def check(ok):
            return self.git("hook", "run", "--to-stdin=" + str(self.repo / "input"), "pre-push", ok=ok)
        self.put("input", f"refs/heads/main {clean} refs/heads/main {base}\n".encode())
        check(True)
        self.put(name, b"new")
        self.git("add", "-f", name)
        self.git("-c", "core.hooksPath=disabled", "commit", "-qm", "accidental add")
        self.git("rm", "--cached", name)
        self.git("commit", "-qm", "removed again")
        tip = self.git("rev-parse", "HEAD")
        self.put("input", f"refs/heads/main {tip} refs/heads/main {clean}\n".encode())
        self.assertIn("[privacy]", check(False))

    def test_failed_backup_keeps_previous_archive(self):
        destination = self.repo / "session.zip"
        destination.write_bytes(b"unchanged")
        with self.assertRaises(OSError):
            with backup._write_archive(destination) as archive:
                archive.writestr("file", "partial")
                raise OSError("simulated disk error")
        self.assertEqual(destination.read_bytes(), b"unchanged")
        self.assertEqual(list(self.repo.glob("*.tmp")), [])

    def test_session_snapshot_preserves_tasking_and_memory_without_credentials(self):
        for name in PRIVATE + PUBLIC:
            self.put(name)
        for name in ("nova_users.json", ".auth_token", "runtime_work.sqlite3", "service_secret.json"):
            self.put("workspace/nova_body/memory/" + name)
        self.put("workspace/nova_body/Tasking/tasks.json")
        self.put("workspace/nova_body/nova_witness/dev/image.png")
        out = self.repo / "backups"
        with patch.multiple(backup, WORKSPACE_DIR=self.repo / "workspace",
                            SESSION_BACKUP_DIR=out, WEEKLY_BACKUP_DIR=out):
            self.assertTrue(backup.session_snapshot())
            self.assertTrue(backup.weekly_backup(force=True))
        with zipfile.ZipFile(next(out.glob("*session.zip"))) as z:
            self.assertIn("nova_body/Tasking/tasks", z.namelist())
            self.assertIn("nova_body/Tasking/tasks.json", z.namelist())
            self.assertIn("nova_body/memory/archive/note.txt", z.namelist())
            self.assertFalse(any("secret" in k or "nova_users" in k or ".auth" in k or "sqlite" in k
                                 for k in z.namelist()))
        with zipfile.ZipFile(next(out.glob("*weekly.zip"))) as z:
            self.assertIn("nova_body/Tasking/tasks", z.namelist())
            self.assertIn("nova_body/nova_witness/dev/image.png", z.namelist())
