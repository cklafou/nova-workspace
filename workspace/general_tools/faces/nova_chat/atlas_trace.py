# Last updated: 2026-12-29 00:34:25
# @nova: Observe selected in-process Nova function entries for the local Atlas without capturing call data.
"""A short-lived listener on Python 3.12+. No global profiler, arguments, return values or persisted events."""
from collections import deque
import secrets
import contextvars
import sys
import threading
import time
from pathlib import Path
from types import CodeType, FunctionType

ROOT = Path(__file__).resolve().parents[3]
# Exclude collaboration, UI assets, credential handling, Atlas itself and every private store.
CHAT = {"server", "response_events", "lifecycle", "voice_control", "session_manager", "transcript", "console_proxy"}
BODY = {"acting", "checking", "context", "creating", "gateway", "memory", "runtime", "senses", "thinking"}
SKIP = {"_auth_gate", "_chat_only_blocks", "_auth_token", "_auth_token_path", "_ws_root", "_log_access",
        "atlas_events", "shutdown_event", "startup_event", "_remote_path_allowed", "pending"}
background = contextvars.ContextVar("atlas_background", default=False)

def _unwrap(fn, seen):
    if type(fn) is not FunctionType or id(fn) in seen:
        return
    seen.add(id(fn))
    yield fn
    for cell in fn.__closure__ or ():
        try:
            member = cell.cell_contents
        except ValueError:
            continue
        if type(member) is FunctionType:
            yield from _unwrap(member, seen)


def _selected(name):
    package = "general_tools.faces.nova_chat."
    return ((name.startswith(package) and name[len(package):] in CHAT)
            or (name.startswith("nova.") and name.split(".")[1] in BODY))


def _functions(module):
    seen = set()
    for value in tuple(vars(module).values()):
        if type(value) is FunctionType:
            yield from _unwrap(value, seen)
        elif type(value) is type and value.__module__ == module.__name__:
            for method in tuple(vars(value).values()):
                if isinstance(method, (staticmethod, classmethod)):
                    method = method.__func__
                if type(method) is property:
                    for fn in (method.fget, method.fset, method.fdel):
                        yield from _unwrap(fn, seen)
                else:
                    yield from _unwrap(method, seen)


def _codes(code):
    # Access logs run outside request context. They are transport noise, even for Atlas polls.
    if code.co_name in SKIP or code.co_qualname.startswith("_TeeStream."):
        return
    yield code
    for value in code.co_consts:
        if type(value) is CodeType:
            yield from _codes(value)


def project_codes():
    """Map only already-loaded, ordinary modules. Never import project code for the observer."""
    for name, module in tuple(sys.modules.items()):
        if not _selected(name) or module is None:
            continue
        file = getattr(module, "__file__", None)
        if not file:
            continue
        path = Path(file)
        try:
            relative = path.relative_to(ROOT).as_posix()
        except ValueError:
            continue
        if not relative.startswith(("general_tools/faces/nova_chat/", "nova_body/nova/")):
            continue
        for function in _functions(module):
            if function.__module__ != name or Path(function.__code__.co_filename) != path:
                continue
            for code in _codes(function.__code__):
                yield code, "workspace/" + relative


