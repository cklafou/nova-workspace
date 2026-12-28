# @nova: Operate Cole's primary Windows desktop through Nova's regular tools during an explicit local sharing session.
# Last updated: 2026-12-29 07:06:20
"""No background capture. Stop, handoff and the emergency key invalidate in-flight work."""
import io
import json
import sys
import threading
import time

from nova.acting.tool_results import ToolResult
from nova.acting.computer import change, viewport
from nova.runtime.operations import current_operation, current_phase

ENV = {"backend": "windows", "target": "windows_host", "display": "primary"}
_lock = threading.Lock()
_driver = threading.Lock()
_session = None
_last_view = None
_last_frame = change.LastFrame()  # kept and dropped under _lock, together with the sharing session


def status():
    with _lock:
        return {"available": sys.platform == "win32", "enabled": _session is not None,
                "display": "primary", "stop": "Ctrl+Alt+F12 or Stop sharing Windows"}


def _monitor(session, user32):
    while not session.wait(.04):
        if all(user32.GetAsyncKeyState(k) & 0x8000 for k in (0x11, 0x12, 0x7B)):
            revoke(session)
            return


def revoke(only=None):
    global _session, _last_view
    with _lock:
        if _session is not None and (only is None or only is _session):
            _session.set()
            _session = _last_view = None
            _last_frame.forget()


def share(enabled):
    global _session
    if enabled is False:
        revoke()
    elif enabled is True and sys.platform == "win32":
        import ctypes
        import pyautogui
        import win32gui
        from PIL import ImageGrab
        if tuple(pyautogui.position()) in pyautogui.FAILSAFE_POINTS:
            raise ValueError("Pointer is in a fail-safe corner. Move it away before sharing.")
        with _lock:
            if _session is None:
                session = threading.Event()
                threading.Thread(target=_monitor, args=(session, ctypes.windll.user32),
                                 name="NovaWindowsStop", daemon=True).start()
                _session = session
    else:
        raise ValueError("Sharing requires Windows and an explicit boolean.")
    return status()


def _check(session, operation):
    if session is None or session.is_set():
        raise PermissionError("Windows sharing is off. Cole can enable it in NovaChat controls.")
    if operation is None or operation.cancel.is_set() or current_phase.get() != "interactive":
        raise PermissionError("Windows access requires active interactive work.")


class Desktop:
    def __init__(self):
        import ctypes
        import pyautogui
        import win32gui
        from PIL import ImageGrab
        self.api, self.gui, self.grab = pyautogui, win32gui, ImageGrab.grab
        self.user32 = ctypes.windll.user32
        self.user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))

    def focus(self):
        return self.gui.GetForegroundWindow()

    def size(self):
        return tuple(self.api.size())

    def windows(self):
        found = []
        def add(handle, _):
            if self.gui.IsWindowVisible(handle):
                title = self.gui.GetWindowText(handle)
                if title:
                    found.append({"id":handle, "title":title[:120], "active":handle == self.focus()})
        self.gui.EnumWindows(add, None)
        return found[:60]

    def switch(self, window_id):
        viewport.visible_window(window_id, self.windows())
        if self.gui.IsIconic(window_id):
            self.gui.ShowWindow(window_id, 9)
        if self.focus() == window_id:
            return
        try:
            self.gui.SetForegroundWindow(window_id)
        except OSError:
            pass
        except Exception as exc:
            if type(exc).__module__ != "pywintypes":
                raise
        if self.focus() != window_id:
            # The OS returned and we checked the foreground. A refused focus is a
            # known outcome, even if a minimized window was restored first.
            raise PermissionError("Windows did not grant focus. Look, then click the window or its taskbar button.")


