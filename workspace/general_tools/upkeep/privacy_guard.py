# Last updated: 2026-12-29 08:33:44
# @nova: Block private Nova records in the staged tree, Watcher commits and outgoing Git history.
"""Paths are repository-relative. Deleting a tracked record is permitted."""
from __future__ import annotations

import subprocess
import sys

BODY = "workspace/nova_body/"
MEMORY = BODY + "memory/"
PRIVATE = (
    "logs", BODY + "logs", BODY + "tasking", BODY + "nova_created/cole_journal",
    *(BODY + "nova_witness/" + name for name in
      ("cases", "controls", "dev", "holdout", "reports", "golden_seed.jsonl")),
)


def protected_path(path: str) -> bool:
    path = path.replace("\\", "/").casefold()
    if path.startswith(MEMORY):
        child = path[len(MEMORY):]
        if child == "design_principles.md":
            return False
        if child.startswith("reports/"):
            return child[len("reports/"):].startswith(("passover_", "journal_audit_"))
        return True
    return path == MEMORY.rstrip("/") or any(path == root or path.startswith(root + "/") for root in PRIVATE)


def _git(*args):
    return subprocess.check_output(["git", *args], stderr=subprocess.PIPE)


def _check(data):
    # -z avoids quoting, whitespace and newline ambiguities. Do not print personal names.
    if any(protected_path(p.decode("utf-8", "surrogateescape")) for p in data.split(b"\0") if p):
        raise ValueError("Private record found. Keep it on disk and out of the Git index.")


def check_index():
    _check(_git("ls-files", "--cached", "-z"))


def check_push(local, remote):
    """Check the outgoing tip and additions in *every* outgoing commit, even a later-deleted file."""
    # Windows callers may supply a CRLF-terminated ref update to the shell hook.
    remote = remote.removesuffix("\r")
    for oid in (local, remote):
        if len(oid) not in (40, 64) or any(c not in "0123456789abcdef" for c in oid):
            raise ValueError("Invalid Git object ID.")
    if not local.strip("0"):
        return
    _check(_git("ls-tree", "-r", "-z", "--name-only", local))
    args = ["log", "--format=", "-z", "--name-only", "--no-renames", "--diff-filter=AMT",
            "--root", "--diff-merges=first-parent", local]
    if remote.strip("0"):
        args.append("^" + remote)
    # With no known remote tip, do not assume any other server has this history.
    _check(_git(*args, "--"))


def main(argv):
    try:
        if argv == ["index"]:
            check_index()
        elif len(argv) == 3 and argv[0] == "push":
            check_push(argv[1], argv[2])
        else:
            raise ValueError("Expected index or push LOCAL_OID REMOTE_OID.")
    except (OSError, subprocess.CalledProcessError, ValueError) as exc:
        message = str(exc) if isinstance(exc, ValueError) else "Unable to verify Git contents."
        print("[privacy] blocked. " + message, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
