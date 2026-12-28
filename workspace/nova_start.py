# @nova: Launch the full Nova stack or an explicit chat-only controller without starting her body.
# Last updated: 2026-12-29 03:30:55
"""
nova_start.py  --  Project Nova one-shot launcher / orchestrator
================================================================
Double-click NovaStart.cmd (or, once built, NovaStart.exe) and this script:

  1. Starts llama-server.exe (if it isn't already healthy) with the dual-GPU
     tensor split, logging its output to logs/llama/.
  2. Polls http://127.0.0.1:8080/health until llama-server reports ready.
  3. Starts Nova (general_tools/launch/NovaLauncher.py), which brings up the
     nova_chat (8765) server.
  4. Opens NovaController.exe (or the Qt source). Closing hides it to the tray;
     Quit Nova ends the launcher-owned services in their normal shutdown order.

Everything is logged to logs/launcher/ with timestamps. The console shows a
clean, human-readable step-by-step so you can see exactly what is happening.

This file is also the PyInstaller entry point for NovaStart.exe (see
build_nova_start.cmd).
"""
_NOVA_WORKSPACE_ROOT = next((_p for _p in __import__("pathlib").Path(__file__).resolve().parents if (_p / "nova_body" / "nova_paths.py").is_file()), __import__("pathlib").Path(__file__).resolve().parents[0])
__import__("sys").path.append(str(_NOVA_WORKSPACE_ROOT)) if str(_NOVA_WORKSPACE_ROOT) not in __import__("sys").path else None


import os
import sys
import json          # _grant_clipboard writes Chrome's Preferences so Cole stops
                     # re-authorising copy-paste on every single restart (2026-07-14)
import time
import socket
import signal
import shutil
import threading
import subprocess
import urllib.request
from datetime import datetime
from pathlib import Path

CHAT_ONLY = "--chat-only" in sys.argv or os.environ.get("NOVA_CHAT_ONLY", "").strip().lower() in {"1", "true", "yes"}

_SHUTDOWN = threading.Event()      # set by StopNova.cmd via POST :8799/api/shutdown

# ── Paths ─────────────────────────────────────────────────────────────────────
if getattr(sys, "frozen", False):
    # PyInstaller bundle: the .exe sits in the workspace root.
    WS = Path(sys.executable).resolve().parent
else:
    WS = Path(__file__).resolve().parent

# Resolve the real workspace before importing body paths, including frozen launchers.
import os as _path_os
_path_os.environ.setdefault("NOVA_WORKSPACE", str(WS))
sys.path.insert(0, str(WS / "nova_body"))
from nova_paths import body_path

LLAMA_EXE   = WS / "llama" / "llama-server.exe"
MODEL       = WS / "models" / "qwen3.6" / "Qwen3.6-27B-UD-Q6_K_XL.gguf"   # Qwen 3.6 27B Q6 + MTP (was qwen-27b-q8.gguf, 3.5)
MMPROJ      = WS / "models" / "qwen3.6" / "mmproj-F16.gguf"
NOVA_LAUNCH = WS / 'general_tools/launch/NovaLauncher.py'
WATCHER     = WS / 'general_tools/upkeep/nova_sync/watcher.py'
GUARDIAN    = WS / "_admin" / "nova_guardian.py"
PROMPT_CACHE = WS / "prompt_cache"

LLAMA_PORT = 8080
CHAT_PORT  = 8765
LLAMA_HEALTH = f"http://127.0.0.1:{LLAMA_PORT}/health"
# ── Witness engine (Witness v2, Step 1 — memory/reports/WITNESS_V2_PLAN_2026-08-02.md) ──────
# Her auditor's own small model on its own port, so audits stop queueing behind her voice.
# FAIL-OPEN everywhere: no model / no boot -> warn and continue; her own boot never blocks.
WITNESS_PORT   = 8081
WITNESS_HEALTH = f"http://127.0.0.1:{WITNESS_PORT}/health"
WITNESS_MODELS = WS / "models" / "witness"

LOG_DIR    = body_path('logs', workspace=WS) / "launcher"
LLAMA_LOGS = body_path('logs', workspace=WS) / "llama"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LLAMA_LOGS.mkdir(parents=True, exist_ok=True)
_STAMP   = datetime.now().strftime("%Y-%m-%d")
LOG_FILE = LOG_DIR / f"nova_start-{_STAMP}.log"

# ── Nova Console: one window instead of 4+ popup cmd windows ─────────────────
# Every child is now spawned with CREATE_NO_WINDOW and piped into the hub, which serves the
# buffers over http://127.0.0.1:8799 for BOTH the console app and the Nova Chat widget.
sys.path.insert(0, str(WS / "general_tools"))
try:
    from general_tools.faces.nova_console.hub import LogHub, HUB_PORT
    HUB = LogHub(WS)
except Exception as _hub_e:                      # never let the viewer break the boot
    HUB, HUB_PORT = None, 8799
    print(f"[nova_start] console hub unavailable: {_hub_e}")

CONSOLE_APP = WS / 'general_tools/faces/nova_console/console_app.py'
_NO_WINDOW = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0


def _console_python(py: list) -> list:
    """Swap pythonw.exe -> python.exe for children that SHELL OUT.

    THE BUG THIS FIXES (2026-07-13, third attempt — the first two were wrong):
    NovaStart.cmd now launches this script with pythonw.exe, so `sys.executable` IS pythonw.exe —
    and _pick_python()'s first candidate is [sys.executable]. So the watcher ran under pythonw:
    a GUI binary with NO CONSOLE AT ALL.

    That is why SW_HIDE did nothing. STARTUPINFO.wShowWindow only hides a console that THIS
    process creates — pythonw never creates one. git then creates its own, using git's defaults,
    and gets a fresh VISIBLE window on every call. I had been handing the "stay hidden" instruction
    to a process that was never going to open a window anyway.

    A process that shells out needs a REAL console (hidden) for its children to inherit. pythonw
    can't have one. python.exe can."""
    if sys.platform != "win32" or not py:
        return py
    out = list(py)
    head = Path(out[0])
    if head.name.lower() == "pythonw.exe":
        cons = head.with_name("python.exe")
        if cons.exists():
            out[0] = str(cons)
    return out