def _act(desk, action, params, check, seen):
    api = desk.api

    def ready():
        check()
        viewport.require_same_view(seen, (desk.focus(), desk.size()))

    check()
    if action == "windows":
        return json.dumps(desk.windows())
    if action == "focus":
        desk.switch(params.get("window_id"))
        return "Windows foreground verified. Look again before input."
    ready()
    if action in ("move", "click", "double_click", "triple_click"):
        pos = params["x"], params["y"]
        if action == "move":
            api.moveTo(*pos)
        else:
            button = {1:"left", 2:"middle", 3:"right"}[params.get("button", 1)]
            api.click(*pos, clicks={"double_click": 2, "triple_click": 3}.get(action, 1), button=button)
    elif action == "drag":
        a, b = (params["x1"], params["y1"]), (params["x2"], params["y2"])
        api.moveTo(*a)
        ready()
        api.mouseDown()
        try:
            for n in range(1, 21):
                ready()
                api.moveTo(*(round(x + (y-x)*n/20) for x,y in zip(a,b)), _pause=False)
                time.sleep(.018)
        finally:
            # Native release remains available even after PyAutoGUI's corner fail-safe.
            desk.user32.mouse_event(4, 0, 0, 0, 0)
    elif action == "scroll":
        count, up = params.get("clicks", 3), params.get("up", False)
        # PyAutoGUI hands this number to Windows as it is, and one notch of the wheel is 120. "3" moved nothing.
        for _ in range(count):
            ready()
            api.scroll(120 if up else -120, _pause=False)
            time.sleep(.02)
    elif action == "type_text":
        text = params.get("text")
        if not isinstance(text, str) or not text or len(text)>2000 or not text.isascii():
            raise viewport.InvalidInput("Use 1 to 2000 ASCII characters. Use file tools for Unicode source.")
        for c in text:
            ready()
            api.write(c, _pause=False)
            time.sleep(.012)
    elif action == "key":
        keys = str(params.get("combo", "")).lower().split("+")
        if len(keys)>5 or any(not k or k not in api.KEYBOARD_KEYS for k in keys):
            raise viewport.InvalidInput("Use a key or combo such as ctrl+s.")
        held = []
        try:
            for k in keys:
                ready()
                api.keyDown(k, _pause=False)
                held.append(k)
        finally:
            for k in reversed(held):
                try:
                    api.keyUp(k, _pause=False)
                except api.FailSafeException:
                    # Release modifiers even when the pointer has reached a fail-safe corner.
                    api.platformModule._keyUp(k)
                    revoke()
    else:
        raise viewport.InvalidInput("Use windows, focus, click, double_click, triple_click, move, drag, scroll, key or type_text.")
    done = action if action != "scroll" else "scroll " + ("up" if params.get("up") else "down")
    return f"Windows input dispatched ({done}). Use computer_look to verify the effect."


def _wait(args, handoff):
    """Wait for a change on Windows. Sharing, handoff and Stop are checked at every sample, always for one session."""
    seconds, crop, problem = change.request(args)
    if problem:
        return ToolResult(problem, status="failed", environment=ENV)
    operation = current_operation.get()
    with _lock:
        session, seen = _session, _last_frame.last(operation, crop)

    def check():
        _check(session, operation)
        if handoff()["owner"] != "nova":
            raise PermissionError("Cole has taken control.")

    def sample():
        with _driver:
            check()
            desk = Desktop()
            focus, size = desk.focus(), desk.size()
            if not focus:
                raise PermissionError("No foreground window. Check if the Windows session is locked or asleep.")
            image = desk.grab()
            check()
            if desk.focus() != focus or desk.size() != size:
                raise PermissionError("Windows focus or size changed during sample. Look again.")
            if image.size != size:
                raise PermissionError(f"Windows capture size {image.size} differs from desktop {size}.")
            return image

    try:
        check()
        before, moved, waited = change.wait(seen, seconds, crop, sample,
                                            lambda pause: operation.cancel.wait(pause) or session.is_set())
        check()
    except PermissionError as exc:
        stopped = (session is not None and session.is_set()) or bool(operation and operation.cancel.is_set())
        return ToolResult(str(exc), environment=ENV, status="cancelled" if stopped else "refused")
    except (OSError, ValueError) as exc:
        return ToolResult(f"Could not watch the Windows desktop. {exc}", status="failed", environment=ENV)
    if not moved:
        return ToolResult(change.unchanged(seconds, crop, seen is not None), environment={**ENV, "watch": "unchanged"})
    return call("computer_look", {"crop": crop} if crop else {}, handoff, session=session,
                note=change.report(before, crop, waited, seen is not None))


