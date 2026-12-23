# @nova: Watch project changes for autosave and Drive publication, or run only the Drive publisher.
_NOVA_WORKSPACE_ROOT = next((_p for _p in __import__("pathlib").Path(__file__).resolve().parents if (_p / "nova_body" / "nova_paths.py").is_file()), __import__("pathlib").Path(__file__).resolve().parents[3])
__import__("sys").path.append(str(_NOVA_WORKSPACE_ROOT)) if str(_NOVA_WORKSPACE_ROOT) not in __import__("sys").path else None
# Last updated: 2026-10-06 03:19:20

# Body-owned paths also work when this tool is launched directly.
import sys as _nova_path_sys
from pathlib import Path as _NovaPath
_nova_path_sys.path.insert(0, str((_NOVA_WORKSPACE_ROOT / 'nova_body')))
from nova_paths import body_path
import os
import re
import sys
import time
import subprocess
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# ── No flashing git windows (2026-07-13) ──────────────────────────────────────
# DO NOT put CREATE_NO_WINDOW on the git calls here. That was the first (wrong) fix and it made
# things worse in a subtle way:
#
#   CREATE_NO_WINDOW does not mean "no window" — it means "NO CONSOLE AT ALL".
#   git itself then stops flashing, but `git push` spawns its OWN children (git-remote-https,
#   the credential helper). Those inherit no console, so Windows allocates a brand new one for
#   EACH of them. The flashing just moves down a generation.
#
# The fix lives in nova_start.start_watcher(): this process is now given ONE HIDDEN console
# (CREATE_NEW_CONSOLE + STARTUPINFO SW_HIDE). git — and every descendant git spawns — inherits
# that invisible console and never allocates a visible one. A shared hidden console beats no
# console. So: leave subprocess alone here and just let children inherit.

_ws = _NOVA_WORKSPACE_ROOT
for _p in [str(_ws / "nova_body"), str(_ws / "general_tools")]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

# Dynamic — watcher.py is at workspace/general_tools/nova_sync/watcher.py
# workspace/ is three levels up, and the watch root is its parent.
# This means the watcher follows the folder wherever it moves.
WORKSPACE_DIR = _NOVA_WORKSPACE_ROOT
WATCH_DIR     = WORKSPACE_DIR.parent   # parent of workspace/ (e.g. Project_Nova/)
SYNC_DIR      = WORKSPACE_DIR / 'general_tools/upkeep/nova_sync'
INDEX_PATH    = WORKSPACE_DIR / "Orient" / "INDEX.md"
# Quiet period before an autosave commit. 2026-07-21: was 10s, which was tuned back when the
# workspace only changed when a HUMAN edited something. A running Nova writes autonomy_state,
# touch_state, drives and tasks every few seconds, so 10s meant the debounce essentially never
# held and the watcher committed continuously — 71 commits in the hour Cole caught it.
#
# 120s still autosaves well inside the window that matters (the corruption recovery yesterday
# needed "sometime in the last few minutes", not "the last ten seconds"), while cutting commit
# volume by roughly an order of magnitude. Tune freely — nothing depends on the exact number.
DEBOUNCE_SECONDS = 120

EXCLUDE_DIRS = {
    ".git", "__pycache__", "node_modules", ".venv", "venv", "screenshots",
    # Google Drive for Desktop backs up Project_Nova and stages uploads in these two folders
    # (tens of thousands of temp copies). Never source: watching them only queues autosave
    # cycles, and git must never see them either -- they are in .gitignore (2026-10-02).
    ".tmp.driveupload", ".tmp.drivedownload",
    # Nova_Drive/ is the copy Drive for Desktop syncs instead (nova_sync/drive_copy.py). Watching it
    # would stamp the copies and queue autosaves for files git ignores anyway.
    "Nova_Drive",
}
EXCLUDE_SUBPATHS = set([
    "Temp/collaboration",  # Private agent transport; never stamp, autosave or audit.
    "Temp/task-workspaces",  # Task copies staged for verified promotion; never stamp or autosave.
    "logs", "nova_body/backups", "general_tools/backups",
    "agents/main/sessions",
])

# ── PATHS THE AUDIT QUEUE MUST NEVER RECORD (2026-07-20) ────────────────────────────────
# Cole: "clear her queue completely and look into why that queue exists."
#
# memory/audit_queue.json had reached 6,563 items, every one still `pending`, going back to
# 2026-05-24. **5,306 of them — 81% — were nova_memory_db/**, her LanceDB vector store. That
# directory rewrites its internal data files every time she remembers something, so each
# commit produced dozens of "new file" and "deleted file" events. The audit was reviewing a
# database's storage churn as though each fragment were a rename a human should look at.
#
# Why the existing filters missed it: the rest of watcher.py filters what it INDEXES, but
# _audit_after_commit() reads `git diff --name-status` directly and queued every line raw.
# The exclusion lists were right there and simply weren't applied on this path.
#
# These are directories whose contents are machine-managed. A rename inside them is never
# something to review; it is the machine working.
AUDIT_EXCLUDE_PREFIXES = (
    "nova_body/nova_memory_db/", "nova_body/logs/",
    "nova_memory_db/",      # LanceDB internals — 81% of the old queue
    "prompt_cache/",
    "logs/",
    "models/",
    ".nova_app_profile/",   # the Nova app window's Chrome profile
    "_admin/Trash/",
    "_archive_",            # dated archive folders
    "_QUARANTINE_",
)


def _audit_should_skip(path: str) -> bool:
    """True if a git-diff path is machine churn rather than something worth reviewing."""
    if not path:
        return True
    p = path.replace("\\", "/").lstrip("./")
    if any(p.startswith(pre) for pre in AUDIT_EXCLUDE_PREFIXES):
        return True
    parts = p.split("/")
    if any(seg in EXCLUDE_DIRS for seg in parts):
        return True
    if any(p.startswith(sub.rstrip("/") + "/") or p == sub for sub in EXCLUDE_SUBPATHS):
        return True
    return False