def _hidden_console() -> dict:
    """Popen kwargs: give the child ONE REAL BUT HIDDEN console that all its descendants inherit.

    CREATE_NEW_CONSOLE is REQUIRED here, not optional. Without it, a console-less parent leaves the
    child's console allocation up to Windows, and wShowWindow doesn't reliably apply to a console
    the OS auto-allocates. Explicitly creating the console is what makes SW_HIDE mean anything.

    And NOT CREATE_NO_WINDOW: that means "no console AT ALL", which just pushes the problem down a
    generation — silence git, and `git push`'s own children (git-remote-https, the credential
    helper) start flashing instead. Only a real, inherited, hidden console fixes the whole tree."""
    if sys.platform != "win32":
        return {}
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = subprocess.SW_HIDE
    return {"startupinfo": si, "creationflags": subprocess.CREATE_NEW_CONSOLE}


def _hub(stream: str, text: str) -> None:
    if HUB:
        try:
            HUB.write(stream, text)
        except Exception:
            pass


# ── Logging helpers ─────────────────────────────────────────────────────────--
def log(msg: str, level: str = "INFO") -> None:
    line = f"{datetime.now().strftime('%H:%M:%S')} [{level}] {msg}"
    print(line, flush=True)          # no-op under pythonw; harmless
    _hub("launcher", f"[{level}] {msg}")
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def banner(text: str) -> None:
    bar = "=" * 60
    print("\n" + bar + "\n  " + text + "\n" + bar, flush=True)
    _hub("launcher", "── " + text + " ──")


def halt(msg: str) -> None:
    """Replaces input('Press Enter to exit...'). Under pythonw there is no stdin, so an
    input() would hang forever with no window to see it in. Surface the error in the console
    and hold it open so Cole can actually read it."""
    log(msg, "ERROR")
    _hub("launcher", "[ERROR] Boot halted. This window stays open — read the tabs above.")
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        pass


