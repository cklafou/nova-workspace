# @nova: Back up Nova workspace source and records while excluding local dependency environments.
# Last updated: 2026-10-06 03:19:20
"""
nova_backup.py -- Automated Workspace Backup System
=====================================================
Two backup types:

1. SESSION SNAPSHOT (runs on every nova_watcher boot)
   - Includes ordinary memory documents, the task board and Orient indexes.
   - Stored in logs/backups/sessions/YYYY-MM-DD_HH-MM_session.zip
   - Keeps last 30 session snapshots, auto-prunes older ones
   - Local recovery only. No Git or cloud transfer.

2. WEEKLY FULL BACKUP (runs every Sunday automatically)
   - Zips entire workspace excluding noise (node_modules, __pycache__, screenshots etc)
   - Stored in logs/backups/weekly/YYYY-MM-DD_weekly.zip
   - Keeps last 4 weekly backups, auto-prunes older ones

Usage (called by nova_watcher.py on boot):
    from nova_sync.backup import run_backup
    run_backup()

Manual full backup:
    python general_tools/upkeep/nova_sync/backup.py --full

Restore from backup:
    python general_tools/upkeep/nova_sync/backup.py --list
    python general_tools/upkeep/nova_sync/backup.py --restore <zip_path>
"""
_NOVA_WORKSPACE_ROOT = next((_p for _p in __import__("pathlib").Path(__file__).resolve().parents if (_p / "nova_body" / "nova_paths.py").is_file()), __import__("pathlib").Path(__file__).resolve().parents[3])

# Body-owned paths also work when this tool is launched directly.
import sys as _nova_path_sys
from pathlib import Path as _NovaPath
_nova_path_sys.path.insert(0, str((_NOVA_WORKSPACE_ROOT / 'nova_body')))
from nova_paths import body_path

import sys
from contextlib import contextmanager
import tempfile
import zipfile
import traceback
from pathlib import Path
from datetime import datetime

# -- Config -------------------------------------------------------------------

WORKSPACE_DIR = _NOVA_WORKSPACE_ROOT
BACKUP_DIR = body_path('logs', workspace=WORKSPACE_DIR) / "backups"
SESSION_BACKUP_DIR = BACKUP_DIR / "sessions"
WEEKLY_BACKUP_DIR = BACKUP_DIR / "weekly"

# Critical files for session snapshots
SESSION_SNAPSHOT_FILES = [
    "nova_body/Tasking/tasks",
    "nova_body/Tasking/tasks.json",
    "Orient/INDEX.md",
    "Orient/Architecture/inventory.json",
]

EXCLUDE_DIRS = {
    ".git", "__pycache__", "node_modules", ".venv", "venv",
    "screenshots", "backups",
    "models",       # model weight files (GGUF etc.) — never back up, 18GB+
}
EXCLUDE_SUBPATHS = {
    "nova_body/logs/screenshots",
    "tools/backups",
    "agents/main/sessions",
}
INCLUDE_EXTENSIONS = {
    ".py", ".md", ".json", ".jsonl", ".txt", ".cmd", ".ps1"
}

MAX_SESSION_BACKUPS = 30
MAX_WEEKLY_BACKUPS = 4


@contextmanager
def _write_archive(destination):
    """Publish a complete archive or leave the previous backup in place."""
    with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False, suffix=".tmp") as tmp:
        pending = Path(tmp.name)
    try:
        with zipfile.ZipFile(pending, "w", zipfile.ZIP_DEFLATED) as archive:
            yield archive
        pending.replace(destination)
    finally:
        pending.unlink(missing_ok=True)


def session_records():
    """Capture ordinary memory documents and task records independently of Git. No credential stores."""
    yield from SESSION_SNAPSHOT_FILES
    for folder in ("nova_body/memory", "nova_body/Tasking"):
        root = WORKSPACE_DIR / folder
        for path in sorted(root.rglob("*")):
            relative = path.relative_to(WORKSPACE_DIR)
            if (not path.is_file() or path.resolve() != path or relative.as_posix() in SESSION_SNAPSHOT_FILES
                    or any(part.startswith(".") or part in EXCLUDE_DIRS for part in relative.parts)
                    or path.suffix.lower() not in INCLUDE_EXTENSIONS
                    or path.name.casefold() in {"nova_users.json", "credentials.json", "token.json", "secrets.json"}
                    or path.name.casefold().endswith(("_token.json", "_secret.json", "_secrets.json",
                                                     ".secret.json", ".credentials.json"))):
                continue
            yield relative.as_posix()