# Read the repository-root .aignore once at startup; built-in exclusions do not depend on it.
try:
    _aignore_file = WATCH_DIR / ".aignore"
    if _aignore_file.exists():
        for _line in _aignore_file.read_text("utf-8").splitlines():
            _line = _line.strip()
            if _line and not _line.startswith("#"):
                # Remove trailing slash
                if _line.endswith("/"): _line = _line[:-1]
                # If the line starts with workspace/, strip it since EXCLUDE_SUBPATHS
                # are evaluated relative to WORKSPACE_DIR
                if _line.startswith("workspace/"):
                    EXCLUDE_SUBPATHS.add(_line[10:])
                else:
                    # Generic dir ignore
                    EXCLUDE_DIRS.add(_line)
except Exception as e:
    print(f"[watcher] Failed to load .aignore: {e}")

INCLUDE_EXTENSIONS = {
    ".py", ".md", ".json", ".jsonl", ".txt", ".cmd", ".ps1", ".html"
}
EXCLUDE_FROM_TIMESTAMPS = {
    "FILE_INDEX.md", "FILE_INDEX_LINK.md", "session_start.json",
    "interrupt_inbox.json", "HEARTBEAT.md", ".drive_sync_cache.json",
}
EXCLUDE_FROM_INDEX = {
    ".drive_sync_cache.json",
}
WORKSPACE_ROOT_FILES = {
    "AGENTS.md", "BOOTSTRAP.md", "HEARTBEAT.md", "NOVA.md",
    "README.md", "TOOLS.md", "COLE.md",
}

# Files the watcher ITSELF writes (manifest/index/audit passes). They must never trigger it, or it
# feeds itself in an endless regenerate -> commit -> regenerate loop. Matched as substrings of the
# filename, so a sibling like FILE_INDEX_LINK.md can't slip through on an exact-name check —
# which is precisely the bug that produced 204 commits in an hour.
GENERATED_ARTIFACTS = (
    "FILE_INDEX",        # FILE_INDEX.md AND FILE_INDEX_LINK.md  <- the loop driver
    "GEMINI_INDEX",
    "Logger_Index",
    "manifest.json",
    "sessions_index",
)


# Cooldown so stamping doesn't re-trigger stamping. update_timestamp_in_file() WRITES the file,
# which fires another watchdog event; a second later the clock has moved on, so the new stamp
# differs, so it writes AGAIN — a slow self-feeding loop that also re-stamps files nobody touched.
# One stamp per file per 30s is plenty (the point is "roughly when did this change", not a clock).
_LAST_STAMP: dict[str, float] = {}
STAMP_COOLDOWN_S = 30


def _is_frozen_file(path: Path) -> bool:
    """Training packages and retired originals retain exact hashes; never rewrite them."""
    roots = [WORKSPACE_DIR / "models" / "Training Files", WORKSPACE_DIR / "_admin" / "Trash"]
    if os.environ.get("NOVA_MODELS_DIR"):
        roots.append(Path(os.environ["NOVA_MODELS_DIR"]).expanduser() / "Training Files")
    target = tuple(part.casefold() for part in Path(path).resolve().parts)
    for root in roots:
        prefix = tuple(part.casefold() for part in root.resolve().parts)
        if target[:len(prefix)] == prefix:
            return True
    return False


def update_timestamp_in_file(path: Path):
    if (_is_frozen_file(path) or path.name in EXCLUDE_FROM_TIMESTAMPS
            or any(part.casefold() in {".venv", "venv"} for part in path.parts)):
        return
    suffix = path.suffix.lower()
    if suffix not in (".py", ".md"):
        return
    key = str(path)
    now = time.time()
    if now - _LAST_STAMP.get(key, 0) < STAMP_COOLDOWN_S:
        return                      # we stamped this moments ago — that write IS this event
    _LAST_STAMP[key] = now
    try:
        content = path.read_text(encoding="utf-8")
    except Exception:
        return
    # Strip a leading BOM before doing anything. Python rejects a U+FEFF that is
    # not the very first bytes of a file, and prepending a "# Last updated" line
    # above a BOM relocates it mid-file → fatal SyntaxError (this exact bug crashed
    # server.py). Dropping it means we can never re-position a BOM, and we quietly
    # clean any file we stamp.
    if content and content[0] == "\ufeff":
        content = content.lstrip("\ufeff")
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    if suffix == ".py":
        pattern = r"^# Last updated: .+$"
        new_line = f"# Last updated: {timestamp}"
        if re.search(pattern, content, re.MULTILINE):
            updated = re.sub(pattern, new_line, content, flags=re.MULTILINE)
        else:
            lines = content.split("\n")
            insert_at = 0
            for i, line in enumerate(lines):
                if line.startswith("#!/"):
                    insert_at = i + 1
                    break
            lines.insert(insert_at, new_line)
            updated = "\n".join(lines)
    elif suffix == ".md":
        pattern = r"^_Last updated: .+_$"
        new_line = f"_Last updated: {timestamp}_"
        if re.search(pattern, content, re.MULTILINE):
            updated = re.sub(pattern, new_line, content, flags=re.MULTILINE)
        else:
            lines = content.split("\n")
            insert_at = 1 if lines and lines[0].startswith("#") else 0
            lines.insert(insert_at, new_line)
            updated = "\n".join(lines)
    else:
        return
    if updated != content:
        try:
            path.write_text(updated, encoding="utf-8")
            print(f"[watcher] Timestamp updated: {path.name}")
        except Exception as e:
            print(f"[watcher] Could not update timestamp in {path.name}: {e}")


def build_file_index(commit_ref=None):
    """Request project-owned inventory without letting documentation halt autosave."""
    try:
        from general_tools.maps.architecture_map.orient import refresh
        result = refresh(WORKSPACE_DIR)
        print(f"[watcher] Orient inventory: {result.get('files', '?')} files, changed={result.get('changed', False)}")
        return result
    except Exception as error:
        print(f"[watcher] Orient refresh failed; autosave continues: {error}")
        return {"changed": False, "error": str(error)}



