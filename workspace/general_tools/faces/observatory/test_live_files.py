# Last updated: 2026-12-28 23:34:52
# @nova: Prove Observatory shows current tracked source and never lists or returns a private, ignored or linked file.
from http.client import HTTPConnection
import json
from contextlib import ExitStack
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
sys.path.insert(0, str(HERE))
from general_tools.faces.observatory import desktop
from general_tools.faces.observatory.live_files import MAX_BYTES, LiveFiles, Unavailable

W = "workspace/"
SHOWN = (W + "general_tools/tool.py", W + "nova_body/nova/gateway/routes.py", W + "nova_body/nova_paths.py",
         W + "nova_start.py", W + "NovaStart.cmd", W + "README.md", W + "Orient/README.md", "AGENTS.md")
# Tracked on purpose, to show that being tracked is not enough.
TRACKED_BUT_HIDDEN = (W + "nova_body/memory/JOURNAL.md", W + "nova_body/Tasking/tasks.json", W + "nova_body/SELF/core/01.md",
                      W + "nova_body/Nova_Created/note.md", W + "nova_body/nova_witness/holdout/a.json",
                      W + "general_tools/image.png", W + "general_tools/llama.exe", W + "_admin/plan.md", "secret.py",
                      W + "general_tools/big.txt", W + "general_tools/binary.txt",
                      W + "general_tools/launcher/state/server.json", W + "general_tools/nova_users.json",
                      W + "general_tools/private_token.json", W + "general_tools/Temp/scratch.py")
UNTRACKED = (W + "general_tools/new_idea.py", W + "general_tools/other.py")


class LiveFilesTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name).resolve()
        guard = W + "general_tools/upkeep/privacy_guard.py"
        for name in (*SHOWN, *TRACKED_BUT_HIDDEN, *UNTRACKED):
            self.put(name, f"# @nova: Purpose of {name.rsplit('/', 1)[-1]}.\nSECRET-{name}\n")
        self.put(guard, (HERE.parents[2] / "general_tools/upkeep/privacy_guard.py").read_text(encoding="utf-8"))
        self.put(W + "general_tools/big.txt", "x" * (MAX_BYTES + 1))
        (self.repo / W / "general_tools/binary.txt").write_bytes(b"text\0binary")
        self.git("init", "-q")
        self.git("add", "-f", "--", guard, *SHOWN, *TRACKED_BUT_HIDDEN)
        self.shown = {guard, *SHOWN}
        self.files = LiveFiles(self.repo / "workspace")

    def put(self, name, text):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.repo, check=True, capture_output=True)

    def names(self):
        return {item["path"] for item in self.files.listing()["files"]}

    def test_only_tracked_public_source_is_listed_or_read(self):
        names = self.names()
        self.assertEqual(names, self.shown)
        for name in (*TRACKED_BUT_HIDDEN, *UNTRACKED, "", ".", "workspace", W + "general_tools", W + "missing.py",
                     W + "general_tools/../nova_body/memory/JOURNAL.md", W + "general_tools\\tool.py", "/etc/passwd",
                     str(self.repo / SHOWN[0]), W + "general_tools//tool.py", W + "GENERAL_TOOLS/tool.py",
                     W + "general_tools/tool.py::$DATA", W + "general_tools/tool.py ", "../" + self.repo.name + "/AGENTS.md"):
            with self.subTest(name=name):
                self.assertIsNone(self.files.read(name))
        self.assertIn("SECRET-", self.files.read(SHOWN[0])["text"])

    def test_an_edit_appears_without_a_rebuild(self):
        before, listing = self.files.read(SHOWN[0]), self.files.listing()
        self.assertEqual(self.files.read(SHOWN[0], before["rev"]), {"same": True})
        self.assertEqual(self.files.listing(listing["rev"]), {"same": True})
        self.assertEqual(next(f["about"] for f in listing["files"] if f["path"] == SHOWN[0]), "Purpose of tool.py.")
        self.put(SHOWN[0], "# @nova: New purpose.\nEDITED AND LONGER THAN IT WAS BEFORE, SO THE SIZE CHANGES TOO\n")
        self.assertIn("EDITED", self.files.read(SHOWN[0], before["rev"])["text"])
        after = self.files.listing(listing["rev"])
        self.assertEqual(next(f["about"] for f in after["files"] if f["path"] == SHOWN[0]), "New purpose.")
        self.git("add", "--", UNTRACKED[0])
        self.assertIn(UNTRACKED[0], self.names())
        self.git("rm", "-q", "--cached", "--", UNTRACKED[0])
        self.assertIsNone(self.files.read(UNTRACKED[0]))

    def test_equal_size_and_timestamp_edits_are_observed(self):
        path = self.repo / SHOWN[0]
        stamp = path.stat()
        before = self.files.read(SHOWN[0])
        self.put(SHOWN[0], before["text"].replace("SECRET", "PUBLIC"))
        os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
        self.assertIn("PUBLIC", self.files.read(SHOWN[0], before["rev"])["text"])

    def test_links_to_private_files_are_refused(self):
        private = self.repo / TRACKED_BUT_HIDDEN[0]
        target = self.repo / SHOWN[0]
        target.unlink()
        os.link(private, target)
        self.assertIsNone(self.files.read(SHOWN[0]))
        self.assertNotIn(SHOWN[0], self.names())
        target.unlink()
        try:
            target.symlink_to(private)
        except OSError:
            self.skipTest("This account cannot create symbolic links")
        self.assertIsNone(self.files.read(SHOWN[0]))
        folder = self.repo / W / "nova_body/nova/gateway"
        shutil.rmtree(folder)
        folder.symlink_to(private.parent, target_is_directory=True)
        (private.parent / "routes.py").write_text("PRIVATE", encoding="utf-8")
        self.assertIsNone(self.files.read(SHOWN[1]))
        self.assertNotIn(SHOWN[1], self.names())

    def test_without_a_verified_list_nothing_is_shown(self):
        self.assertTrue(self.names())
        for failure in (FileNotFoundError(), subprocess.CalledProcessError(128, "git"), subprocess.TimeoutExpired("git", 15)):
            with patch("general_tools.faces.observatory.live_files.subprocess.run", side_effect=failure):
                self.assertRaises(Unavailable, self.files.listing)
                self.assertRaises(Unavailable, self.files.read, SHOWN[0])
        with patch("general_tools.faces.observatory.live_files._protected", side_effect=ImportError):
            self.assertRaises(Unavailable, self.files.listing)
        with patch.dict(os.environ, {"GIT_DIR": str(self.repo / "elsewhere"), "GIT_INDEX_FILE": "nowhere"}):
            self.assertTrue(self.names())
        nested = LiveFiles(self.repo / "workspace/general_tools")
        self.assertRaises(Unavailable, nested.listing)

    def test_desk_routes_need_the_page_key_and_exact_queries(self):
        with desktop.LocalDesk(0, self.repo / "workspace") as desk, ExitStack() as teardown:
            # Stop the serving loop before the server context closes its socket.
            threading.Thread(target=desk.serve_forever, daemon=True).start()
            teardown.callback(desk.shutdown)
            def ask(path, headers=None, key=True):
                connection = HTTPConnection("127.0.0.1", desk.server_port, timeout=20)
                try:
                    connection.request("GET", path, headers={**({"X-Observatory": desk.token} if key else {}), **(headers or {})})
                    response = connection.getresponse()
                    return response.status, json.loads(response.read())
                finally:
                    connection.close()
            good = "/source?path=" + quote(SHOWN[0], safe="")
            status, listing = ask("/files")
            self.assertEqual((status, {f["path"] for f in listing["files"]} >= self.shown), (200, True))
            self.assertEqual(ask("/files", {"X-Revision": listing["rev"]}), (200, {"same": True}))
            self.assertIn("SECRET-", ask(good)[1]["text"])
            for path in ("/files", good, "/atlas", "/atlas/events?after=0&epoch=&desk=-1", "/atlas/probe"):
                self.assertEqual(ask(path, key=False), (403, {}))
                self.assertEqual(ask(path, {"Origin": "https://example.invalid"}), (403, {}))
                self.assertEqual(ask(path, {"Host": "rebound.example"}), (403, {}))
            for name in (*TRACKED_BUT_HIDDEN, *UNTRACKED, W + "general_tools/../nova_body/memory/JOURNAL.md"):
                self.assertEqual(ask("/source?path=" + quote(name, safe="")), (403, {}), name)
            for path in ("/source", "/source?path=", good + "&path=x", good + "&x=1", "/files?path=x", "/source?x=1"):
                self.assertIn(ask(path)[0], (400, 403), path)
            with patch.object(desk.files, "_tracked", side_effect=Unavailable):
                self.assertEqual(ask("/files"), (503, {}))
                self.assertEqual(ask(good), (503, {}))


if __name__ == "__main__":
    unittest.main()