# ── Port / health checks ───────────────────────────────────────────────────--
def port_open(port: int, host: str = "127.0.0.1", timeout: float = 1.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def llama_healthy(timeout: float = 2.0) -> bool:
    try:
        with urllib.request.urlopen(LLAMA_HEALTH, timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False


def witness_healthy(timeout: float = 2.0) -> bool:
    try:
        with urllib.request.urlopen(WITNESS_HEALTH, timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False


# ── GPU detection — choose the tensor split ────────────────────────────────--
def detect_gpu_count() -> int:
    try:
        r = subprocess.run(["nvidia-smi", "-L"], creationflags=_NO_WINDOW, capture_output=True,
                           text=True, timeout=8)
        if r.returncode == 0:
            return len([ln for ln in r.stdout.splitlines() if ln.strip().startswith("GPU ")])
    except Exception as e:
        log(f"nvidia-smi check failed: {e}", "WARN")
    return 0


def build_llama_cmd() -> list:
    """Assemble the llama-server command, adapting to the number of GPUs.
    Built in order so the GPU flags always sit in valid positions."""
    n = detect_gpu_count()
    cmd = [str(LLAMA_EXE),
           "-m", str(MODEL),
           "--mmproj", str(MMPROJ),
           "-ngl", "999"]
    if n >= 2:
        log(f"Detected {n} GPUs -> dual-GPU tensor split 12,28 (4090 + 3090 eGPU)")
        log("Rationale: 4090 also carries mmproj + Python overhead, so it gets the")
        log("           smaller share (30%) to keep ~4-5GB headroom for compute spikes.")
        cmd += ["-ts", "12,28"]
    elif n == 1:
        log("Only 1 GPU detected — the eGPU (3090) is NOT enumerated. The 27B Q8 "
            "model (~28.5GB) will not fit on the 4090 alone (16GB); attempting to "
            "load anyway always ends in CUDA OOM mid-inference. Aborting startup "
            "so the chat host doesn't keep getting 500s from a broken model.", "ERROR")
        log("Fix: check eGPU connection (OCuLink), run nvidia-smi to confirm both "
            "cards visible, then re-run NovaStart.", "ERROR")
        sys.exit(2)
    else:
        log("No GPUs detected via nvidia-smi. Aborting startup — CPU offload of a "
            "27B Q8 model is unworkable for live use.", "ERROR")
        log("Fix: install/restart NVIDIA drivers so nvidia-smi resolves, then re-run.", "ERROR")
        sys.exit(2)
    cmd += ["-c", "65536",               # 32K starved her: the ~24K-token always-on self-model + memory block left negative room for live conversation, so she "forgot what was just said / looped to her first memory". Qwen 3.6 native ctx is 262144, so 64K is free of rope-scaling. MUST match nova_client _truncate_to_context ctx_limit.
            "--parallel", "1",           # one slot → her single conversation gets the FULL 64K window (and frees KV VRAM the idle parallel slots were holding)
            "-fa", "on",
            "--jinja",                       # Qwen 3.6 REQUIRES its chat template applied (do NOT carry over the 3.5 'no --chat-template' rule)
            "--reasoning-format", "deepseek", # parse <think> into reasoning_content (nova_client reads that field) → no </think> leaking into chat
            # MTP DISABLED 2026-07-08: draft-mtp dropped tokens ("going to" -> "going") with the LoRA
            # active — the un-adapted MTP draft head diverges from the LoRA'd model, worse at higher
            # scale. Re-add these two lines to restore ~1.4-2x speculative-decoding speed if desired.
            # "--spec-type", "draft-mtp",
            # "--spec-draft-n-max", "2",
            "--cache-prompt",
            "--slot-save-path", str(PROMPT_CACHE),
            "-b", "2048", "-ub", "1024",
            "--port", str(LLAMA_PORT), "--host", "127.0.0.1"]
    # Nova-core: personality LoRA. The Nova Chat LoRA menu's "equip" writes memory/active_lora.json
    # ({"rel": "models/qwen3.6/<file>.gguf", "scale": W}) to pick WHICH adapter boots and at what
    # weight; absent/invalid -> the v2 default below (so boot is unchanged until you pick one).
    # Rides in the BASE command so any KoELS specialist swap stacks ON TOP of her personality.
    # Conditional on the file existing so a missing adapter never blocks startup (bare base fallback).
    _sel_rel, _sel_scale = "models/qwen3.6/nova_core_v2_e2.gguf", 0.6
    _active = body_path('memory', workspace=WS) / "active_lora.json"
    if _active.exists():
        try:
            import json as _json
            _d = _json.loads(_active.read_text(encoding="utf-8"))
            if _d.get("rel") and (WS / _d["rel"]).exists():
                _sel_rel, _sel_scale = str(_d["rel"]), float(_d.get("scale", 1.0))
        except Exception:
            pass
    _nova_core = WS / _sel_rel
    if _nova_core.exists():
        # This llama build wants ONE arg in "FNAME:SCALE" form (not two args). Use a workspace-
        # relative path (cwd is WS) so the Windows drive-colon (C:\) can't confuse the FNAME:SCALE
        # split — only the scale colon remains.
        _rel = _nova_core.relative_to(WS).as_posix()
        cmd += ["--lora-scaled", f"{_rel}:{_sel_scale}"]
        log(f"Nova-core personality adapter: {_rel}:{_sel_scale}")
    # KoELS: preload a persisted boot --lora set if one exists (koels_lora_args.json = clean arg
    # list; mirrors start_llama_qwen36.cmd's %KOELS_LORA% hook). Absent = Nova-core only.
    _lora_json = body_path('memory', workspace=WS) / "koels_lora_args.json"
    if _lora_json.exists():
        try:
            import json as _json
            cmd += _json.loads(_lora_json.read_text(encoding="utf-8")).get("args", [])
        except Exception:
            pass
    return cmd


# ── Step 1 + 2: llama-server ───────────────────────────────────────────────--
def start_llama() -> subprocess.Popen | None:
    """Use the same reviewed boot files as model restarts and the updater."""
    if llama_healthy():
        log("llama-server already healthy on :%d — reusing it." % LLAMA_PORT)
        return None
    if port_open(LLAMA_PORT):
        log("Something is on :%d but /health is not 200 yet — waiting on it." % LLAMA_PORT)
        return None
    launcher = WS / "start_llama_qwen36.cmd"
    if not launcher.is_file():
        raise RuntimeError(f"Model launcher is missing: {launcher}")
    if sys.platform != "win32":
        raise RuntimeError("The configured Nova model launcher requires Windows.")
    llama_log = LLAMA_LOGS / f"llama-{_STAMP}.log"
    log(f"Starting the configured model through {launcher.name}.")
    with open(llama_log, "a", encoding="utf-8", errors="replace") as stream:
        return subprocess.Popen(["cmd", "/c", str(launcher)], cwd=str(WS),
                                stdout=stream, stderr=subprocess.STDOUT, **_hidden_console())


def wait_for_llama(timeout_s: int = 300, cancelled=None) -> bool:
    banner("Loading the model — this can take a minute for the 27B Q8 weights")
    deadline = time.time() + timeout_s
    dots = 0
    while time.time() < deadline:
        if _SHUTDOWN.is_set() or (cancelled is not None and cancelled()):
            log("Model loading wait cancelled by app shutdown.")
            return False
        if llama_healthy():
            print(flush=True)
            log("llama-server is HEALTHY on :%d" % LLAMA_PORT)
            return True
        dots += 1
        print("  loading model" + "." * (dots % 6) + "      ", end="\r", flush=True)
        time.sleep(2)
    print(flush=True)
    log("llama-server did not become healthy within %ds." % timeout_s, "ERROR")
    return False


# ── Witness engine (:8081) — starts AFTER the main model is resident ─────────
def _find_witness_model():
    """Preferred names first (what fetch_witness_model.cmd downloads), else any GGUF."""
    for name in ("Qwen3.5-4B-UD-Q4_K_XL.gguf", "Qwen3.5-4B-Q4_K_M.gguf"):
        cand = WITNESS_MODELS / name
        if cand.exists():
            return cand
    try:
        for cand in sorted(WITNESS_MODELS.glob("*.gguf")):
            return cand
    except Exception:
        pass
    return None


def build_witness_cmd(model) -> list:
    """Mirrors nova_body/nova_witness/start_witness.cmd (the manual/test path) — keep the
    two in sync, same contract as build_llama_cmd() vs start_llama_qwen36.cmd. Small model,
    CUDA0, thinking off at the server default, NO persona LoRA (the auditor must not
    inherit the priors it audits)."""
    return [str(LLAMA_EXE),
            "-m", str(model),
            "--device", "CUDA0",
            "-ngl", "999",
            "-c", "16384",
            "--parallel", "2",
            "-ctk", "q8_0",
            "-ctv", "q8_0",
            "-fa", "on",
            "--jinja",
            "--chat-template-kwargs", "{\"enable_thinking\":false}",
            "--cache-prompt",
            "-b", "2048",
            "-ub", "512",
            "--port", str(WITNESS_PORT), "--host", "127.0.0.1"]


def start_witness() -> subprocess.Popen | None:
    """FAIL-OPEN: every early return here is a warning, never a halt — the witness engine
    is an upgrade, not a dependency. Called only after wait_for_llama() succeeds so the
    27B's VRAM allocation lands first and the 4B takes what CUDA0 has left."""
    if witness_healthy():
        log("Witness engine already healthy on :%d — reusing it." % WITNESS_PORT)
        return None
    if port_open(WITNESS_PORT):
        log("Something is on :%d but /health is not 200 yet — leaving it be." % WITNESS_PORT, "WARN")
        return None
    model = _find_witness_model()
    if model is None:
        log("No witness model in models/witness — skipping the witness engine (fail-open; "
            "run nova_body/nova_witness/fetch_witness_model.cmd once to add it).", "WARN")
        return None
    wlog = LLAMA_LOGS / f"witness-{_STAMP}.log"
    log(f"Starting witness engine ({model.name}) on :{WITNESS_PORT}. Output -> {wlog.relative_to(WS)}")
    try:
        lf = open(wlog, "a", encoding="utf-8", errors="replace")
        return subprocess.Popen(build_witness_cmd(model), cwd=str(WS), stdout=lf,
                                stderr=subprocess.STDOUT, creationflags=_NO_WINDOW)
    except Exception as e:
        log(f"Could not start the witness engine: {e} — continuing without it.", "WARN")
        return None


def wait_for_witness(timeout_s: int = 90, cancelled=None) -> bool:
    """Non-fatal check-in. The 4B loads in ~10-20s; give it slack, then shrug."""
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if _SHUTDOWN.is_set() or (cancelled is not None and cancelled()):
            return False
        if witness_healthy():
            log("Witness engine is HEALTHY on :%d" % WITNESS_PORT)
            return True
        time.sleep(2)
    log("Witness engine not healthy after %ds — continuing without it (fail-open; "
        "audits stay on the main server until it appears)." % timeout_s, "WARN")
    return False


def stop_witness(proc: subprocess.Popen | None) -> None:
    if proc and proc.poll() is None:
        log("Stopping witness engine...")
        try:
            proc.terminate()
            proc.wait(timeout=10)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass


# ── Pick a Python that actually has Nova's server deps ─────────────────────--
def _pick_python() -> list | None:
    """`py -3` can point at a Python without Nova's deps (uvicorn/fastapi), which
    makes nova_chat fail to start. Probe candidates and return the first that can
    import them, as a command list (e.g. ['py','-3.10']). None if nothing works."""
    cands = []
    if not getattr(sys, "frozen", False):
        cands.append([sys.executable])          # the interpreter running this launcher
    for v in ("3.10", "3.11", "3.12", "3"):
        cands.append(["py", f"-{v}"])
    cands += [["python"], ["python3"]]
    seen = set()
    for c in cands:
        key = tuple(c)
        if key in seen:
            continue
        seen.add(key)
        try:
            r = subprocess.run(c + ["-c", "import uvicorn, fastapi"],
                               creationflags=_NO_WINDOW, capture_output=True, timeout=20)
            if r.returncode == 0:
                return c
        except Exception:
            continue
    return None


# ── Step 3 + 4: Nova ───────────────────────────────────────────────────────--
def _check_controller_mode():
    """Refuse a mode mismatch before starting any children or claiming this controller."""
    if port_open(CHAT_PORT):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{CHAT_PORT}/api/version", timeout=3) as response:
                running_mode = bool(json.load(response).get("chat_only", False))
        except Exception as error:
            raise RuntimeError("Cannot establish the running controller mode; close it before relaunching.") from error
        if running_mode != CHAT_ONLY:
            raise RuntimeError("A controller is already running in a different mode. Quit it before changing modes.")


def start_nova() -> subprocess.Popen | None:
    _check_controller_mode()
    if port_open(CHAT_PORT):
        log("Nova chat server already running on :%d — not starting a second one." % CHAT_PORT)
        return None
    if not NOVA_LAUNCH.exists():
        log(f"NovaLauncher.py not found at {NOVA_LAUNCH}", "ERROR")
        sys.exit(2)
    log("Starting Nova...")
    py = _pick_python()
    if py is None:
        log("No Python with Nova's server deps (uvicorn + fastapi) was found.", "ERROR")
        log("Fix: install them into your Python — e.g.  py -3 -m pip install uvicorn fastapi", "ERROR")
        log("If you have several Pythons, install into the one that already has lancedb / "
            "sentence-transformers (that's the one Nova has been running on).", "ERROR")
        halt("No suitable Python — cannot start Nova.")
        return None
    log(f"Using Python: {' '.join(py)}")
    # NOVA_NO_WINDOW tells NovaLauncher to skip its own window step — we own the
    # app window (Edge/Chrome --app) and the lifecycle from here.
    env = dict(os.environ)
    env["NOVA_NO_WINDOW"] = "1"
    env["NOVA_CHAT_ONLY"] = "1" if CHAT_ONLY else "0"
    env["PYTHONUNBUFFERED"] = "1"        # so its output reaches the console live, not in chunks
    # python.exe (NOT pythonw) + a real-but-hidden console. The chat server shells out constantly —
    # Nova's run_command -> PowerShell -> whatever PowerShell spawns. They all inherit this
    # invisible console instead of each popping a visible one. stdout is still piped to the Console.
    command = _console_python(py) + [str(NOVA_LAUNCH)]
    if CHAT_ONLY:
        # Skip NovaLauncher's runtime-primary boot and body log-retention jobs.
        command = _console_python(py) + ["-m", "uvicorn", "general_tools.faces.nova_chat.server:app",
                   "--app-dir", str(WS), "--host", "127.0.0.1",
                   "--port", str(CHAT_PORT), "--log-level", "warning"]
    proc = subprocess.Popen(command, cwd=str(WS),
                            env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            **_hidden_console())
    if HUB:
        HUB.attach_pipe("nova", proc)
    return proc


# ── App window (Edge/Chrome --app) — reliable, no GUI deps ──────────────────--
_app_profile_dir = None
_BROWSER_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]


APP_PROFILE = ".nova_app_profile"      # ONE profile. Stable. Forever.


def _kill_stale_app_chrome() -> None:
    """Kill any leftover Chrome still holding OUR profile — and nothing else.

    This is the job the throwaway profile was doing. A leftover Chrome on the same profile
    hijacks the --app request and the new process exits instantly, which used to take the
    launcher down with it. The old fix was to use a brand-new profile every launch, which
    dodged the collision — and threw away every permission Cole had ever granted.

    Kill the squatter instead of moving house. Matches ONLY command lines containing our
    profile path, so Cole's real Chrome windows are never touched."""
    if os.name != "nt":
        return
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "
             f"'*{APP_PROFILE}*' " + "} | ForEach-Object { Stop-Process -Id $_.ProcessId "
             "-Force -ErrorAction SilentlyContinue }"],
            capture_output=True, timeout=15)
    except Exception:
        pass