def _detect_and_queue_changes(watch_dir: Path, commit_hash: str) -> None:
    """
    Run after a successful commit to detect renamed, deleted, and new files.
    Writes events to memory/audit_queue.json for later review.

    Strategy:
      1. git diff --name-status -M  → authoritative rename detection (with similarity %)
      2. For deletes with no git-detected rename partner, cross-reference against
         new files using _similarity() as a fallback for low-similarity renames
         that git missed.
    """
    try:
        import sys as _sys
        _ws = _NOVA_WORKSPACE_ROOT
        for _p in [str(_ws / "general_tools")]:
            if _p not in _sys.path:
                _sys.path.insert(0, _p)
        from general_tools.upkeep.code_health.audit_queue import add_item

        # git diff --name-status -M80 HEAD~1 HEAD
        # -M80 = detect renames at ≥80% similarity (slightly above git's 70% default)
        diff = subprocess.run(
            ["git", "diff", "--name-status", "-M80", "HEAD~1", "HEAD"],
            cwd=str(watch_dir), capture_output=True, text=True
        )
        if diff.returncode != 0:
            return

        short_hash  = commit_hash[:8]
        renames     = {}   # old_path → (new_path, confidence)
        deletions   = []   # old_path (no rename partner found yet)
        additions   = []   # new_path (no rename source found yet)

        for line in diff.stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            parts = line.split("\t")
            status = parts[0]

            # Machine churn never enters the queue. One check, before any branch below, so
            # every event type (R/D/A) is filtered by the same rule. See
            # AUDIT_EXCLUDE_PREFIXES — this is what stops nova_memory_db/ from filing 5,306
            # "reviews" nobody could ever action.
            _paths = [p.removeprefix("workspace/") for p in parts[1:] if p]
            if _paths and all(_audit_should_skip(p) for p in _paths):
                continue

            # ── A MOVE INTO THE TRASH IS A DISPOSAL, NOT A RENAME (2026-07-20) ───────────
            # `all()` above means a rename is only filtered when BOTH ends are churn. Moving a
            # live file to _admin/Trash/ has just ONE excluded end — the destination — so every
            # disposal queued itself for review. Cole ordered a workspace-wide cleanup today;
            # the queue answered by filing 29 requests to confirm that the trash I was told to
            # take out was meant to be taken out.
            #
            # Direction is the whole signal, and `all()` throws it away:
            #     live/thing.py -> _admin/Trash/...   deliberate disposal, nothing to review
            #     logs/thing.py -> general_tools/...  something climbed out of a machine dir
            #                                         into live code — DO look at that
            # So test the destination, not the pair.
            if status.startswith("R") and len(parts) > 2:
                _dest = parts[2].removeprefix("workspace/")
                if _audit_should_skip(_dest):
                    continue

            if status.startswith("R"):
                # R097  old/path.py  new/path.py
                try:
                    pct  = int(status[1:]) / 100.0
                except ValueError:
                    pct  = 1.0
                old  = parts[1] if len(parts) > 1 else None
                new  = parts[2] if len(parts) > 2 else None
                # Strip leading "workspace/" if present (repo root may differ)
                if old:
                    old = old.removeprefix("workspace/")
                if new:
                    new = new.removeprefix("workspace/")
                if old and new:
                    renames[old] = (new, pct)
                    add_item(
                        event_type="rename",
                        commit=short_hash,
                        confidence=pct,
                        old_path=old,
                        new_path=new,
                    )
                    print(f"[watcher] queued rename: {old} → {new} ({pct:.0%})")

            elif status == "D":
                old = parts[1] if len(parts) > 1 else None
                if old:
                    old = old.removeprefix("workspace/")
                    if old not in renames:
                        deletions.append(old)

            elif status == "A":
                new = parts[1] if len(parts) > 1 else None
                if new:
                    new = new.removeprefix("workspace/")
                    additions.append(new)

        # ── Fallback: cross-reference unmatched deletes against new files ──────
        # Only .py files — non-code files don't have meaningful function signatures
        SIMILARITY_THRESHOLD = 0.20   # lower than pup's 0.25 — we just want a flag
        matched_adds = set()

        for old_rel in deletions:
            if not old_rel.endswith(".py"):
                add_item(
                    event_type="delete",
                    commit=short_hash,
                    confidence=1.0,
                    old_path=old_rel,
                )
                print(f"[watcher] queued delete: {old_rel}")
                continue

            old_abs = watch_dir / old_rel
            # File is deleted — reconstruct from git show HEAD~1:<path>
            try:
                show = subprocess.run(
                    ["git", "show", f"HEAD~1:{old_rel}"],
                    cwd=str(watch_dir), capture_output=True, text=True
                )
                if show.returncode == 0:
                    # Write to a temp path so _similarity() can read it
                    import tempfile, os
                    with tempfile.NamedTemporaryFile(
                        mode="w", suffix=".py", delete=False, encoding="utf-8"
                    ) as tf:
                        tf.write(show.stdout)
                        tmp_path = Path(tf.name)
                    old_abs = tmp_path
                else:
                    old_abs = None
            except Exception:
                old_abs = None

            best_score  = 0.0
            best_add    = None
            for new_rel in additions:
                if new_rel in matched_adds or not new_rel.endswith(".py"):
                    continue
                new_abs = watch_dir / new_rel
                if not new_abs.exists():
                    continue
                score = _similarity(old_abs, new_abs) if old_abs else 0.0
                if score > best_score:
                    best_score = score
                    best_add   = new_rel

            # Clean up temp file
            if old_abs and str(old_abs).startswith(tempfile.gettempdir()):
                try:
                    os.unlink(old_abs)
                except Exception:
                    pass

            if best_add and best_score >= SIMILARITY_THRESHOLD:
                matched_adds.add(best_add)
                add_item(
                    event_type="possible_rename",
                    commit=short_hash,
                    confidence=best_score,
                    old_path=old_rel,
                    new_path=best_add,
                    notes=f"git missed rename; _similarity()={best_score:.0%}",
                )
                print(f"[watcher] queued possible_rename: {old_rel} → {best_add} ({best_score:.0%})")
            else:
                add_item(
                    event_type="delete",
                    commit=short_hash,
                    confidence=1.0,
                    old_path=old_rel,
                )
                print(f"[watcher] queued delete: {old_rel}")

        # ── Unmatched additions ────────────────────────────────────────────────
        for new_rel in additions:
            if new_rel not in matched_adds:
                add_item(
                    event_type="new",
                    commit=short_hash,
                    confidence=1.0,
                    new_path=new_rel,
                )
                print(f"[watcher] queued new file: {new_rel}")

    except Exception as e:
        print(f"[watcher] audit_queue error (non-fatal): {e}")