def session_snapshot():
    SESSION_BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
    zip_path = SESSION_BACKUP_DIR / f"{timestamp}_session.zip"

    backed_up = 0
    try:
        with _write_archive(zip_path) as zf:
            for rel_str in session_records():
                path = WORKSPACE_DIR / Path(rel_str)
                if path.is_file() and path.resolve() == path:
                    zf.write(path, rel_str)
                    backed_up += 1
            today = datetime.now().strftime("%Y-%m-%d")
            mentor_log = body_path('logs', workspace=WORKSPACE_DIR) / "sessions" / today / "mentor.jsonl"
            if mentor_log.exists():
                zf.write(mentor_log, f"nova_body/logs/sessions/{today}/mentor.jsonl")
                backed_up += 1

        size_kb = zip_path.stat().st_size // 1024
        print(f"[backup] Session snapshot: {zip_path.name} ({backed_up} files, {size_kb}KB)")
        _prune_backups(SESSION_BACKUP_DIR, "session.zip", MAX_SESSION_BACKUPS)
        return True

    except Exception as e:
        print(f"[backup] Session snapshot failed: {e}")
        return False


def weekly_backup(force=False):
    today = datetime.now()
    is_sunday = today.weekday() == 6

    if not force and not is_sunday:
        return False

    WEEKLY_BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = today.strftime("%Y-%m-%d")
    zip_path = WEEKLY_BACKUP_DIR / f"{timestamp}_weekly.zip"

    if zip_path.exists() and not force:
        print(f"[backup] Weekly backup already exists for today.")
        return True

    print(f"[backup] Running weekly full backup...")
    backed_up = 0
    skipped = 0

    try:
        with _write_archive(zip_path) as zf:
            for path in sorted(WORKSPACE_DIR.rglob("*")):
                if not path.is_file():
                    continue
                try:
                    rel = path.relative_to(WORKSPACE_DIR)
                    rel_str = str(rel).replace("\\", "/")
                    parts = rel.parts
                except ValueError:
                    continue

                if any(excl in parts for excl in EXCLUDE_DIRS):
                    skipped += 1
                    continue
                if any(rel_str.startswith(sub) for sub in EXCLUDE_SUBPATHS):
                    skipped += 1
                    continue
                board = rel_str == "nova_body/Tasking/tasks"
                image = rel_str.startswith("nova_body/nova_witness/") and path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
                if path.suffix.lower() not in INCLUDE_EXTENSIONS and not (board or image):
                    skipped += 1
                    continue

                zf.write(path, rel_str)
                backed_up += 1

        size_mb = zip_path.stat().st_size / (1024 * 1024)
        print(f"[backup] Weekly backup: {zip_path.name} ({backed_up} files, {size_mb:.1f}MB)")
        _prune_backups(WEEKLY_BACKUP_DIR, "weekly.zip", MAX_WEEKLY_BACKUPS)
        return True

    except Exception as e:
        print(f"[backup] Weekly backup failed: {e}")
        traceback.print_exc()
        return False


def _prune_backups(directory, suffix, keep):
    backups = sorted(directory.glob(f"*{suffix}"))
    if len(backups) > keep:
        for old in backups[:len(backups) - keep]:
            old.unlink()
            print(f"[backup] Pruned old backup: {old.name}")



def run_backup():
    session_snapshot()
    weekly_backup()


def list_backups():
    print("\n=== Session Snapshots ===")
    if SESSION_BACKUP_DIR.exists():
        snapshots = sorted(SESSION_BACKUP_DIR.glob("*session.zip"))
        for s in snapshots[-10:]:
            print(f"  {s.name} ({s.stat().st_size // 1024}KB)")
        if not snapshots:
            print("  None yet.")
    else:
        print("  None yet.")

    print("\n=== Weekly Backups ===")
    if WEEKLY_BACKUP_DIR.exists():
        weeklies = sorted(WEEKLY_BACKUP_DIR.glob("*weekly.zip"))
        for w in weeklies:
            print(f"  {w.name} ({w.stat().st_size / (1024*1024):.1f}MB)")
        if not weeklies:
            print("  None yet.")
    else:
        print("  None yet.")
    print()


def restore_backup(zip_path_str):
    zip_path = Path(zip_path_str)
    if not zip_path.exists():
        print(f"[backup] File not found: {zip_path}")
        return False
    print(f"[backup] Restoring from {zip_path.name}...")
    print(f"[backup] WARNING: This will overwrite current workspace files.")
    confirm = input("[backup] Type YES to confirm: ")
    if confirm.strip() != "YES":
        print("[backup] Restore cancelled.")
        return False
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(WORKSPACE_DIR)
    print(f"[backup] Restore complete.")
    return True


if __name__ == "__main__":
    if "--list" in sys.argv:
        list_backups()
    elif "--restore" in sys.argv:
        idx = sys.argv.index("--restore")
        if idx + 1 < len(sys.argv):
            restore_backup(sys.argv[idx + 1])
        else:
            print("Usage: python nova_sync/backup.py --restore <zip_path>")
    elif "--full" in sys.argv:
        print("Running forced full weekly backup...")
        weekly_backup(force=True)
    else:
        print("Running standard backup (session snapshot + weekly if Sunday)...")
        run_backup()