def _grant_clipboard(profile: Path, port: int) -> None:
    """Pre-approve clipboard access for our own origin, in our own profile.

    Cole: "it forces me to allow copy pasting every single time the window restarts."
    Of course it did — every restart was a NEW BROWSER PROFILE, so Chrome had never met
    this page before and asked again, forever.

    With a stable profile the grant would persist on its own after one click. But there is
    no reason to make him click at all: this is his machine, his localhost, his app, asking
    to read a clipboard he owns. So we write the permission into the profile ourselves.
    Setting 1 = ALLOW, scoped to exactly http://127.0.0.1:<port>. Nothing else gets it."""
    try:
        prefs_dir = profile / "Default"
        prefs_dir.mkdir(parents=True, exist_ok=True)
        prefs_file = prefs_dir / "Preferences"

        prefs = {}
        if prefs_file.is_file():
            try:
                prefs = json.loads(prefs_file.read_text(encoding="utf-8"))
            except Exception:
                prefs = {}          # corrupt prefs: rebuild rather than crash the launch

        origin = f"http://127.0.0.1:{port},*"
        allow = {"setting": 1}
        cs = prefs.setdefault("profile", {}).setdefault("content_settings", {})\
                  .setdefault("exceptions", {})
        for perm in ("clipboard", "clipboard_read_write", "notifications"):
            cs.setdefault(perm, {})[origin] = dict(allow)

        prefs_file.write_text(json.dumps(prefs), encoding="utf-8")
    except Exception as e:
        log(f"Could not pre-grant clipboard permission: {e}", "WARN")