class CallWindow:
    def __init__(self, sources=project_codes, *, ttl=7, capacity=384):
        self.sources, self.ttl = sources, ttl
        self.lock = threading.RLock()
        self.events = deque(maxlen=capacity)
        self.tool = None
        self.seq = 0
        self.epoch = ""
        self.codes = {}
        self.counts = {}
        self.limited = 0
        self.until = 0
        self.timer = None

    def _entry(self, code, offset):
        # A monitor must never change whether Nova's operation succeeds.
        try:
            with self.lock:
                path = self.codes.get(code)
                if not path or self.tool is None or time.monotonic() >= self.until:
                    return
                count = self.counts.get(code, 0)
                if count >= 12:
                    self.limited += 1
                    return
                self.counts[code] = count + 1
                caller = sys._getframe(1).f_back
                source = self.codes.get(caller.f_code, "") if caller else ""
                self.seq += 1
                self.events.append({"seq": self.seq, "at": int(time.time()*1000), "kind": "call",
                                    "from": source, "to": path, "symbol": code.co_qualname[:140],
                                    "line": code.co_firstlineno, "callerLine": caller.f_lineno if source else 0,
                                    "caller": caller.f_code.co_qualname[:140] if source else "",
                                    "background": background.get()})
        except BaseException:
            return

    def _expire(self):
        with self.lock:
            remaining = self.until - time.monotonic()
            if remaining <= 0:
                self.close()
            elif self.tool is not None:
                self.timer = threading.Timer(remaining, self._expire)
                self.timer.daemon = True
                self.timer.start()

    def close(self):
        with self.lock:
            if self.timer:
                self.timer.cancel()
                self.timer = None
            if self.tool is not None:
                monitor = sys.monitoring
                tool, self.tool = self.tool, None
                for code in self.codes:
                    monitor.set_local_events(tool, code, 0)
                monitor.register_callback(tool, monitor.events.PY_START, None)
                monitor.free_tool_id(tool)
            self.codes.clear()
            self.counts.clear()
            self.limited = 0
            self.events.clear()
            self.until = 0

    def poll(self, after=0, epoch=""):
        """Arm only while a local reader is listening. New observers never receive earlier events."""
        monitor = getattr(sys, "monitoring", None)
        if monitor is None:
            return {"state": "unsupported", "events": []}
        with self.lock:
            now = time.monotonic()
            if self.tool is not None and now >= self.until:
                self.close()
            try:
                if self.tool is None:
                    for slot in (3, 4):
                        try:
                            monitor.use_tool_id(slot, "nova.observatory")
                        except ValueError:
                            continue
                        self.tool = slot
                        break
                    if self.tool is None:
                        return {"state": "busy", "events": []}
                    self.epoch, self.seq = secrets.token_hex(8), 0
                    monitor.register_callback(self.tool, monitor.events.PY_START, self._entry)
                for code, path in self.sources():
                    if code not in self.codes:
                        self.codes[code] = path
                        if not code.co_name.startswith("<"):
                            monitor.set_local_events(self.tool, code, monitor.events.PY_START)
                self.counts.clear()
                self.until = time.monotonic() + self.ttl
                if self.timer is None:
                    self._expire()
                fresh = epoch != self.epoch or after > self.seq
                rows = [] if fresh else [row for row in self.events if row["seq"] > after]
                limited, self.limited = self.limited, 0
                return {"state": "online", "epoch": self.epoch, "cursor": self.seq,
                        "dropped": max(0, self.seq-after-len(rows)) if not fresh else 0,
                        "events": rows, "functions": sum(not c.co_name.startswith("<") for c in self.codes),
                        "limited": limited}
            except Exception:
                self.close()
                return {"state": "unavailable", "events": []}


calls = CallWindow()


def snapshot(request, fingerprints, chat_only):
    """The local desktop is the sole browser-facing relay. This endpoint accepts native clients only."""
    from starlette.responses import JSONResponse
    headers = request.headers
    if (not request.client or request.client.host not in {"127.0.0.1", "::1", "::ffff:127.0.0.1"}
            or headers.getlist("x-nova-atlas") != ["1"] or "origin" in headers or "sec-fetch-site" in headers):
        return JSONResponse({}, 403)
    after = request.query_params.get("after", "0")
    epoch = request.query_params.get("epoch", "")
    if not after.isascii() or not after.isdecimal() or len(after) > 18 or len(epoch) > 32:
        return JSONResponse({}, 400)
    result = calls.poll(int(after), epoch)
    result["chatOnly"] = chat_only
    targets = {row[k] for row in result["events"] for k in ("from", "to") if row[k]}
    result["boot"] = {path: fingerprints[path[10:]]["sha256"] for path in targets
                      if "sha256" in fingerprints.get(path[10:], {})}
    return JSONResponse(result, headers={"Cache-Control": "no-store"})