def call(tool, args, handoff, *, session=None, note=None):
    """`session` pins work that began under one sharing session to that session."""
    global _last_view
    from nova.acting.computer.tools import capture
    if tool == "computer_status":
        return ToolResult(json.dumps({**status(), "control":handoff()}), environment=ENV)
    if tool == "computer_watch" and "until_change" in args:
        return _wait(args, handoff)
    if session is None:
        with _lock:
            session = _session
    operation = current_operation.get()

    def check():
        _check(session, operation)
        if handoff()["owner"] != "nova":
            raise PermissionError("Cole has taken control.")

    try:
        with _driver:
            check()
            desk = Desktop()
            if tool in ("computer_look", "computer_watch"):
                with _lock:
                    _last_view = None
                focus = desk.focus(), desk.size()
                if not focus[0]:
                    raise PermissionError("No foreground window. Check if the Windows session is locked or asleep.")
                def look():
                    check()
                    image = desk.grab()
                    check()
                    if image.size != focus[1]:
                        raise PermissionError(f"Windows capture size {image.size} differs from desktop {focus[1]}.")
                    if desk.focus() != focus[0]:
                        raise PermissionError("Windows focus changed during capture. Look again.")
                    buf = io.BytesIO()
                    image.save(buf, "PNG")
                    return buf.getvalue()
                shown = []
                result = capture(look, ENV, args, single=tool == "computer_look", private=True, note=note,
                                 shown=shown, again=_last_frame.same_part(operation, args.get("crop")))
                check()
                with _lock:
                    if _session is not session or session.is_set() or operation.cancel.is_set():
                        return ToolResult("Windows observation stopped.", status="cancelled", environment=ENV)
                    if result.ok:
                        _last_view = (focus, result.environment, operation.id)
                        _last_frame.keep(operation, shown[-1], args.get("crop"))
                return result
            if tool != "computer_action":
                return ToolResult("Host shell uses run_command. computer_exec is guest only.",
                                  status="refused", environment=ENV)
            seen, view, owner = _last_view or (None, None, None)
            if owner != operation.id:
                seen = view = None
            params = viewport.parameters(args, view)
            if args.get("action") == "focus":
                # Restoring a minimized window can change geometry even on refusal.
                with _lock:
                    _last_view = None
            action = args.get("action")

            def peek():
                try:  # only feedback; it never changes what is reported about the input itself
                    check()
                    image = desk.grab()
                    check()
                    return image.convert("L")
                except Exception:
                    return None

            seen_input = action in change.INPUT_ACTIONS
            if seen_input:
                viewport.require_same_view(seen, (desk.focus(), desk.size()))
            before = peek() if seen_input else None
            message, box = _act(desk, action, params, check, seen), None
            if seen_input:
                check()
                what, box = change.effect(before, peek, operation.cancel.wait)
                message = message.replace(" Use computer_look", what + " Use computer_look")
            check()
            if seen_input:
                details = {**ENV, "visible_change": box} if what else ENV
                return ToolResult(message, environment=details)
            return ToolResult(message, environment=ENV)
    except viewport.InvalidInput as exc:
        return ToolResult(str(exc), status="failed", environment={**ENV, "dispatch":"not_started"})
    except viewport.StaleView as exc:
        with _lock:
            if _session is session:
                _last_view = None
        return ToolResult(str(exc), status="refused", environment=ENV)
    except PermissionError as exc:
        # Never imply rollback of an in-flight key sequence or drag.
        stopped = (session is not None and session.is_set()) or bool(operation and operation.cancel.is_set())
        return ToolResult(str(exc), environment=ENV, status="cancelled" if stopped else "refused")
    except (ValueError, TypeError) as exc:
        return ToolResult(str(exc), environment=ENV, status="failed")
    except Exception as exc:
        if type(exc).__name__ == "FailSafeException":
            revoke(session)
        return ToolResult(f"Windows operation interrupted ({type(exc).__name__}). Verify before retrying.",
                          status="failed", environment=ENV)