def _open_browser_window():
    """Open Nova as a standalone, chromeless app window.

    ── 2026-07-14: ONE profile, kept. ──────────────────────────────────────────────────
    This used to mint a fresh Chrome profile on every single launch (.nova_app_profile_<pid>)
    and delete the old ones. That solved a real problem — a leftover Chrome hijacking the
    --app request — by the crude method of never reusing anything.

    The cost was invisible until Cole named it: every restart was a browser that had never
    seen this page before. Every permission re-asked. Every setting reset. He had to
    re-authorise copy-and-paste, forever, because the app kept getting amnesia.

    Now: one stable profile, and we kill the squatter instead of abandoning the house.
    """
    global _app_profile_dir
    browser = next((p for p in _BROWSER_CANDIDATES if p.exists()), None)
    if not browser:
        log("No Chrome/Edge found for app-window mode. Nova UI is at "
            f"http://127.0.0.1:{CHAT_PORT}", "WARN")
        return None

    # Sweep away the old throwaway profiles (.nova_app_profile_1234). Keep OURS.
    try:
        for old in WS.glob(".nova_app_profile_*"):
            shutil.rmtree(old, ignore_errors=True)
    except Exception:
        pass

    _kill_stale_app_chrome()          # the reason the throwaway profile existed

    _first_launch = not (WS / APP_PROFILE).exists()   # only force a size the very first time
    _app_profile_dir = WS / APP_PROFILE
    _app_profile_dir.mkdir(parents=True, exist_ok=True)
    _grant_clipboard(_app_profile_dir, CHAT_PORT)

    log(f"Opening Nova app window via {browser.name} (persistent profile)")
    args = [str(browser),
            f"--app=http://127.0.0.1:{CHAT_PORT}/?app=1",
            f"--user-data-dir={_app_profile_dir}",
            "--no-first-run", "--no-default-browser-check",
            "--new-window"]
    # ── THE WINDOW OPENS WHERE HE LEFT IT (2026-08-02, Cole: "make it remember the size
    # I make it on each open") ────────────────────────────────────────────────────────────
    # The 07-18 fix trusted Chrome to restore geometry from the persistent profile. It
    # doesn't survive this stack: placement is written on graceful close, and this window
    # dies by taskkill every single night — so Chrome's memory of it was always the stale
    # one. Now WE own it: the page itself reports size+position while he uses it (?app=1
    # → index.html saver → POST /api/app_window → _admin/app_window.json), and every launch
    # passes that back explicitly. His last resize is the next boot's opening shape.
    _geom = None
    try:
        _geom = json.loads((WS / "_admin" / "app_window.json").read_text(encoding="utf-8"))
        _gw, _gh = int(_geom["w"]), int(_geom["h"])
        _gx, _gy = int(_geom["x"]), int(_geom["y"])
        if _gw >= 400 and _gh >= 300:
            args += [f"--window-size={_gw},{_gh}", f"--window-position={_gx},{_gy}"]
            log(f"Window geometry restored: {_gw}x{_gh} at {_gx},{_gy} (his last resize)")
        else:
            _geom = None
    except Exception:
        _geom = None
    if _first_launch and not _geom:
        args.append("--window-size=1500,950")
    try:
        return subprocess.Popen(args)
    except Exception as e:
        log(f"Could not open app window: {e}", "ERROR")
        return None


_app_backend = "native"

def open_app_window():
    """Open the desktop controller; the browser path remains an explicit fallback."""
    global _app_backend
    if os.environ.get("NOVA_UI") == "browser":
        _app_backend = "browser"
        return _open_browser_window()
    desktop = WS / 'general_tools/faces/nova_chat/desktop.py'
    executable = WS / "_build" / "NovaController" / "NovaController.exe"
    if executable.exists() and executable.stat().st_mtime >= desktop.stat().st_mtime:
        log("Opening NovaController.exe. Close hides to tray; Quit Nova shuts down.")
        return subprocess.Popen([str(executable)], cwd=str(WS), creationflags=_NO_WINDOW)
    candidates = [[sys.executable]] if not getattr(sys, "frozen", False) else []
    candidates += [["py", "-3.12"], ["py", "-3"], ["python"]]
    for candidate in candidates:
        try:
            probe = subprocess.run(candidate + ["-c", "from PyQt6.QtWebEngineWidgets import QWebEngineView"],
                                   capture_output=True, timeout=15, creationflags=_NO_WINDOW)
            if probe.returncode:
                continue
            log("Opening Nova desktop controller (Qt). Close hides to tray; Quit Nova shuts down.")
            return subprocess.Popen(candidate + [str(desktop)], cwd=str(WS), creationflags=_NO_WINDOW)
        except (OSError, subprocess.TimeoutExpired) as error:
            log(f"Desktop interpreter unavailable: {error}", "WARN")
    log("Qt WebEngine unavailable. Install PyQt6 and PyQt6-WebEngine; using browser fallback.", "WARN")
    _app_backend = "browser"
    return _open_browser_window()


def _shutdown_nova(proc) -> None:
    """Terminate the NovaLauncher process."""
    if proc and proc.poll() is None:
        try:
            proc.terminate()
            proc.wait(timeout=8)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass


def wait_for_nova(timeout_s: int = 60) -> bool:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if port_open(CHAT_PORT):
            log("Nova chat is UP on http://127.0.0.1:%d" % CHAT_PORT)
            return True
        time.sleep(1)
    log("Nova chat did not come up within %ds — check logs/nova_launcher.log" % timeout_s, "ERROR")
    return False


