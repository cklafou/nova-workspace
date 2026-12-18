# @nova: Unified in-process launcher that brings up Nova's server/UI; called by nova_start.py.
# Last updated: 2026-10-05 21:33:05
"""
NovaLauncher.py  (fixed)
========================
Unified launcher for Project Nova.

Fixes vs previous version:
  - PyInstaller freeze guard (multiprocessing.freeze_support) prevents recursive spawn
  - pywebview failure is caught cleanly and falls back to one browser tab, not 194

Requirements:
  pip install pywebview

Build to Nova.exe:
  pip install pyinstaller
  python build_nova.py
"""
_NOVA_WORKSPACE_ROOT = next((_p for _p in __import__("pathlib").Path(__file__).resolve().parents if (_p / "nova_body" / "nova_paths.py").is_file()), __import__("pathlib").Path(__file__).resolve().parents[2])
__import__("sys").path.append(str(_NOVA_WORKSPACE_ROOT)) if str(_NOVA_WORKSPACE_ROOT) not in __import__("sys").path else None


import multiprocessing
multiprocessing.freeze_support()   # MUST be first — prevents PyInstaller recursive spawn

import sys
import threading
import time
import asyncio
import logging
from pathlib import Path

# ── Resolve paths — works both as plain script and as PyInstaller bundle ──────
if getattr(sys, 'frozen', False):
    # Inside a PyInstaller bundle.
    # sys._MEIPASS is the temp extraction dir; bundled packages live under
    # _MEIPASS/nova_body/ and _MEIPASS/general_tools/ per the spec.
    _MEIPASS = Path(sys._MEIPASS)
    for _p in [str(_MEIPASS / "nova_body"), str(_MEIPASS / "general_tools")]:
        if _p not in sys.path:
            sys.path.insert(0, _p)
    _EXE_DIR = Path(sys.executable).resolve().parent
    # Support two build layouts:
    #   One-file build:  Nova.exe lives directly in workspace root
    #                    => _WS = _EXE_DIR
    #   Directory build: Nova.exe lives at workspace/_build/Nova/Nova.exe
    #                    => _WS = _EXE_DIR.parent.parent
    # Detect by checking whether workspace marker files exist in _EXE_DIR.
    if (_EXE_DIR / "nova_body").exists() or (_EXE_DIR / "general_tools").exists():
        _WS = _EXE_DIR          # one-file, exe is in workspace root
    else:
        _WS = _EXE_DIR.parent.parent  # directory build
else:
    # Plain script: NovaLauncher.py lives at workspace/general_tools/NovaLauncher.py
    _TOOLS = (_NOVA_WORKSPACE_ROOT / 'general_tools')
    _ws_root = _TOOLS.parent
    # Insert in reverse priority order (each insert goes to [0]), so the final
    # sys.path order is: workspace_root, nova_body, general_tools, ...
    # nova_body/ exposes nova_memory/, nova_cortex/, nova_lancedb/ (her hippocampus — moved into her
    # body 2026-07-14; it is a faculty, not a workspace-root utility. sys.path is unchanged, so the
    # import `from nova.memory.memory_indexer import ...` still resolves exactly as before).
    # The two packages are now uniquely named — no collision.
    for _p in [str(_ws_root / "general_tools"), str(_ws_root / "nova_body"), str(_ws_root)]:
        if _p not in sys.path:
            sys.path.insert(0, _p)
    _WS = _TOOLS.parent
    _EXE_DIR = _TOOLS

# Resolve the real workspace before importing body paths, including frozen launchers.
import os as _path_os
_path_os.environ.setdefault("NOVA_WORKSPACE", str(_WS))
sys.path.insert(0, str(_WS / "nova_body"))
from nova_paths import body_path

# ── Logging — always write to workspace/logs/ regardless of frozen/script mode ─
_LOG_DIR = body_path('logs', workspace=_WS)
_LOG_DIR.mkdir(parents=True, exist_ok=True)
_LOG_FILE = _LOG_DIR / "nova_launcher.log"

_handlers = [logging.FileHandler(_LOG_FILE, encoding="utf-8")]
if not getattr(sys, 'frozen', False):
    _handlers.append(logging.StreamHandler())

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=_handlers,
)
log = logging.getLogger("NovaLauncher")
log.info("NovaLauncher starting. frozen=%s  sys.path[0]=%s", getattr(sys, 'frozen', False), sys.path[0])

# Expose the real workspace root so the server resolves workspace paths correctly
# even when running as a frozen bundle where __file__ paths are inside _internal/.
import os as _os
_os.environ.setdefault("NOVA_WORKSPACE", str(_WS))

CHAT_URL  = "http://127.0.0.1:8765"
CHAT_PORT = 8765

try:
    import webview
    WEBVIEW_AVAILABLE = True
except ImportError:
    WEBVIEW_AVAILABLE = False
    log.warning("pywebview not installed — will open in browser. Run: pip install pywebview")


# ── Server runners (in-process, each in its own thread + event loop) ──────────

