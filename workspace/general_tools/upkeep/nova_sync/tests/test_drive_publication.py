# @nova: Verify scoped Drive uploads, single-writer coordination and recovery without contacting Google.
import hashlib
from pathlib import Path
import runpy
import sys
import threading
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from general_tools.upkeep.nova_sync import drive, watcher


class PublicationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.gallery = self.root / drive.GALLERY
        for name, value in (("WORKSPACE_DIR", self.root), ("ROOT_CONFIG", self.root / "root.json")):
            override = patch.object(drive, name, value)
            override.start()
            self.addCleanup(override.stop)
        self.service = Mock()
        self.api = self.service.files.return_value
        self.api.get.return_value.execute.return_value = {
            "mimeType": drive.FOLDER, "capabilities": {"canAddChildren": True}}
        self.api.list.return_value.execute.return_value = {"files": []}

    def make(self, rel):
        path = self.gallery / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"sample")
        return path

    def test_gallery_scope_and_retry_after_changed_files(self):
        expected = [self.make(rel) for rel in ("Listen.html", "README.md", "collection.json", "callbacks.json",
                    "auditions50.json", "Play all 50.mp4", "Contenders.mp4", "Auditions 50.mp4",
                    "New/a.wav", "Earlier/b.wav", "Earlier/Drafts/c.wav",
                    "Earlier/Callbacks/Auditions 50/d.wav")]
        for rel in ("other.mp4", "Earlier/Play all 50.mp4", "New/Contenders.mp4", "New/other.mp4",
                    "Earlier/Callbacks/Auditions 50/Auditions 50.mp4", "Earlier/auditions50.json",
                    "private.json", "Earlier/callbacks.json", "raw.wav", "New/.draft.wav",
                    "New/private.json", "Earlier/Temp/a.wav", "Other/a.wav"):
            self.make(rel)
        with (
            patch.object(drive, "_connect", return_value=self.service),
            patch.object(drive, "_project_paths", side_effect=AssertionError("No project pass")),
            patch.object(drive.DriveFolder, "publish", return_value=True) as publish,
        ):
            self.assertTrue(watcher.watch_drive(gallery_only=True, root_id="project", once=True))
            self.assertEqual(drive._root_id(None), "project")
            self.assertEqual({call.args[0] for call in publish.call_args_list},
                             {Path("workspace") / p.relative_to(self.root) for p in expected})
            self.assertEqual(publish.call_args_list[-1].args[2], "audio/wav")
            self.assertEqual([c.args[2] for c in publish.call_args_list if c.args[0].suffix == ".mp4"],
                             ["video/mp4"] * 3)
            self.assertEqual([c.args[2] for c in publish.call_args_list if c.args[0].suffix == ".json"],
                             ["application/json"] * 3)
            self.make("New/later.wav")
            publish.side_effect = IOError("temporary")
            self.assertFalse(watcher.watch_drive(gallery_only=True, once=True))
            publish.side_effect = None
            publish.reset_mock()
            self.assertTrue(watcher.watch_drive(gallery_only=True, once=True))
            self.assertEqual(publish.call_count, len(expected) + 1)

    def test_lock_excludes_competing_pass_and_releases(self):
        with drive._publisher_lock():
            with self.assertRaises(RuntimeError):
                with drive._publisher_lock():
                    self.fail("overlap")
        with drive._publisher_lock():
            pass

    def test_paginated_existing_binary_is_adopted_and_changed_bytes_verified(self):
        content = bytes([0, 255, 33])
        old = {"name": "sample.wav", "id": "old", "mimeType": "audio/wav",
               "md5Checksum": hashlib.md5(content).hexdigest()}
        self.api.list.return_value.execute.side_effect = [
            {"files": [{"name": "unrelated", "id": "other"}], "nextPageToken": "next"},
            {"files": [old]}]
        remote = drive.DriveFolder(self.service, "project")
        self.assertFalse(remote.publish(Path("sample.wav"), content, "audio/wav"))
        self.api.create.assert_not_called()
        self.api.update.assert_not_called()
        self.api.update.return_value.execute.return_value = old
        with patch.object(drive, "MediaIoBaseUpload", create=True, side_effect=lambda f, **kw: f.read()):
            with self.assertRaisesRegex(RuntimeError, "checksum mismatch"):
                remote.publish(Path("sample.wav"), b"changed", "audio/wav")
        self.assertEqual(self.api.update.call_args.kwargs["fileId"], "old")
        self.assertEqual(self.api.update.call_args.kwargs["media_body"], b"changed")
        self.api.delete.assert_not_called()

    def test_duplicate_names_are_reported_without_mutating_any(self):
        self.api.list.return_value.execute.return_value = {"files": [{"name": "workspace"}] * 2}
        remote = drive.DriveFolder(self.service, "project")
        with self.assertRaisesRegex(RuntimeError, "Multiple Drive entries"):
            remote.publish(Path("workspace/example.wav"), b"data", "audio/wav")
        self.api.update.assert_not_called()
        self.api.create.assert_not_called()
        self.api.delete.assert_not_called()

    def test_normal_launcher_starts_drive_worker_before_git(self):
        class Started(Exception):
            pass

        script = str(Path(watcher.__file__).resolve())
        with (
            patch.object(sys, "argv", [script]),
            patch.object(threading.Thread, "start", autospec=True, side_effect=Started) as start,
            patch.object(watcher.subprocess, "Popen", side_effect=AssertionError("No child processes")),
            self.assertRaises(Started),
        ):
            runpy.run_path(script, run_name="__main__")
        worker = start.call_args.args[0]
        self.assertEqual(worker._target.__name__, "watch_drive")
        self.assertFalse(worker._kwargs.get("gallery_only", False))

    def test_project_pass_includes_gallery_source_and_index_without_git_write(self):
        self.make("New/review.wav")
        source = self.root / "public.py"
        source.write_text("source", encoding="utf-8")
        with (
            patch.object(drive, "_connect", return_value=self.service),
            patch.object(drive, "SYNC_DIR", self.root),
            patch.object(drive.subprocess, "check_output", side_effect=[b"public.py", b""]) as git,
            patch.object(drive.DriveFolder, "publish", return_value=True) as publish,
        ):
            self.assertTrue(watcher.watch_drive(root_id="project", once=True))
            self.assertTrue(all(c.args[0][:2] == ["git", "ls-files"] for c in git.call_args_list))
            self.assertEqual([c.args[0] for c in publish.call_args_list], [
                Path("workspace") / drive.GALLERY / "New/review.wav",
                Path("workspace/public.py"), Path("GEMINI_INDEX.md")])
            self.assertIn(b"workspace/public.py", publish.call_args_list[-1].args[1])

    def test_native_document_is_updated_in_place_then_skipped(self):
        old = {"name": "example.py", "mimeType": drive.DOC, "id": "doc"}
        self.api.list.return_value.execute.return_value = {"files": [old]}
        content = b"updated"
        self.api.update.return_value.execute.return_value = {
            **old, "appProperties": {"novaSourceMd5": hashlib.md5(content).hexdigest()}}
        remote = drive.DriveFolder(self.service, "project")
        with patch.object(drive, "MediaIoBaseUpload", create=True):
            self.assertTrue(remote.publish(Path("example.py"), content))
            self.assertFalse(remote.publish(Path("example.py"), content))
        self.assertEqual(self.api.update.call_count, 1)
        self.assertEqual(self.api.update.call_args.kwargs["fileId"], "doc")
        self.api.create.assert_not_called()
        self.api.delete.assert_not_called()

    def test_renewal_failure_preserves_existing_authorization(self):
        saved = self.root / "fixture.json"
        saved.write_text("previous", encoding="utf-8")
        with self.assertRaisesRegex(RuntimeError, "refresh token"):
            drive._save_authorization(saved, Mock(refresh_token=None))
        self.assertEqual(saved.read_text(encoding="utf-8"), "previous")

    def test_private_and_ignored_files_are_excluded_before_read(self):
        names = ["public.py", "excluded.py", "Temp/collaboration/a.json", "models/a.json",
                 "nested/TeMp/foo.py", "credentials.json", "client_secret-test.json",
                 "nova_body/SELF/Avatar/Voice Samples/collection.json", "logs/events.jsonl"]
        for name in names:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"fixture")
        listing = b"\0".join(n.encode() for n in names)
        with patch.object(drive.subprocess, "check_output", side_effect=[listing, b"excluded.py\0"]):
            self.assertEqual(drive._project_paths(), [self.root / "public.py"])


if __name__ == "__main__":
    unittest.main()