def stop_llama(proc: subprocess.Popen | None) -> None:
    if proc and proc.poll() is None:
        log("Stopping llama-server...")
        try:
            if sys.platform == "win32":
                subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                               capture_output=True, timeout=10, creationflags=_NO_WINDOW)
            else:
                proc.terminate()
            proc.wait(timeout=10)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass


# ── File watcher (manifest refresh + auto-commit) ──────────────────────────--
def start_watcher() -> subprocess.Popen | None:
    """Launch the file watcher as part of the stack. It regenerates Nova's Body
    Manifest on change (keeping SELF/ current) and auto-commits/pushes the
    workspace. Set NOVA_NO_WATCHER=1 to skip. Runs in its own process group so it
    can be stopped gracefully (avoids leaving a git index.lock)."""
    if os.environ.get("NOVA_NO_WATCHER"):
        log("NOVA_NO_WATCHER set — skipping the file watcher.")
        return None
    if not WATCHER.exists():
        log(f"watcher.py not found at {WATCHER} — skipping.", "WARN")
        return None
    py = _pick_python()
    if py is None:
        log("No suitable Python for the watcher — skipping.", "WARN")
        return None
    log("Starting file watcher (manifest refresh + auto-commit)...")
    # HIDDEN console — NOT CREATE_NO_WINDOW. This is THE fix for the flashing git windows:
    # the watcher shells out to git constantly (auto-commit/push), and git push spawns its own
    # children. With no console they each allocate a visible one. With one hidden console here,
    # the entire git process tree inherits it and nothing is ever drawn. See _hidden_console().
    # CREATE_NEW_PROCESS_GROUP is KEPT — stop_watcher() sends CTRL_BREAK_EVENT so it can finish
    # its git push cleanly instead of leaving a stale .git/index.lock.
    try:
        env = dict(os.environ)
        env["PYTHONUNBUFFERED"] = "1"
        kw = _hidden_console()
        # Merge, don't overwrite: the watcher needs CREATE_NEW_PROCESS_GROUP so stop_watcher() can
        # send CTRL_BREAK and let it finish its git push (otherwise: stale .git/index.lock).
        if sys.platform == "win32":
            kw["creationflags"] = kw.get("creationflags", 0) | subprocess.CREATE_NEW_PROCESS_GROUP
        # python.exe, NOT pythonw: the watcher shells out to git on every commit/push, and git
        # spawns children of its own. It needs a real (hidden) console for them to inherit.
        proc = subprocess.Popen(_console_python(py) + [str(WATCHER)], cwd=str(WS),
                                env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **kw)
        if HUB:
            HUB.attach_pipe("watcher", proc)
        return proc
    except Exception as e:
        log(f"Could not start watcher: {e}", "WARN")
        return None


def start_guardian() -> subprocess.Popen | None:
    """Launch the deterministic watchdog as part of the stack (2026-07-19).

    Cole: "Watchdog should start and end on Nova boot, not be a scheduled task." A
    safety net that needs a human to hang it is not a safety net — and the schtasks
    version sat unpasted all day while she ran unprotected.

    Zero tokens, no LLM: it probes llama /health, checks the loaded adapter is the one
    she is configured to wear, and pings nova_chat. Set NOVA_NO_GUARDIAN=1 to skip.

    Same process-group treatment as the watcher so stop_guardian() can CTRL_BREAK it —
    which matters more here than it looks: on a deliberate StopNova the guardian must
    be gone BEFORE the stack comes down, or it will faithfully observe the shutdown,
    call it an outage, and restart everything Cole just asked to stop."""
    if os.environ.get("NOVA_NO_GUARDIAN"):
        log("NOVA_NO_GUARDIAN set — skipping the guardian.")
        return None
    if not GUARDIAN.exists():
        log(f"nova_guardian.py not found at {GUARDIAN} — skipping.", "WARN")
        return None
    py = _pick_python()
    if py is None:
        log("No suitable Python for the guardian — skipping.", "WARN")
        return None
    log("Starting guardian (llama/adapter/chat watchdog, first check in 5 min)...")
    try:
        env = dict(os.environ)
        env["PYTHONUNBUFFERED"] = "1"
        kw = _hidden_console()
        if sys.platform == "win32":
            kw["creationflags"] = kw.get("creationflags", 0) | subprocess.CREATE_NEW_PROCESS_GROUP
        proc = subprocess.Popen(
            _console_python(py) + [str(GUARDIAN), "--daemon",
                                   "--interval-min", "10", "--startup-grace-s", "300"],
            cwd=str(WS), env=env, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, **kw)
        if HUB:
            HUB.attach_pipe("guardian", proc)
        return proc
    except Exception as e:
        log(f"Could not start guardian: {e}", "WARN")
        return None


def stop_guardian(proc: subprocess.Popen | None) -> None:
    """Stop the guardian FIRST, before the rest of the teardown.

    Order is the whole point. If the stack goes down while this is still watching, it
    sees llama vanish, correctly concludes DOWN, and restarts everything — turning a
    clean shutdown into a fight."""
    if not proc or proc.poll() is not None:
        return
    log("Stopping guardian...")
    try:
        if sys.platform == "win32":
            proc.send_signal(signal.CTRL_BREAK_EVENT)
            try:
                proc.wait(timeout=6)
                return
            except Exception:
                pass
        proc.terminate()
        proc.wait(timeout=6)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def stop_watcher(proc: subprocess.Popen | None) -> None:
    """Stop the watcher gracefully so its observer/git push can finish and it does
    not leave a stale .git/index.lock behind."""
    if not proc or proc.poll() is not None:
        return
    log("Stopping file watcher...")
    try:
        if sys.platform == "win32":
            # CTRL_BREAK triggers watcher.py's KeyboardInterrupt -> observer.stop().
            proc.send_signal(signal.CTRL_BREAK_EVENT)
            try:
                proc.wait(timeout=8)
                return
            except Exception:
                pass
        proc.terminate()
        proc.wait(timeout=8)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


