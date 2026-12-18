# Last updated: 2026-10-06 03:19:20
# @nova: Nova's file-sync layer — watchdog file watcher (auto-indexing), GitHub push, Google Drive mirror for Gemini (drive.py), and local backups.
"""
nova_sync -- Nova's file-sync package (watcher, drive mirror, backup).
Re-exports public names from watcher / backup.
Logging lives in nova_logs: `from nova.runtime.logbook.log_writer import log`.
"""
_NOVA_WORKSPACE_ROOT = next((_p for _p in __import__("pathlib").Path(__file__).resolve().parents if (_p / "nova_body" / "nova_paths.py").is_file()), __import__("pathlib").Path(__file__).resolve().parents[3])
__import__("sys").path.append(str(_NOVA_WORKSPACE_ROOT)) if str(_NOVA_WORKSPACE_ROOT) not in __import__("sys").path else None

from general_tools.upkeep.nova_sync.watcher import *  # noqa: F401,F403
from general_tools.upkeep.nova_sync.backup import *  # noqa: F401,F403

__all__ = []  # populated by wildcard imports above