def _clear_stale_git_lock(watch_dir, max_age_s=30):
    """Remove a STALE .git/index.lock. (Cole's fix, 2026-08-02.)

    A crashed or interrupted git leaves .git/index.lock behind. While it sits there, EVERY
    `git add`/`commit` fails — and because git_push() calls `git add` with check=True, one
    stale lock makes the whole push cycle raise and return None, so the watcher silently stops
    committing. The working tree then drifts ahead of HEAD, and the next restart can revert
    uncommitted work back to the stale HEAD. That is exactly how the heavy-witness escalation
    got reverted twice on 2026-08-02: written to disk, never committed (lock), lost on restart.

    Only remove a lock OLDER than max_age_s, so we never yank a lock that a concurrent git op
    (this cycle's own commit, or Claude's device-side git) legitimately just created. The
    watcher's own git ops finish in well under a second, so a lock older than 30s is dead."""
    try:
        _git = Path(watch_dir) / ".git"
        # 2026-08-03: sweep EVERY lock kind that can wedge a commit, not just index.lock. A
        # stale 0-byte HEAD.lock (left by a device-side git that could not unlink it on the
        # mount) froze every commit for ~8h; the old sweep only cleared index.lock so it never
        # self-healed. refs/**/*.lock covers a lock left mid ref-update.
        _locks = [_git / "index.lock", _git / "HEAD.lock", _git / "config.lock"]
        try:
            _locks += list((_git / "refs").rglob("*.lock"))
        except Exception:
            pass
        for lock in _locks:
            try:
                if lock.exists() and (time.time() - lock.stat().st_mtime) > max_age_s:
                    lock.unlink()
                    print(f"[{time.strftime('%H:%M:%S')}] Removed stale {lock.name} "
                          f"(it was blocking every commit — the working tree could not reach HEAD)")
            except Exception as _le:
                print(f"[watcher] could not clear {lock}: {_le}")
    except Exception as e:
        print(f"[watcher] could not clear stale git lock: {e}")



# ── Oversized-file guard (2026-09-07) ─────────────────────────────────────────────────────
# WHY: `git add .` swept NovaDrop/nova_computer_20260905.tar -- a 5.37 GB `wsl --export` image
# of Nova's computer -- into three auto-commits on 2026-09-06. GitHub rejects any file over
# 100 MB, so EVERY push from then on failed while the repo itself looked healthy. The push
# error was printed and the cycle returned None, so the watcher kept committing into a history
# that could never leave the machine.
#
# Git holds the code. VM images and backups belong on a disk, not in source history. This guard
# keeps that boundary without needing anyone to notice: anything over the limit is dropped from
# the index (it stays on disk, untouched) and named loudly in the log.
GIT_MAX_BLOB = 100 * 1024 * 1024      # GitHub's hard per-file limit


def _drop_oversized_from_index(watch_dir):
    """Unstage/untrack files too big for the remote. Returns the paths it dropped."""
    dropped = []

    def _untrack(path, size, where):
        r = subprocess.run(["git", "rm", "--cached", "--quiet", "--", path],
                           cwd=watch_dir, capture_output=True, text=True)
        if r.returncode == 0:
            dropped.append(path)
            print(f"[{time.strftime('%H:%M:%S')}] OVERSIZED ({size / 1048576:.0f} MB) untracked "
                  f"from {where}: {path}")
            print("    it is still on disk. add it to .gitignore so this does not repeat.")
        else:
            print(f"[{time.strftime('%H:%M:%S')}] could not untrack oversized {path}: "
                  f"{(r.stderr or '').strip()[:120]}")

    # 1. anything staged this cycle
    r = subprocess.run(["git", "diff", "--cached", "--name-only"],
                       cwd=watch_dir, capture_output=True, text=True)
    for rel in (r.stdout or "").splitlines():
        rel = rel.strip()
        if not rel:
            continue
        f = Path(watch_dir) / rel
        try:
            if f.is_file() and f.stat().st_size > GIT_MAX_BLOB:
                _untrack(rel, f.stat().st_size, "this commit")
        except OSError:
            pass

    # 2. anything already tracked from an earlier commit (the tar got in this way)
    r = subprocess.run(["git", "ls-tree", "-r", "-l", "HEAD"],
                       cwd=watch_dir, capture_output=True, text=True)
    for line in (r.stdout or "").splitlines():
        parts = line.split(None, 4)
        if len(parts) == 5 and parts[3].isdigit() and int(parts[3]) > GIT_MAX_BLOB:
            if parts[4] not in dropped:
                _untrack(parts[4], int(parts[3]), "earlier history")

    if dropped:
        print(f"[{time.strftime('%H:%M:%S')}] NOTE: oversized blobs in unpushed commits remain in HISTORY; "
              "a later untracking commit does not remove them.")
        print("    Review unpushed commits: git log --oneline HEAD --not --remotes")
        print("    Review each reported artifact: git ls-files -- <reported-path>, then check .gitignore.")
        print("    Preserve existing branches and a backup before choosing a targeted history repair.")
    return dropped