# ── Nova Console: bring the viewer up FIRST, before anything can fail ────────
def start_console() -> subprocess.Popen | None:
    """Start the hub + the console window. Done before llama/Nova so that if the boot dies
    early, the failure is VISIBLE (there are no cmd windows to fall back on any more)."""
    if not HUB:
        return None
    HUB.add_stream("launcher", "Launcher")
    HUB.add_stream("llama",    "llama-server")
    HUB.add_stream("nova",     "Nova")
    HUB.add_stream("watcher",  "Watcher")
    try:
        HUB.serve(HUB_PORT)
        # llama is TAILED, not piped: LlamaControl restarts it out of band (LoRA equip /
        # Full Restart), which would kill a pipe. Tailing the log dir survives that.
        if not CHAT_ONLY:
            HUB.tail_file("llama", LLAMA_LOGS, "*.log")
        log(f"Console hub on http://127.0.0.1:{HUB_PORT}")
    except Exception as e:
        log(f"Console hub failed to start: {e}", "WARN")
        return None
    try:
        HUB.publish()      # after the bind, so a second launch never replaces a live credential
    except Exception as e:
        log(f"Console and Nova on/off controls are unavailable; their credential was not saved: {e}", "WARN")

    if not CONSOLE_APP.exists():
        log("console_app.py missing — running headless (logs still in logs/).", "WARN")
        return None
    # pythonw = GUI process with no console of its own.
    pyw = Path(sys.executable).with_name("pythonw.exe")
    exe = [str(pyw)] if pyw.exists() else [sys.executable]
    try:
        return subprocess.Popen(exe + [str(CONSOLE_APP)], cwd=str(WS),
                                creationflags=_NO_WINDOW)
    except Exception as e:
        log(f"Could not open Nova Console: {e}", "WARN")
        return None


def _set_controller_mode(chat_only):
    global CHAT_ONLY
    CHAT_ONLY = bool(chat_only)
    os.environ["NOVA_CHAT_ONLY"] = "1" if CHAT_ONLY else "0"


def _wait_controller_mode(chat_only, timeout_s=60, cancelled=None):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline and not _SHUTDOWN.is_set():
        if cancelled is not None and cancelled():
            return False
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{CHAT_PORT}/api/version", timeout=2) as response:
                if json.load(response).get("chat_only") is bool(chat_only):
                    return True
        except Exception:
            pass
        time.sleep(0.5)
    return False


def _verify_service_ports_closed(timeout_s=12):
    deadline = time.monotonic() + timeout_s
    while True:
        busy = [port for port in (CHAT_PORT, LLAMA_PORT, WITNESS_PORT) if port_open(port)]
        if not busy:
            return
        if time.monotonic() >= deadline:
            raise RuntimeError(f"Services still listening on {busy}; refusing to start another generation.")
        time.sleep(0.25)


def _stop_mode_model(proc, *, witness=False):
    (stop_witness if witness else stop_llama)(proc)
    # A model restarted from Services has a different process handle. Stop its exact
    # port and batch launcher too; never kill llama-server processes by global name.
    from nova.runtime.model.model_server import LlamaControl
    control = LlamaControl(WS, port=WITNESS_PORT if witness else LLAMA_PORT,
                           launcher="nova_body/nova_witness/start_witness.cmd" if witness else "start_llama_qwen36.cmd")
    result = control.stop()
    if not result.get("ok"):
        raise RuntimeError(result.get("error") or "Model stop failed")


def _stop_mode_worker(proc):
    listening = port_open(CHAT_PORT)
    owned_live = proc is not None and proc.poll() is None
    if listening and not owned_live:
        raise RuntimeError("This launcher does not own the controller worker; restart the app before changing mode.")
    if listening:
        request = urllib.request.Request(
            f"http://127.0.0.1:{CHAT_PORT}/api/nova/quiesce", data=b"{}", method="POST",
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                result = json.load(response)
            if result.get("ok") is not True or result.get("stopped") is not True:
                raise RuntimeError(result.get("error") or "The controller did not acknowledge graceful cleanup.")
        except Exception as error:
            raise RuntimeError(f"Controller cleanup failed; its worker was preserved: {error}") from error
    _shutdown_nova(proc)


def _configure_nova_mode(services, console_proc, app_proc=None):
    """Wire a mutable service set into the surviving launcher/hub; the app is never replaced."""
    if not HUB:
        return
    from general_tools.faces.nova_console.lifecycle import NovaServiceSwitch

    def cancelled():
        # Qt Quit exits this owned process. Browser launchers can hand off to another
        # process, so their initial PID is not evidence that the window closed.
        if app_proc is not None and _app_backend == "qt" and app_proc.poll() is not None:
            _SHUTDOWN.set()
        return _SHUTDOWN.is_set()

    def publish():
        HUB.pids = [proc.pid for proc in [*services.values(), console_proc] if proc is not None] + [os.getpid()]

    switch = NovaServiceSwitch(services,
        start={"llama": start_llama, "witness": start_witness, "nova": start_nova,
               "watcher": start_watcher, "guardian": start_guardian},
        stop={"guardian": stop_guardian, "watcher": stop_watcher, "nova": _stop_mode_worker,
              "llama": _stop_mode_model, "witness": lambda proc: _stop_mode_model(proc, witness=True)},
        verify_down=_verify_service_ports_closed, set_mode=_set_controller_mode,
        wait_model=lambda: wait_for_llama(cancelled=cancelled),
        wait_worker=lambda mode: _wait_controller_mode(mode, cancelled=cancelled),
        wait_witness=lambda: wait_for_witness(cancelled=cancelled),
        publish=publish, cancelled=cancelled)
    switch.chat_only = CHAT_ONLY

    def apply_mode(chat_only):
        # Recheck after the acknowledgement grace, immediately before process teardown.
        # Killing an updater thread could strand a paid GPU pod, so an unknown state is a refusal.
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{CHAT_PORT}/api/updater/jobs", timeout=3) as response:
                running = [job for job in json.load(response) if job.get("state") in ("queued", "running")]
        except Exception as error:
            raise RuntimeError("Could not verify updater jobs; no services were changed.") from error
        if running:
            raise RuntimeError("An updater job is running; wait for it to finish before changing Nova's mode.")
        log("Switching Nova " + ("off" if chat_only else "on") + "; preserving the app window.")
        result = switch(chat_only)
        log(result.get("error") or ("Nova is off; controller remains open." if chat_only else "Nova is ready."))
        return result

    HUB.configure_nova(CHAT_ONLY, apply_mode)
    publish()


def _poll_nova_mode():
    if HUB and not _SHUTDOWN.is_set():
        HUB.process_nova_request()


def _wait_for_process(proc, current=None):
    """Keep the owning launcher responsive to its lifecycle hub."""
    while not _SHUTDOWN.wait(0.25):
        watched = current() if current is not None else proc
        if watched is None or watched.poll() is not None:
            return
        _poll_nova_mode()


def _watch_for_shutdown() -> None:
    def watch():
        while not _SHUTDOWN.wait(0.25):
            if HUB and HUB.lifecycle_ready():
                log("Launcher lifecycle request accepted; beginning teardown.")
                _SHUTDOWN.set()
                return
    threading.Thread(target=watch, name="shutdown-watch", daemon=True).start()


def _relaunch_after_shutdown() -> None:
    # A busy port means teardown was incomplete. Do not launch a second generation.
    ports = (CHAT_PORT, 8799) if CHAT_ONLY else (CHAT_PORT, 8080, 8081, 8799)
    busy = [port for port in ports if port_open(port)]
    if busy:
        log(f"Restart failed: services still listening on {busy}. No replacement launched.", "ERROR")
        return
    command = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, str(Path(__file__).resolve())]
    if CHAT_ONLY:
        command.append("--chat-only")
    try:
        child = subprocess.Popen(command, cwd=str(WS), creationflags=_NO_WINDOW)
        log(f"Replacement launcher started: PID {child.pid}.")
    except Exception as error:
        log(f"Restart failed: {error}", "ERROR")


