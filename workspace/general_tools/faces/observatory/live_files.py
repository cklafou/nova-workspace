# Last updated: 2026-12-28 22:31:05
# @nova: List and read current project source for Observatory's Files window, limited to files Git already tracks.
"""Every rule must pass before a path is even listed, and all of them run again before each read.

The repository is public, so Git's index is the boundary: a file that Git does not track is private
or generated. Orient's inventory is not used here, because it describes ignored files as well.
"""
import hashlib
import json
import os
import re
import stat
import subprocess
import threading
from pathlib import Path

ROOTS = ("workspace/general_tools/", "workspace/nova_body/nova/", "workspace/nova_body/nova_computer/",
         "workspace/nova_body/nova_witness/", "workspace/nova_body/tests/", "workspace/Orient/")
ENTRY = re.compile(r"AGENTS\.md|workspace/(?:[^/]+\.cmd|README\.md|nova_start\.py|nova_body/nova_paths\.py)")
TYPES = {".py", ".md", ".cmd", ".ps1", ".sh", ".js", ".cjs", ".mjs", ".css", ".html", ".json", ".txt", ".tsv", ".jinja"}
MAX_BYTES = 600_000
ABOUT = re.compile(r"@nova:\s*(.+?)\s*(?:-->|\*/)?\s*$", re.MULTILINE)
_REPARSE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)


class Unavailable(Exception):
    """The list cannot be verified, so nothing is shown."""


def _protected(workspace):
    from general_tools.upkeep.privacy_guard import protected_path
    return protected_path


class LiveFiles:
    def __init__(self, workspace):
        self.repo = Path(workspace).resolve().parent
        self.workspace = Path(workspace).resolve()
        self._listing_lock = threading.Lock()
        self._abouts = {}

    def _tracked(self):
        """Paths in Git's index that also pass the root, type and privacy rules. Never a stale answer."""
        # A file can be untracked between polls. Revalidate membership on every request.
        # Inherited Git settings could point these commands at another repository or index.
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        try:
            top, listing = (subprocess.run(["git", *args], cwd=self.repo, capture_output=True, check=True, timeout=4,
                                           env={**env, "GIT_OPTIONAL_LOCKS": "0"},
                                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
                            for args in (("rev-parse", "--show-toplevel"), ("ls-files", "-z", "--cached")))
            if Path(top.decode("utf-8").strip()).resolve() != self.repo:
                raise ValueError("Unexpected repository")
            protected = _protected(self.workspace)
            paths = frozenset(p for p in listing.decode("utf-8").split("\0") if p and self._eligible(p)
                              and not protected(p))
        except (OSError, ValueError, ImportError, subprocess.SubprocessError) as error:
            raise Unavailable from error
        if not paths:
            raise Unavailable
        return paths

    @staticmethod
    def _eligible(path):
        segments = path.casefold().split("/")
        hidden = {"state", "temp", "secrets", "credentials", "node_modules", "venv", "__pycache__"}
        if any(part.startswith(".") or part.endswith((" ", ".")) or part in hidden for part in segments):
            return False
        if segments[-1].startswith(("client_secret", "nova_users.", "credentials.", "token.")):
            return False
        if segments[-1].endswith(("_token.json", "_secret.json", "_secrets.json", ".credentials.json")):
            return False
        return (path.isprintable() and "\\" not in path and ":" not in path
                and not {"", ".", ".."}.intersection(path.split("/"))
                and (path.startswith(ROOTS) or ENTRY.fullmatch(path) is not None)
                and os.path.splitext(path)[1].lower() in TYPES)

    def _regular(self, path):
        """Return (file, stat) for one ordinary file at exactly this place, or None."""
        file = self.repo / path
        try:
            info = file.lstat()
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > MAX_BYTES
                    or getattr(info, "st_file_attributes", 0) & _REPARSE or file.resolve(strict=True) != file):
                return None
        except (OSError, RuntimeError):
            return None
        return file, info

    @staticmethod
    def _stamp(info):
        return info.st_dev, info.st_ino, info.st_mtime_ns, info.st_size, info.st_nlink

    def _text(self, file, info):
        # Never publish a link or the contents of a file swapped during the read.
        try:
            with file.open("rb") as source:
                if self._stamp(os.fstat(source.fileno())) != self._stamp(info):
                    return None
                data = source.read(MAX_BYTES + 1)
                if self._stamp(os.fstat(source.fileno())) != self._stamp(info):
                    return None
            if len(data) > MAX_BYTES or b"\0" in data:
                return None
            return data.decode("utf-8-sig")
        except (UnicodeDecodeError, OSError):
            return None

    def _about(self, path, info):
        """Cache only short descriptions. Validate new and changed files as UTF-8 first."""
        stamp = self._stamp(info)
        known = self._abouts.get(path)
        if not known or known[0] != stamp:
            text = self._text(self.repo / path, info)
            if text is None:
                return None
            found = ABOUT.search(text[:1200])
            known = self._abouts[path] = (stamp, found.group(1)[:300] if found else "")
        return known[1]

    def listing(self, revision=""):
        files = []
        with self._listing_lock:
            paths = self._tracked()
            for path in sorted(paths):
                found = self._regular(path)
                if not found:
                    continue
                info = found[1]
                about = self._about(path, info)
                if about is not None:
                    files.append({"path": path, "size": info.st_size, "mtime": info.st_mtime, "about": about})
            self._abouts = {p: a for p, a in self._abouts.items() if p in paths}
        stamp = hashlib.sha256(json.dumps(files).encode()).hexdigest()[:24]
        return {"same": True} if revision == stamp else {"rev": stamp, "files": files}

    def read(self, path, revision=""):
        """Recheck Git and read only the selected file, including same-size edits."""
        found = self._regular(path) if path in self._tracked() else None
        if not found:
            return None
        file, info = found
        text = self._text(file, info)
        if text is None:
            return None
        stamp = hashlib.sha256(text.encode("utf-8")).hexdigest()[:24] + "-" + str(info.st_mtime_ns)
        if revision == stamp:
            return {"same": True}
        return {"rev": stamp, "path": path, "text": text, "mtime": info.st_mtime}