def git_push(watch_dir):
    # A leftover lock from a prior crashed git blocks this whole cycle. Clear it FIRST so the
    # watcher can always make forward progress; without this, one stale lock froze commits
    # indefinitely and let a restart revert uncommitted work.
    _clear_stale_git_lock(watch_dir)
    try:
        subprocess.run(["git", "add", "."], cwd=watch_dir, check=True,
                       capture_output=True, text=True)
        _drop_oversized_from_index(watch_dir)     # never try to push what the remote refuses
        guard = Path(watch_dir) / "workspace/general_tools/upkeep/privacy_guard.py"
        subprocess.run([sys.executable, "-B", str(guard), "index"], cwd=watch_dir, check=True)
        result = subprocess.run(
            ["git", "diff", "--cached", "--quiet"], cwd=watch_dir
        )
        if result.returncode == 1:
            subprocess.run(
                ["git", "commit", "-m", f"auto-commit {time.strftime('%Y-%m-%d %H:%M:%S')}"],
                cwd=watch_dir, check=True, capture_output=True, text=True
            )
            # A clone without hooks still checks unpublished commits, including intermediate blobs.
            def oid(ref):
                return subprocess.check_output(["git", "rev-parse", "--verify", ref],
                                               cwd=watch_dir, text=True).strip()
            local = oid("HEAD")
            branch = subprocess.check_output(
                ["git", "symbolic-ref", "--short", "HEAD"], cwd=watch_dir, text=True).strip()
            remote = "refs/remotes/origin/" + branch
            found = subprocess.run(["git", "show-ref", "--verify", "--quiet", remote], cwd=watch_dir)
            previous = oid(remote) if found.returncode == 0 else "0" * len(local)
            subprocess.run([sys.executable, "-B", str(guard), "push", local, previous],
                           cwd=watch_dir, check=True)
            # Push with explicit upstream so it works even on a fresh branch.
            push_result = subprocess.run(
                ["git", "push", "--set-upstream", "origin", "HEAD"],
                cwd=watch_dir, capture_output=True, text=True
            )
            if push_result.returncode != 0:
                print(f"[{time.strftime('%H:%M:%S')}] Git push failed:")
                if push_result.stdout.strip():
                    print(f"  stdout: {push_result.stdout.strip()}")
                if push_result.stderr.strip():
                    print(f"  stderr: {push_result.stderr.strip()}")
                return None
            hash_result = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=watch_dir, capture_output=True, text=True
            )
            commit_hash = hash_result.stdout.strip()
            print(f"[{time.strftime('%H:%M:%S')}] Pushed (commit: {commit_hash[:8]})")
            # Detect file changes and populate the audit queue
            _detect_and_queue_changes(Path(watch_dir), commit_hash)
            return commit_hash
        else:
            print(f"[{time.strftime('%H:%M:%S')}] No changes to push")
            hash_result = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=watch_dir, capture_output=True, text=True
            )
            return hash_result.stdout.strip()
    except subprocess.CalledProcessError as e:
        print(f"[{time.strftime('%H:%M:%S')}] Git error: {e}")
        if hasattr(e, 'stderr') and e.stderr:
            print(f"  stderr: {e.stderr.strip()}")
        # If THIS cycle's git left a lock behind, clear it (force — it is ours) so the next
        # cycle is not blocked. This is the belt to the start-of-cycle suspenders above.
        _clear_stale_git_lock(watch_dir, max_age_s=0)
        return None


def copy_to_clipboard(text):
    try:
        subprocess.run(["clip"], input=text.encode("utf-8"), check=True, shell=True)
        print("[watcher] Session URL copied to clipboard.")
    except Exception as e:
        print(f"[watcher] Could not copy to clipboard: {e}")


def print_session_urls(commit_hash, copy_url=False):
    session_url = None
    print("")
    print("=" * 60)
    print("CLAUDE SESSION URL -- paste this to start a Claude session:")
    if commit_hash:
        session_url = (
            f"https://raw.githubusercontent.com/cklafou/nova-workspace/"
            f"{commit_hash}/workspace/Orient/INDEX.md"
        )
        print(session_url)
    else:
        print("(push failed -- check git status)")
    print("=" * 60)
    print("")
    print("CLAUDE BOOTSTRAP (permanent):")
    print("https://api.github.com/repos/cklafou/nova-workspace/contents/workspace/Orient/INDEX.md")
    print("")
    if copy_url and session_url:
        copy_to_clipboard(session_url)


def run_drive_sync(*, gallery_only=False, root_id=None):
    """Publish to the configured Google Drive project without affecting Git on failure."""
    try:
        from general_tools.upkeep.nova_sync import drive
        return drive.sync_to_drive(gallery_only=gallery_only, root_id=root_id)
    except Exception as exc:
        print(f"[drive] Sync skipped ({type(exc).__name__}).", flush=True)
        return False


def watch_drive(*, gallery_only=False, root_id=None, once=False):
    scope = "avatar voice reviews" if gallery_only else "filtered workspace and avatar voice reviews"
    print(f"[watcher] Drive publisher started for {scope}.", flush=True)
    while True:
        success = run_drive_sync(gallery_only=gallery_only, root_id=root_id)
        if once:
            return success
        time.sleep(120 if gallery_only or not success else 600)


def run_drive_copy():
    """Refresh Nova_Drive/read from the last commit (nova_sync/drive_copy.py), so Cole can read Nova
    from a PC that only reaches Google Drive. Non-fatal, like the mirror above: never blocks a commit."""
    try:
        from general_tools.upkeep.nova_sync import drive_copy
        result = drive_copy.export(WATCH_DIR, time_budget=60)
        if result.get("changed") or result.get("removed"):
            print(f"[drive-copy] Nova_Drive/read: {result['changed']} updated, {result['removed']} removed"
                  + ("" if result.get("complete") else " (continuing next cycle)"))
    except Exception as e:
        print(f"[drive-copy] skipped (non-fatal): {e}")