# ── Main ───────────────────────────────────────────────────────────────────--
def main() -> None:
    _check_controller_mode()
    console_proc = start_console()
    banner("PROJECT NOVA  --  one-click launcher")
    log(f"Workspace: {WS}")

    llama_proc = witness_proc = None
    if CHAT_ONLY:
        log("Chat-only mode: Nova model, witness, autonomy, watcher and guardian stay off.")
    else:
        llama_proc = start_llama()
        if not wait_for_llama():
            halt("Aborting: model not ready. See the llama-server tab for why.")
            return
        # The witness loads after the main model is resident (VRAM order matters).
        witness_proc = start_witness()

    nova_proc = start_nova()
    if not wait_for_nova():
        log("Proceeding to open the app window anyway; it may show a connection error.", "WARN")

    if witness_proc is not None:
        wait_for_witness()

    app_proc = open_app_window()
    watcher_proc = None if CHAT_ONLY else start_watcher()
    guardian_proc = None if CHAT_ONLY else start_guardian()

    services = {"llama": llama_proc, "witness": witness_proc, "nova": nova_proc,
                "watcher": watcher_proc, "guardian": guardian_proc}
    _configure_nova_mode(services, console_proc, app_proc)

    # Publish our process tree so the console's stray-window janitor can tell "a console Nova
    # spawned" from "a terminal Cole opened". It only ever hides windows whose ancestry reaches
    # one of these PIDs — it must never touch a window that isn't ours.
    if HUB:
        HUB.pids = [p.pid for p in (llama_proc, witness_proc, nova_proc, watcher_proc, console_proc)
                    if p is not None] + [os.getpid()]

    # StopNova.cmd can now ask for a CLEAN teardown instead of blunt-force killing the watcher.
    _watch_for_shutdown()

    banner(("Nova Chat is running; Nova is disabled." if CHAT_ONLY else "Nova is running.")
           + " Use Quit Nova from the app/tray to shut down.")

    # Own the lifecycle: block on the app window; clean up when it closes.
    try:
        if app_proc is not None:
            _t0 = time.time()
            _wait_for_process(app_proc)
            if _SHUTDOWN.is_set():
                log("Nova app window closed by StopNova.")
            elif _app_backend == "browser" and time.time() - _t0 < 5:
                # The browser process exited almost immediately — it handed the
                # window off to another instance, so the window is actually still
                # open. Do NOT shut down; keep Nova alive and wait on the server.
                log("App window handed off to an existing browser — keeping Nova alive. "
                    "Run StopNova.cmd (or use the Console tray) to stop Nova.", "WARN")
                if services["nova"] is not None:
                    _wait_for_process(services["nova"], current=lambda: services["nova"])
                else:
                    # Break on StopNova too — there is no launcher window to Ctrl+C any more.
                    while port_open(CHAT_PORT) and not _SHUTDOWN.is_set():
                        _poll_nova_mode()
                        time.sleep(0.25)
            else:
                log("Nova app window closed.")
        elif services["nova"] is not None:
            _wait_for_process(services["nova"], current=lambda: services["nova"])
        else:
            while not _SHUTDOWN.wait(1):
                _poll_nova_mode()
                if not port_open(CHAT_PORT):
                    log("Nova chat port closed — exiting.")
                    break
    except KeyboardInterrupt:
        log("Interrupted by user.")
    finally:
        # Guardian FIRST — before anything it watches goes down. Otherwise it observes
        # our own shutdown, correctly calls it an outage, and restarts the stack Cole
        # just asked to stop.
        stop_guardian(services["guardian"])
        stop_watcher(services["watcher"])
        # A model restarted from Services has a different PID than llama_proc.
        # Ask its runtime controller to stop that replacement before closing the host.
        if not CHAT_ONLY and port_open(8080) and (services["llama"] is None or services["llama"].poll() is not None):
            try:
                request = urllib.request.Request("http://127.0.0.1:8765/api/llama/stop", data=b"{}", method="POST")
                with urllib.request.urlopen(request, timeout=15) as response:
                    result = json.load(response)
                if not result.get("ok"):
                    log(f"Replacement model stop failed: {result}", "WARN")
            except Exception as error:
                log(f"Replacement model stop failed: {error}", "WARN")
        _shutdown_nova(services["nova"])
        _shutdown_nova(app_proc)
        stop_llama(services["llama"])
        stop_witness(services["witness"])
        # The persistent UI profile survives shutdown.
        log("Shutdown complete.")
        # Console viewer last, so the shutdown lines above are actually visible in it.
        try:
            if HUB:
                time.sleep(1.5)
                HUB.shutdown()
            if console_proc and console_proc.poll() is None:
                console_proc.terminate()
                console_proc.wait(timeout=8)
        except Exception:
            pass

    if HUB and HUB._restart_req:
        _relaunch_after_shutdown()


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:
        import traceback
        log(f"Fatal launcher error: {e}", "ERROR")
        for _ln in traceback.format_exc().splitlines():
            _hub("launcher", _ln)
        halt("Launcher crashed — traceback is in the Launcher tab.")
