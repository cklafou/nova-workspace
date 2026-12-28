# Last updated: 2026-12-28 22:35:18
# @nova: Verify scoped Drive uploads, single-writer coordination and recovery without contacting Google.
import hashlib
import json
from pathlib import Path
import runpy
import sys
import threading
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from general_tools.upkeep import privacy_guard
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

    def private_fixture(self):
        """A nested workspace, so repository-level records stay inside the temporary folder."""
        workspace = self.root / "repo" / "workspace"
        override = patch.object(drive, "WORKSPACE_DIR", workspace)
        override.start()
        self.addCleanup(override.stop)
        body = "workspace/nova_body/"
        kept = ["logs/test.jsonl", "logs/llama/bad_requests.jsonl", body + "memory/profile.md", body + "memory/audit_queue.json",
                body + "memory/reports/PASSOVER_1.md", body + "Tasking/tasks", body + "Tasking/tasks.json",
                body + "Nova_Created/Cole_journal/a.json", body + "nova_witness/golden_seed.jsonl",
                body + "nova_witness/dev/images/a.png"]
        kept += [body + f"nova_witness/{name}/a.jsonl" for name in ("cases", "controls", "holdout", "reports")]
        left = [body + "memory/Design_Principles.md", body + "memory/reports/engineering.md",
                body + "nova_witness/replay.py", body + "logs/pipeline.jsonl", body + "memory/state.sqlite3",
                body + "memory/secrets/a.json", body + "memory/nova_users.json", body + "memory/.auth_token", body + "memory/x_token.json",
                body + "memory/.git/config", body + "memory/.aws/config", body + "memory/id_rsa",
                body + "memory/token.txt", body + "memory/.private.json", body + "memory/client_secret_1.json", body + "nova_witness/holdout/h.tar.gz", "workspace/public.py"]
        for name in kept + left:
            path = workspace.parent / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"fixture")
        (self.root / "private-backup.json").write_text(json.dumps({
            "project_folder_id": "project", "paths": kept}), encoding="utf-8")
        self.api.get.return_value.execute.return_value.update(shared=False, ownedByMe=True, trashed=False)
        return kept

    def test_private_backup_covers_protected_records_without_credentials(self):
        kept = self.private_fixture()
        self.assertEqual({relative.as_posix() for _, relative in drive._private_paths()}, set(kept))
        roots = [root.casefold() for root in drive.PRIVATE_ROOTS]
        for entry in (*privacy_guard.PRIVATE, privacy_guard.MEMORY.rstrip("/")):
            if entry != privacy_guard.BODY + "logs":  # runtime churn, deliberately local
                self.assertTrue(any(entry == root or entry.startswith(root + "/") for root in roots), entry)

    def test_private_backup_requires_an_unshared_folder_and_exact_bytes(self):
        kept = self.private_fixture()
        root = dict(self.api.get.return_value.execute.return_value)
        del root["shared"]
        self.api.create.return_value.execute.return_value = {"id": "f", "name": "x", "mimeType": drive.FOLDER}
        with patch.object(drive, "_connect", return_value=self.service), \
                patch.object(drive.DriveFolder, "publish", return_value=True) as publish:
            for shared in ({"shared": True}, {}, {"shared": None}, {"shared": False, "ownedByMe": False}):
                self.api.get.return_value.execute.return_value = {**root, **shared}
                self.assertFalse(drive.sync_to_drive(private_only=True, root_id="project"))
                publish.assert_not_called()
            self.api.get.return_value.execute.return_value = {**root, "shared": False}
            self.assertTrue(drive.sync_to_drive(private_only=True, root_id="project"))
            sent = {call.args[0].as_posix(): call.args[1:] for call in publish.call_args_list}
            self.assertEqual(set(sent), {drive.PRIVATE_FOLDER + "/" + name for name in kept})
            self.assertTrue(all(data == b"fixture" and mime in ("text/plain", "image/png") for data, mime in sent.values()))
            publish.side_effect = IOError("temporary")
            self.assertFalse(drive.sync_to_drive(private_only=True, root_id="project"))
        self.api.delete.assert_not_called()

    def test_private_plan_rejects_destination_change_and_unapproved_new_paths(self):
        kept = self.private_fixture()
        extra = drive.WORKSPACE_DIR / "nova_body/memory/new.md"
        extra.write_bytes(b"pending")
        with patch.object(drive, "_connect", return_value=self.service), \
                patch.object(drive.DriveFolder, "publish", return_value=True) as publish:
            self.assertFalse(drive.sync_to_drive(private_only=True, root_id="other"))
            publish.assert_not_called()
            with patch("builtins.print") as output:
                self.assertTrue(drive.sync_to_drive(private_only=True, root_id="project"))
                self.assertTrue(any("need review" in str(call) for call in output.call_args_list))
            self.assertEqual(publish.call_count, len(kept))
            publish.reset_mock()
            (drive.WORKSPACE_DIR.parent / kept[0]).unlink()
            self.assertTrue(drive.sync_to_drive(private_only=True, root_id="project"))
            self.assertEqual(publish.call_count, len(kept) - 1)
            (self.root / "private-backup.json").unlink()
            self.assertFalse(drive.sync_to_drive(private_only=True, root_id="project"))
        self.api.delete.assert_not_called()

    def test_automatic_records_follow_new_files_and_retain_disappearing_copies(self):
        kept = self.private_fixture()
        plan = self.root / "private-backup.json"
        plan.write_text(json.dumps({"project_folder_id": "project", "scope": "protected_records"}))
        extra = drive.WORKSPACE_DIR / "nova_body/memory/next.md"
        with patch.object(drive, "_connect", return_value=self.service), \
                patch.object(drive.DriveFolder, "publish", return_value=True) as publish:
            self.assertFalse(drive.sync_to_drive(private_only=True, root_id="other"))
            publish.assert_not_called()
            self.assertTrue(drive.sync_to_drive(private_only=True, root_id="project"))
            self.assertEqual(publish.call_count, len(kept))
            publish.reset_mock()
            extra.write_bytes(b"new")
            (drive.WORKSPACE_DIR.parent / kept[0]).unlink()
            self.assertTrue(drive.sync_to_drive(private_only=True, root_id="project"))
            expected = {drive.PRIVATE_FOLDER + "/" + name for name in kept[1:]}
            expected.add(drive.PRIVATE_FOLDER + "/workspace/nova_body/memory/next.md")
            self.assertEqual({c.args[0].as_posix() for c in publish.call_args_list}, expected)
            with patch.object(drive, "_private_paths", return_value=[(extra, Path("next.md"))]):
                extra.unlink()
                publish.reset_mock()
                self.assertTrue(drive.sync_to_drive(private_only=True, root_id="project"))
                publish.assert_not_called()
            plan.write_text(json.dumps({"project_folder_id": "project", "scope": "bad"}))
            self.assertFalse(drive.sync_to_drive(private_only=True, root_id="project"))
            publish.assert_not_called()
        self.api.delete.assert_not_called()

    def test_shared_or_unknown_backup_directory_nested_folder_and_existing_file_block_writes(self):
        self.private_fixture()
        (self.root / "private-backup.json").write_text(json.dumps({
            "project_folder_id": "project", "paths": ["logs/test.jsonl"]}), encoding="utf-8")
        parts = [drive.PRIVATE_FOLDER, "logs", "test.jsonl"]
        with patch.object(drive, "_connect", return_value=self.service):
            for unsafe in range(3):
                for missing in (False, True):
                    pages = []
                    for i, part in enumerate(parts[:unsafe + 1]):
                        info = dict(id=str(i), name=part, ownedByMe=True, shared=(i == unsafe),
                                    trashed=False, mimeType=drive.FOLDER if i < 2 else "text/plain")
                        if missing and i == unsafe:
                            del info["shared"]
                        pages.append({"files": [info]})
                    self.api.list.return_value.execute.side_effect = pages
                    with self.subTest(depth=unsafe, missing=missing):
                        self.assertFalse(drive.sync_to_drive(private_only=True, root_id="project"))
                        self.assertEqual(self.api.list.return_value.execute.call_count, unsafe + 1)
                        self.api.list.return_value.execute.reset_mock()
            self.api.create.assert_not_called()
            self.api.update.assert_not_called()

    def test_private_copy_then_matching_pass_uses_raw_media_only(self):
        self.private_fixture()
        (self.root / "private-backup.json").write_text(json.dumps({
            "project_folder_id": "project", "paths": ["logs/test.jsonl"]}), encoding="utf-8")
        def entry(i, name, mime):
            return dict(id=i, name=name, mimeType=mime, ownedByMe=True, shared=False, trashed=False)
        one = entry("1", drive.PRIVATE_FOLDER, drive.FOLDER)
        two = entry("2", "logs", drive.FOLDER)
        obj = dict(entry("3", "test.jsonl", "text/plain"), md5Checksum=hashlib.md5(b"fixture").hexdigest())
        self.api.list.return_value.execute.side_effect = [{"files": items}
            for items in ([], [], [], [one], [two], [obj])]
        self.api.create.return_value.execute.side_effect = [one, two, obj]
        with patch.object(drive, "_connect", return_value=self.service), \
                patch.object(drive, "MediaIoBaseUpload", create=True, side_effect=lambda f, **kw: f.read()), \
                patch.object(drive, "_publish_pass", side_effect=AssertionError("Private only")):
            for _ in range(2):
                self.assertTrue(drive.sync_to_drive(private_only=True, root_id="project"))
        self.assertEqual(self.api.create.call_count, 3)
        self.assertEqual(self.api.create.call_args.kwargs["media_body"], b"fixture")
        self.api.update.assert_not_called()
        self.api.delete.assert_not_called()

    def test_project_pass_reports_a_refused_private_backup(self):
        self.private_fixture()
        with patch.object(drive, "_connect", return_value=self.service), \
                patch.object(drive, "_project_paths", return_value=[]), \
                patch.object(drive, "_backup_private", side_effect=RuntimeError("shared")) as backup:
            self.assertFalse(drive.sync_to_drive(root_id="project"))
            backup.side_effect = None
            backup.return_value = (1, 0, 0)
            self.assertTrue(drive.sync_to_drive(root_id="project"))
            backup.reset_mock()
            drive.sync_to_drive(gallery_only=True, root_id="project")
            backup.assert_not_called()


if __name__ == "__main__":
    unittest.main()