def run_push_cycle(*, sync_drive=True):
    """FULL cycle: rebuild the index, push twice so its URLs carry a real commit hash.

    Two commits is DELIBERATE, not the bug it looks like. FILE_INDEX.md embeds a commit hash
    in every raw URL so Claude's fetches are cache-proof — and a file cannot contain the hash
    of the commit that contains it. So: commit once to mint the hash, rewrite the index with
    it, commit again. The index is one commit behind itself; the files it links are not, which
    is what actually matters.

    Reserved for the moments that need a fresh session URL — startup, --push, --full, --pup.
    NOT the autosave loop. See run_autocommit_cycle().
    """
    # Pass 1: push with a placeholder index (no commit hash yet)
    build_file_index()
    commit_hash = git_push(WATCH_DIR)
    result = commit_hash
    if commit_hash:
        # Pass 2: rebuild index with the real commit hash so all raw URLs are
        # cache-proof, then push that updated index file.
        build_file_index(commit_ref=commit_hash)
        final_hash = git_push(WATCH_DIR)
        if final_hash:
            result = final_hash
    # One-shot commands publish here. Normal watch mode has a separate retry loop.
    if sync_drive:
        run_drive_sync()
    return result


def run_autocommit_cycle():
    """AUTOSAVE: commit what changed. One commit, no index rebuild, no Drive.

    ── WHY THIS EXISTS (2026-07-21, Cole: "Watcher seems to be having issues?") ──────────────
    71 commits in one hour, in pairs ~25s apart. One of them (23953ea) contained *nothing but*
    FILE_INDEX.md and FILE_INDEX_LINK.md — the watcher committing solely because it had
    rewritten its own index.

    The GENERATED_ARTIFACTS guard was working: the index was not re-TRIGGERING the watcher.
    The loop came from the other side. Nova, once awake, writes autonomy_state.json,
    touch_state.json, drives.json, tasks.json every few seconds. Each of those legitimately
    trips the 10s debounce — and the autosave then ran the FULL run_push_cycle(), which
    regenerates the index and commits TWICE. So every heartbeat of a living Nova cost two
    commits and a 594-line rewrite of FILE_INDEX.md, because every URL in it carries the
    commit hash and the hash had just changed.

    The index churn was never the point of the autosave. The autosave exists so that work is
    never lost — and that value is real: recovering executive.py and tool_router.py from git
    yesterday is the only reason a day of work survived being null-corrupted. So keep the
    commits, drop the index.

    A fresh FILE_INDEX matters exactly when someone wants a Claude session URL, which is a
    thing Cole asks for explicitly. It does not need rebuilding every ten seconds, and doing so
    made each autosave twice as expensive AND drowned the real diffs in 594 lines of noise.
    """
    return git_push(WATCH_DIR)


def run_sync_and_backup():
    # Only local backups run here. The persistent worker and explicit push modes
    # handle Drive independently.
    try:
        from general_tools.upkeep.nova_sync.backup import run_backup
        run_backup()
    except Exception as e:
        import traceback
        print(f"[backup] Backup error: {e}")
        traceback.print_exc()


def _extract_identifiers(path: Path) -> set:
    try:
        content = path.read_text(encoding="utf-8")
        classes = set(re.findall(r"^class\s+(\w+)", content, re.MULTILINE))
        funcs   = set(re.findall(r"^def\s+(\w+)",   content, re.MULTILINE))
        return classes | funcs
    except Exception:
        return set()


def _similarity(staged: Path, target: Path) -> float:
    if staged.suffix.lower() != ".py":
        return 1.0
    staged_ids = _extract_identifiers(staged)
    target_ids = _extract_identifiers(target)
    if not staged_ids and not target_ids:
        return 1.0
    if not staged_ids or not target_ids:
        return 0.0
    overlap = len(staged_ids & target_ids)
    union   = len(staged_ids | target_ids)
    return overlap / union if union > 0 else 0.0


def run_pup_cycle():
    SIMILARITY_THRESHOLD = 0.25

    staged = [
        p for p in sorted(WORKSPACE_DIR.iterdir())
        if p.is_file()
        and p.name not in WORKSPACE_ROOT_FILES
        and p.suffix.lower() in (".py", ".md", ".json", ".jsonl", ".txt", ".html")
    ]

    if not staged:
        print("[pup] No staged files found in workspace root.")
        print(f"[pup] Drop files to patch into: {WORKSPACE_DIR}")
        return None

    print(f"[pup] Found {len(staged)} staged file(s): {[f.name for f in staged]}")
    print("")

    patched = 0
    skipped = 0

    for staged_file in staged:
        name = staged_file.name
        print(f"[pup] Processing: {name}")

        candidates = [
            p for p in WORKSPACE_DIR.rglob(name)
            if p != staged_file
            and p.is_file()
            and len(p.relative_to(WORKSPACE_DIR).parts) > 1
            and not _is_frozen_file(p)
            and not any(part.casefold() in {".venv", "venv"} for part in p.parts)
        ]

        if not candidates:
            print(f"[pup]   SKIP: no matching file found in any subdirectory.")
            skipped += 1
            continue

        scored = []
        for c in candidates:
            score = _similarity(staged_file, c)
            rel = str(c.relative_to(WORKSPACE_DIR)).replace("\\", "/")
            scored.append((score, c, rel))
            print(f"[pup]   Candidate: {rel}  (similarity: {score:.0%})")

        scored.sort(key=lambda x: x[0], reverse=True)
        best_score, best_match, best_rel = scored[0]

        if best_score < SIMILARITY_THRESHOLD:
            print(f"[pup]   SKIP: best match '{best_rel}' only {best_score:.0%} similar.")
            skipped += 1
            continue

        top_scorers = [s for s in scored if s[0] == best_score]
        if len(top_scorers) > 1 and best_score < 0.8:
            print(f"[pup]   SKIP: {len(top_scorers)} equally-scored candidates at {best_score:.0%}:")
            for _, _, rel in top_scorers:
                print(f"[pup]     - {rel}")
            skipped += 1
            continue

        content = staged_file.read_text(encoding="utf-8")
        best_match.write_text(content, encoding="utf-8")
        staged_file.unlink()
        print(f"[pup]   PATCHED: {name} -> {best_rel}")
        patched += 1

    print("")
    print(f"[pup] Patch complete: {patched} patched, {skipped} skipped.")

    if patched == 0:
        print("[pup] Nothing patched -- skipping push.")
        return None

    print("[pup] Pushing to GitHub...")
    commit_hash = run_push_cycle()
    run_sync_and_backup()
    print_session_urls(commit_hash, copy_url=True)
    print("[pup] --pup complete. Exiting.")
    return commit_hash