def run_nova_chat():
    """Start nova_chat FastAPI server in this thread."""
    try:
        import uvicorn
        # ── Runtime-primary boot (the Step 6d flip, landed 2026-06-10 after the live pluck
        # verification). Create THE runtime and install it BEFORE importing the server, so
        # the server attaches to it as a face (one runtime, one bus) instead of lazily
        # creating its own. Construction happens in this same thread either way, so boot
        # behavior is otherwise identical. REVERT = delete the next two lines.
        from nova.runtime.runtime import NovaRuntime; from nova.runtime.runtime import set_shared_runtime
        set_shared_runtime(NovaRuntime())
        log.info("Runtime-primary boot: shared runtime installed before server import (6d flip live).")
        from general_tools.faces.nova_chat.server import app
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        config = uvicorn.Config(app, host="127.0.0.1", port=CHAT_PORT, log_level="warning")
        server = uvicorn.Server(config)
        loop.run_until_complete(server.serve())
    except Exception as e:
        log.error("nova_chat server error: %s", e, exc_info=True)


def wait_for_port(port: int, timeout: float = 60.0, worker_alive=None) -> bool:
    """Poll until the port accepts connections or we time out."""
    import socket
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if worker_alive is not None and not worker_alive():
            return False
        try:
            s = socket.create_connection(("127.0.0.1", port), timeout=0.5)
            s.close()
            return True
        except OSError:
            time.sleep(0.3)
    return False


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print()
    print("=" * 52)
    print("  PROJECT NOVA")
    print("  Starting servers...")
    print("=" * 52)
    print()

    # Start the nova_chat server in a daemon thread (dies with the main process).
    chat_thread = threading.Thread(target=run_nova_chat, daemon=True, name="nova_chat")
    chat_thread.start()

    log.info("Waiting for nova_chat on port %d...", CHAT_PORT)
    # Match the outer controller's 60-second startup allowance; a dead server
    # thread still fails immediately rather than waiting out that allowance.
    if not wait_for_port(CHAT_PORT, worker_alive=chat_thread.is_alive):
        log.error("nova_chat did not become ready before startup ended. Check the Nova tab in the Nova Console.")
        # NO input() here. Since 2026-07-13 this process is spawned with CREATE_NO_WINDOW and its
        # stdout is piped into the Nova Console — there is no console and no usable stdin, so an
        # input() would either hang forever invisibly or raise OSError (which the old
        # `except (RuntimeError, EOFError)` did NOT catch). The error above is already visible in
        # the console's Nova tab; just exit and let nova_start.py handle the failure.
        return

    log.info("Servers ready.")

    # ── LOG RETENTION, ONCE PER BOOT (2026-07-20) ────────────────────────────────────────
    # Nothing in this project had ever rotated a log: nova_launcher.log reached 5.6 MB across
    # a full week, logs/llama/ accumulated a file per day, backups/sessions/ hit 30 zips and
    # climbing. The 07-02 passover even documented a workaround ("grep errors by TODAY's
    # date") instead of a policy.
    #
    # Boot is deliberately the trigger. Both the audit queue and the journal failed as
    # "someone will run it eventually" — a producer with no consumer — and boot is the one
    # moment guaranteed to happen. Rotation is idempotent and took 1.7s on a full workspace,
    # so paying it every start costs nothing.
    #
    # It compresses first and QUARANTINES rather than deletes (JANITORIAL.md), and it never
    # touches logs/sessions, chat_sessions, runtime or events — those are HERS, read by
    # nova/memory/log_reader.py and her indexer. Wrapped because a retention failure must
    # never be able to stop her booting.
    try:
        from nova.runtime.logbook import log_retention as _retention
        _r = _retention.run()
        _n = len(_r.get("gzipped", [])) + len(_r.get("rolled", [])) + len(_r.get("quarantined", []))
        if _n:
            log.info(f"Log retention: {len(_r.get('gzipped',[]))} compressed, "
                     f"{len(_r.get('rolled',[]))} rolled, "
                     f"{len(_r.get('quarantined',[]))} quarantined.")
        if _r.get("errors"):
            log.warning(f"Log retention had {len(_r['errors'])} error(s): {_r['errors'][:3]}")
    except Exception as _e:
        log.warning(f"Log retention skipped ({_e}) — not fatal, boot continues.")

    # ── Launcher-managed window mode ──────────────────────────────────────────
    # When started by NovaStart (nova_start.py), the launcher opens the desktop
    # controller and owns the lifecycle. Here we just keep the
    # in-process servers alive and skip our own (fragile) window step.
    if _os.environ.get("NOVA_NO_WINDOW") == "1":
        log.info("NOVA_NO_WINDOW=1 — window managed by NovaStart; keeping servers alive.")
        try:
            while True:
                time.sleep(3600)
        except (KeyboardInterrupt, SystemExit):
            pass
        return

    # Standalone mode uses the same desktop face as NovaStart.
    try:
        from general_tools.faces.nova_chat.desktop import main as desktop_main
    except ImportError:
        log.warning("Qt WebEngine unavailable; opening the browser fallback.")
    else:
        desktop_main()
        log.info("Nova stopped.")
        return

    # Browser fallback for installations without the desktop dependencies.
    log.info("Opening Nova in the browser...")
    import webbrowser
    webbrowser.open(CHAT_URL)
    try:
        input(f"Nova is running at {CHAT_URL} — Press Enter to stop.")
    except (RuntimeError, EOFError):
        while True:
            time.sleep(60)

    log.info("Nova stopped.")


if __name__ == "__main__":
    main()