# The watcher calls run_manifest_pass after EVERY debounced batch of file changes, and Nova's
# autonomy writes state files constantly — so without throttling this regenerated + emitted a
# "manifest refreshed" Live Log line every ~13s (the spam Cole saw) AND its writes fed her
# change-wake loop. Cap real regens to once / interval, and only EMIT when the manifest actually
# changed (part count / flags differ) so the Live Logs feed stays quiet when nothing moved.
_MANIFEST_MIN_INTERVAL_S = 300
_last_manifest = {"sig": None, "ts": 0.0}


def run_manifest_pass():
    """Regenerate Nova's Body Manifest (SELF/) and log a drift summary so her
    self-model stays in sync with the code. Throttled + deduped (see note above)."""
    import json as _json, subprocess as _sp, time as _time
    from datetime import datetime as _dt
    if _time.time() - _last_manifest["ts"] < _MANIFEST_MIN_INTERVAL_S:
        return                                   # throttle: at most one regen per interval
    _last_manifest["ts"] = _time.time()
    bm = WORKSPACE_DIR / 'general_tools/maps/build_manifest.py'
    if not bm.exists():
        return
    try:
        _sp.run([sys.executable, str(bm)], cwd=str(WORKSPACE_DIR),
                capture_output=True, timeout=120)
    except Exception as e:
        print(f"[manifest] regen error: {e}")
        return
    try:
        mf = body_path('SELF', workspace=WORKSPACE_DIR) / "reference" / "manifest.json"
        data = _json.loads(mf.read_text(encoding="utf-8"))
        fl = data.get("flags", {})
        und = fl.get("undescribed", [])
        dead = fl.get("dead_part_candidates", [])
        sig = (data.get("part_count"), tuple(sorted(und)), tuple(sorted(dead)))
        if sig == _last_manifest["sig"]:
            return                               # unchanged → don't spam the Live Logs feed
        _last_manifest["sig"] = sig
        text = (f"Body manifest refreshed: {data.get('part_count')} parts, "
                f"{len(und)} undescribed, {len(dead)} no-inbound-ref")
        print(f"[manifest] {text}")
        ev_dir = body_path('logs', workspace=WORKSPACE_DIR) / "events"
        ev_dir.mkdir(parents=True, exist_ok=True)
        payload = {"type": "nova_event", "event": "manifest", "text": text,
                   "level": "info",
                   "ts": _dt.now().isoformat(),
                   "undescribed": und, "dead_part_candidates": dead}
        with open(ev_dir / f"events-{_dt.now().strftime('%Y-%m-%d')}.jsonl",
                  "a", encoding="utf-8") as f:
            f.write(_json.dumps(payload, ensure_ascii=False) + "\n")
    except Exception as e:
        print(f"[manifest] drift-log error: {e}")


def run_audit_pass():
    """Run the code-health audit once and log a one-line summary so broken calls,
    dead code, or unreferenced files (e.g. after moving docs into SELF/) are caught
    automatically on boot. Added 2026-05-24."""
    import subprocess as _sp, json as _aj
    from datetime import datetime as _dt
    ap = WORKSPACE_DIR / 'general_tools/upkeep/code_health/audit_scripts.py'
    if not ap.exists():
        return
    try:
        r = _sp.run([sys.executable, str(ap), "--summary"],
                    capture_output=True, text=True, timeout=180, cwd=str(WORKSPACE_DIR))
        summary = (r.stdout or "").strip() or "audit complete"
        print(f"[audit] {summary}")
        ev = body_path('logs', workspace=WORKSPACE_DIR) / "events"
        ev.mkdir(parents=True, exist_ok=True)
        with open(ev / f"events-{_dt.now().strftime('%Y-%m-%d')}.jsonl", "a",
                  encoding="utf-8") as f:
            f.write(_aj.dumps({"type": "nova_event", "event": "audit",
                               "text": summary[:300],
                               "level": "warn" if r.returncode else "info",
                               "ts": _dt.now().isoformat()}, ensure_ascii=False) + "\n")
    except Exception as e:
        print(f"[audit] pass skipped: {e}")


class GitAutoCommit(FileSystemEventHandler):
    def __init__(self):
        self.last_event_time = 0
        self.changed_files = set()

    def on_modified(self, event):
        if not event.is_directory:
            self._handle(event.src_path)

    def on_created(self, event):
        if not event.is_directory:
            self._handle(event.src_path)

    def _handle(self, src_path: str):
        # Published docs must never stamp themselves or trigger another sync cycle.
        if Path(src_path).resolve().is_relative_to((WORKSPACE_DIR / "Orient").resolve()):
            return
        if ".git" in src_path or "__pycache__" in src_path:
            return
        if src_path.endswith(".pyc"):
            return
        # ── THE AUTO-COMMIT LOOP (fixed 2026-07-13) ──────────────────────────────────────
        # This line used to read:  if "FILE_INDEX.md" in src_path: return
        # But "FILE_INDEX.md" is NOT a substring of "FILE_INDEX_LINK.md" — so the LINK file was
        # never excluded. The watcher regenerated it, saw it change, stamped a fresh
        # "_Last updated_" into it (it's .md, so the content ALWAYS differs), committed, pushed,
        # and regenerated again. Forever. Evidence: FILE_INDEX_LINK.md appeared in 60 of the last
        # 60 commits, 204 commits in one hour. Every lap shelled out to git — which is what was
        # flashing cmd windows across Cole's screen.
        #
        # Any file the watcher GENERATES must be excluded from what the watcher WATCHES, or it
        # feeds itself. Match on prefix, not on an exact filename.
        if any(g in Path(src_path).name for g in GENERATED_ARTIFACTS):
            return
        # The Nova app's per-pid Chrome profile (.nova_app_profile_<pid>) lives in the
        # workspace and churns constantly. Ignoring it here stops that churn from
        # triggering a push+Drive cycle — a Drive read of its locked files hung the
        # server (Cole, 2026-05-26). git already ignores it via .gitignore.
        if ".nova_app_profile" in src_path:
            return
        path = Path(src_path)
        try:
            relative = path.resolve().relative_to(WORKSPACE_DIR.resolve()).as_posix().casefold()
        except ValueError:
            relative = ""
        if any(relative == sub.casefold().rstrip("/")
               or relative.startswith(sub.casefold().rstrip("/") + "/")
               for sub in EXCLUDE_SUBPATHS):
            return
        # SELF/ is generated by run_manifest_pass(). Ignoring it here breaks the
        # watcher<->manifest feedback loop: a regen writes SELF/ files, which the
        # watcher would otherwise see as changes and regen again, forever (and it
        # would stamp timestamps into generated files). Generated output is still
        # committed on the next real source change.
        if "SELF" in path.parts:
            return
        # logs/ is pure runtime output: event feed (logs/events/*.jsonl), session
        # transcripts, and the manifest/audit drift lines that run_manifest_pass and
        # run_audit_pass APPEND to logs/events. Watching it creates a self-sustaining
        # loop — a regen writes a "manifest" line, the watcher sees the .jsonl change,
        # debounces, regenerates, writes another line, forever (~every debounce). That
        # loop floods Nova's Live Logs feed and spams git. Logs are data, never source.
        if "logs" in path.parts:
            return
        if any(excl in path.parts for excl in EXCLUDE_DIRS):
            return
        if path.suffix.lower() in (".py", ".md"):
            update_timestamp_in_file(path)
        self.changed_files.add(src_path)
        self.last_event_time = time.time()


if __name__ == "__main__":
    import argparse
    import threading
    parser = argparse.ArgumentParser(description="Nova workspace watcher. Default mode also commits and pushes Git changes.")
    mode = parser.add_mutually_exclusive_group()
    for flag in ("--push", "--pup", "--full"):
        mode.add_argument(flag, action="store_true")
    mode.add_argument("--drive-only", action="store_true", help="Publish avatar voice reviews without Git.")
    mode.add_argument("--drive-project", action="store_true", help="Publish eligible project files and voice reviews without Git.")
    parser.add_argument("--drive-root", help="Drive project folder ID, remembered locally after validation.")
    parser.add_argument("--once", action="store_true", help="Run a single Drive-only pass and report its exit status.")
    args = parser.parse_args()
    if args.drive_only or args.drive_project:
        try:
            ok = watch_drive(gallery_only=args.drive_only, root_id=args.drive_root, once=args.once)
        except KeyboardInterrupt:
            sys.exit(0)
        sys.exit(0 if ok else 1)
    if args.once or args.drive_root:
        parser.error("--once and --drive-root require --drive-only or --drive-project")
    PUSH_ONLY, PUP_MODE, FULL_MODE = args.push, args.pup, args.full

    if PUP_MODE:
        print("[watcher] --pup mode: patch workspace root files, push, exit.")
        run_pup_cycle()
        sys.exit(0)

    if FULL_MODE:
        print("[watcher] --full mode: import audit first, then push.")
        print("")
        print("[watcher] Running interactive import audit (dir_patch)...")
        try:
            from general_tools.upkeep.nova_sync.dir_patch import run_audit
            run_audit(interactive=True, auto=False, report_only=False)
        except Exception as e:
            print(f"[dir_patch] Audit error: {e}")
        print("")
        print("[watcher] Audit complete. Proceeding with push...")
        commit_hash = run_push_cycle()
        run_sync_and_backup()
        print_session_urls(commit_hash, copy_url=True)
        print("[watcher] --full complete. Exiting.")
        sys.exit(0)

    if PUSH_ONLY:
        print("[watcher] --push mode: one-shot push then exit.")
        commit_hash = run_push_cycle()
        run_sync_and_backup()
        print_session_urls(commit_hash, copy_url=True)
        print("[watcher] --push complete. Exiting.")
        sys.exit(0)

    # Drive follows local changes independently of Git. This also covers atomic replacements,
    # ignored Avatar files and recovery after renewing authorization while Watcher is running.
    threading.Thread(target=watch_drive, name="nova-drive", daemon=True).start()
    print(f"[watcher] Starting. Watching {WATCH_DIR}")
    print("[watcher] Building initial FILE_INDEX.md...")
    commit_hash = run_push_cycle(sync_drive=False)
    run_sync_and_backup()
    run_drive_copy()
    print_session_urls(commit_hash, copy_url=False)
    run_manifest_pass()
    run_audit_pass()

    handler = GitAutoCommit()
    observer = Observer()
    observer.schedule(handler, str(WATCH_DIR), recursive=True)
    observer.start()
    print(f"[watcher] Watching for changes -- push after {DEBOUNCE_SECONDS}s of inactivity")

    try:
        while True:
            time.sleep(1)
            if handler.last_event_time and (
                time.time() - handler.last_event_time >= DEBOUNCE_SECONDS
            ):
                handler.last_event_time = 0
                handler.changed_files.clear()
                # AUTOSAVE, not a session push. No index rebuild, one commit. The session URL
                # is printed on startup and by --push; reprinting a fresh one every few
                # seconds was noise wrapped around two unnecessary commits.
                run_autocommit_cycle()
                run_drive_copy()
                run_manifest_pass()
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
