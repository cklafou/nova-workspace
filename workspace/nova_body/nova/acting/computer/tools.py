# @nova: Route computer tools to Nova's desktop with explicit environment metadata and verified application outcomes.
# Last updated: 2026-12-29 07:06:20
"""Normal tool-route adapters for Nova's computer and explicit human handoff."""
# Support direct script execution from any working directory.
if __package__ in (None, ''):
    import sys as _bootstrap_sys
    from pathlib import Path as _BootstrapPath
    _bootstrap_sys.path.insert(0, str(_BootstrapPath(__file__).resolve().parents[3]))
import json
import os
import re
import threading
import uuid
from nova.acting.computer import change, viewport
from nova.runtime.operations import current_operation
from nova_paths import body_path
from nova.acting.tool_results import ToolResult
from nova.acting.computer.computer import NovaComputer
from nova.acting.computer.hands import Hands
from nova.acting.computer.backends import nova_desktop_command

TOOLS = ('computer_status','computer_look','computer_watch','computer_exec','computer_action')


def handoff(owner=None):
    p=body_path('memory','computer_control.json')
    if owner is not None:
        if owner == 'human':
            from nova.acting.computer import windows
            windows.revoke()
            _forget_guest_view()
            _guest_frame.forget()
        if owner not in {'human','nova'}: raise ValueError('owner must be human or nova')
        p.parent.mkdir(parents=True,exist_ok=True)
        tmp=p.with_suffix('.tmp'); tmp.write_text(json.dumps({'owner':owner}),encoding='utf-8'); os.replace(tmp,p)
    if not p.exists(): return {'owner':'nova'}
    return json.loads(p.read_text(encoding='utf-8'))


def call(tool,args):
    target = args.get("target", "guest")
    if target == "host":
        from nova.acting.computer import windows
        return windows.call(tool, args, handoff)
    if target != "guest":
        return ToolResult("Choose target guest or host.", status="failed")
    pc=NovaComputer(); hands=Hands(pc)
    from nova.acting.computer.session import ensure
    session=ensure(pc.backend)
    if tool=='computer_status':
        # Probing the guest can start WSL, so collect status after the probe.
        available=hands.available()
        data={**pc.status(),'hands':available,'control':handoff(),'session':session,
              'viewer':{'url':'http://127.0.0.1:6080/vnc.html','password_file':'nova_body/nova_computer/desktop_secret.json'}}
        return ToolResult(json.dumps(data), status='succeeded' if data['hands']['ready'] else 'failed')
    if tool == "computer_watch" and "until_change" in args:
        return _guest_wait(hands, pc.backend, args)
    if tool in ("computer_look", "computer_watch", "computer_action"):
        with _guest_driver:
            return _guest_desktop(hands, pc.backend, tool, args)
    if handoff()['owner']=='human':
        return ToolResult('Cole has control of the VM. Observation remains available; actions are paused.',status='refused')
    if tool != "computer_exec":
        return ToolResult("Unknown computer tool.", status="refused")
    from nova.acting.tool_router import _catastrophic, _sealed_cmd
    command = args.get('command')
    if not isinstance(command, str) or not command.strip():
        return ToolResult('Provide a nonempty command in args.command. Nothing ran.', status='failed',
                          environment={'target':'guest','dispatch':'not_started'})
    reason = _catastrophic(command) or _sealed_cmd(command)
    if reason:
        return ToolResult(reason, status='refused')
    with _guest_driver:
        _forget_guest_view()
    rc, out = pc.bash(nova_desktop_command(command,hands.display),timeout=min(600,max(1,int(args.get('timeout',30)))))
    status={0:'succeeded',124:'timed_out',130:'cancelled'}.get(rc,'failed')
    message = out
    # Preserve intentional commands on other displays and the raw shell output.
    override = re.match(r"""^\s*(?:(?:env|export)\s+)?DISPLAY=["']?(:[0-9]+(?:\.[0-9]+)?)["']?(?=\s|;|$)""", command)
    if override and override[1] != hands.display:
        message = (f"Display mismatch: command requests {override[1]}. computer_look and "
                   f"computer_action use {hands.display}. Omit DISPLAY to use that desktop.\n" + out)
    response=ToolResult(message,status=status,exit_code=rc,stdout=out)
    response.environment={'backend':pc.backend.name,'target':'guest','shell':'bash','default_display':hands.display,
                          'note':'computer_exec may explicitly override its environment; screenshots and launch actions target Nova desktop.'}
    return response


_guest_driver = threading.Lock()
_guest_view = None
_guest_frame = change.LastFrame()


def _forget_guest_view():
    global _guest_view
    _guest_view = None


def _guest_wait(hands, backend, args):
    """Wait for a change. The desktop stays free between the samples, so Stop and other work are not held up."""
    import io
    from PIL import Image
    env = {"backend": backend.name, "target": "nova_desktop", "display": hands.display}
    seconds, crop, problem = change.request(args)
    if problem:
        return ToolResult(problem, status="failed", environment=env)
    owner = current_operation.get()
    stop = owner.cancel if owner else threading.Event()

    def check():
        if stop.is_set():
            raise InterruptedError("Watch cancelled.")
        if handoff()["owner"] != "nova":
            raise PermissionError("Cole has control of the VM. The wait stopped. You can still look.")

    def sample():
        with _guest_driver:
            check()
            raw = hands.look()
            check()
        if not raw:
            raise OSError("Guest capture failed.")
        return Image.open(io.BytesIO(raw))

    try:
        seen = _guest_frame.last(owner, crop)
        before, moved, waited = change.wait(seen, seconds, crop, sample, stop.wait)
        check()
        if not moved:
            return ToolResult(change.unchanged(seconds, crop, seen is not None),
                              environment={**env, "watch": "unchanged"})
        with _guest_driver:
            check()
            return _guest_desktop(hands, backend, "computer_look", {"crop": crop} if crop else {},
                                  note=change.report(before, crop, waited, seen is not None))
    except InterruptedError as exc:
        return ToolResult(str(exc), status="cancelled", environment=env)
    except PermissionError as exc:
        return ToolResult(str(exc), status="refused", environment=env)
    except (OSError, ValueError) as exc:
        return ToolResult(f"Could not watch the guest desktop. {exc}", status="failed", environment=env)


def _guest_desktop(hands, backend, tool, args, note=None):
    """One foreground and coordinate frame per supervised operation on this desktop."""
    global _guest_view
    owner = current_operation.get()
    env = {"backend": backend.name, "target": "nova_desktop", "display": hands.display}
    key = (owner.id if owner else None, backend.name, getattr(backend, "distro", None), hands.display)

    def refusal(reason, status="refused"):
        return ToolResult(reason, status=status, environment={**env, "dispatch":"not_started"})

    if owner and owner.cancel.is_set():
        _forget_guest_view()
        return refusal("Desktop operation cancelled.", "cancelled")
    if tool in ("computer_look", "computer_watch"):
        _forget_guest_view()
        before = hands.view_state()
        shown = []
        result = capture(hands.look, env, args, single=tool == "computer_look", note=note, shown=shown,
                         again=_guest_frame.same_part(owner, args.get("crop")))
        if not result.ok:
            return result
        after = hands.view_state()
        if before != after or (after and list(after[1]) != result.environment["screen_size"]):
            return refusal("Guest focus or size changed during capture. Look again.")
        if owner and after and after[0] and not owner.cancel.is_set() and handoff()["owner"] == "nova":
            _guest_view = key, after, result.environment
            _guest_frame.keep(owner, shown[-1], args.get("crop"))
            if owner.cancel.is_set() or handoff()["owner"] != "nova":
                _guest_frame.forget(owner.id)
                _forget_guest_view()
                return refusal("Control changed during capture. Look again.")
        return result

    if handoff()["owner"] != "nova":
        _forget_guest_view()
        return refusal("Cole has control of the VM. Observation remains available. Actions are paused.")
    action = args.get("action")
    if action == "windows":
        return ToolResult(json.dumps(hands.windows()), environment=env)
    allowed = {"click": hands.click, "double_click": hands.double_click,
               "triple_click": hands.triple_click, "move": hands.move,
               "scroll": hands.scroll, "key": hands.key, "type_text": hands.type_text,
               "drag": hands.drag, "launch": hands.launch, "open_url": hands.open_url, "focus": hands.focus}
    if not isinstance(action, str) or action not in allowed:
        return refusal(viewport.no_action(args, allowed))
    saved, seen, view = _guest_view or (None, None, None)
    if key != saved:
        seen = view = None
    try:
        params = viewport.parameters(args, view)
        if action in ("launch", "open_url", "focus"):
            _forget_guest_view()
            if action == "focus":
                viewport.visible_window(params["window_id"], hands.windows())
            elif action == "launch":
                from nova.acting.tool_router import _catastrophic, _sealed_cmd
                command = str(params.get("command", ""))
                reason = _catastrophic(command) or _sealed_cmd(command)
                if reason:
                    return refusal(reason)
        else:
            viewport.require_same_view(seen, hands.view_state())
    except viewport.InvalidInput as exc:
        return refusal(str(exc), "failed")
    except viewport.StaleView as exc:
        _forget_guest_view()
        return refusal(str(exc))
    except PermissionError as exc:
        return refusal(str(exc))
    if (owner and owner.cancel.is_set()) or handoff()["owner"] != "nova":
        _forget_guest_view()
        return refusal("Desktop input stopped before dispatch.")
    seen_input = action in change.INPUT_ACTIONS

    def peek():
        import io
        from PIL import Image
        try:  # only feedback; it never changes what is reported about the input itself
            if (owner and owner.cancel.is_set()) or handoff()["owner"] != "nova":
                return None
            raw = hands.look()
            if not raw or (owner and owner.cancel.is_set()) or handoff()["owner"] != "nova":
                return None
            with Image.open(io.BytesIO(raw)) as image:
                return image.convert("L")
        except Exception:
            return None

    before = peek() if seen_input else None
    if seen_input and not (owner and owner.cancel.is_set()) and handoff()["owner"] == "nova":
        try:
            viewport.require_same_view(seen, hands.view_state())
        except viewport.StaleView as exc:
            _forget_guest_view()
            return refusal(str(exc))
    if (owner and owner.cancel.is_set()) or handoff()["owner"] != "nova":
        _forget_guest_view()
        return refusal("Desktop input stopped before dispatch.")
    result = allowed[action](**params)
    if action in ("launch", "open_url"):
        return ToolResult(json.dumps(result), status=result["status"], exit_code=result.get("exit_code"),
                          stdout=result.get("stdout", ""), stderr=result.get("stderr", ""),
                          environment={**env, "shell":"bash", **({"dispatch": "not_started"}
                                       if result.get("dispatch") == "not_started" else {})})
    rc, out = result
    status = {0:"succeeded", 124:"timed_out", 130:"cancelled"}.get(rc, "failed")
    if not rc and action == "focus":
        state = hands.view_state()
        if not state or state[0] != params["window_id"]:
            return ToolResult("Could not verify the requested foreground window. Look again.",
                              status="unknown", environment=env)
        message = "Guest foreground verified. Look again before input."
    elif not rc:
        done = action if action != "scroll" else "scroll " + ("up" if params.get("up") else "down")
        message = f"Guest input dispatched ({done})."
        if seen_input:
            what, box = change.effect(before, peek, owner.cancel.wait if owner else lambda s: threading.Event().wait(s))
            message += what
            if what:
                env = {**env, "visible_change": box}
        message += " Use computer_look to verify the effect."
    else:
        message = out or f"Guest input returned {rc}. Check the display before retrying."
    return ToolResult(message, status=status, exit_code=rc, stdout=out, environment=env)


def watch(hands, backend, args):
    """Sample the guest display on demand. Keep the existing tool and witness pixel contract."""
    env = {"backend": backend, "target": "nova_desktop", "display": hands.display}
    return capture(hands.look, env, args)


def _enlarge(size):
    """How many times a close-up is enlarged. The model reads a picture in blocks of 32x32 pixels.

    On 2026-12-29 a 13 pixel checkbox stood in a close-up of 320x150: less than half a block. She read its
    place seven pixels off and clicked just beside it, three times."""
    width, height = size
    return max(1, min(4, 1152 // width, 720 // height)) if width >= 16 and height >= 16 else 1


def _horizontal_tracks(image, enlarged=1):
    """Measure repeated thin horizontal strokes in view pixels, without changing the image.

    These are visual landmarks only. Lines can also be borders or decoration.
    Keep the raw pixels available for reading the labels and checking the result.
    """
    if image.width < 100 or image.height < 30:
        return ""
    try:
        import numpy as np
    except ImportError:
        return ""
    gray = np.asarray(image.convert("L"), dtype=np.int16)
    # A stroke must contrast in the same direction with both sides. This
    # excludes most panel edges and supports both dark and light themes.
    core = gray[6:-6]
    lo, hi = gray[:-12], gray[12:]
    mask = ((core + 24 < np.minimum(lo, hi)) | (core - 24 > np.maximum(lo, hi)))
    groups = {}
    # Each mask below is already one-dimensional. ndarray.nonzero avoids
    # np.ravel and its dependency on np.matrix in some embedded runtimes.
    for row in (mask.sum(axis=1) >= 76).nonzero()[0]:
        xs = mask[row].nonzero()[0]
        # Bridge short gaps at ticks, handles and keyframe markers.
        breaks = (np.diff(xs) > 18).nonzero()[0] + 1
        for stroke in np.split(xs, breaks):
            if len(stroke) < 76:
                continue
            start, end = int(stroke[0]), int(stroke[-1])
            span = end - start + 1
            if span < 90 or span > len(stroke) * 1.28:
                continue
            y = int(row) + 6
            # Estimate the middle of any short end cap from its height.
            band = mask[max(0, row-5):row+6]
            caps = []
            for x, direction in ((start, 1), (end, -1)):
                patch = band[:, x + direction * np.arange(10)]
                ends = (patch.sum(axis=0) >= 2).nonzero()[0]
                caps.append(x + direction * int(round((ends[0] + ends[-1])/2)) if len(ends) else x)
            left, right = caps
            group = groups.setdefault((round(left/12), round(right/12)), [])
            if not group or y - group[-1][0] >= 10:
                group.append((y, left, right))
    hints = []
    for group in sorted(groups.values(), key=len, reverse=True):
        if len(group) < 3:
            break
        left, right = (int(np.median([r[k] for r in group])) * enlarged + enlarged // 2 for k in (1, 2))
        ys = ",".join(str(r[0] * enlarged + enlarged // 2) for r in group[:28])
        hints.append(f"x={left}..{right} at y={ys}")
        if len(hints) == 4:
            break
    if not hints:
        return ""
    return (' Horizontal tracks (estimates, image pixels, top to bottom) ' + ' / '.join(hints)
            + '. Match labels visually in a close crop. Do not assume a line is a control.')


def capture(look, env, args, *, single=False, private=False, note=None, again="", shown=None):
    """Sample in order. Host frames travel only in memory to the model and auditor.

    `note` is asked for a sentence about the last whole screen, `shown` receives that screen."""
    import io
    import time
    from PIL import Image
    frames = 1 if single else args.get("frames", 3)
    interval = args.get("interval", .6)
    crop = args.get("crop")
    if (type(frames) is not int or not (single or 2 <= frames <= 3)
            or type(interval) not in (float, int) or not .1 <= interval <= 3):
        return ToolResult("Use 2 or 3 frames, interval 0.1 to 3 seconds.", status="failed", environment=env)
    if crop is not None and (not isinstance(crop, list) or len(crop) != 4
            or any(type(i) is not int for i in crop)
            or not (0 <= crop[0] < crop[2] and 0 <= crop[1] < crop[3])):
        return ToolResult("Invalid crop. Use [left,top,right,bottom].", status="failed", environment=env)
    operation = current_operation.get()
    label = "Windows" if private else "Guest"
    images, elapsed = [], []
    start = time.monotonic()
    try:
        for index in range(frames):
            if index:
                delay = max(0, start + index * interval - time.monotonic())
                if operation:
                    operation.cancel.wait(delay)
                else:
                    time.sleep(delay)
            if operation and operation.cancel.is_set():
                return ToolResult("Watch cancelled.", status="cancelled", environment=env)
            raw = look()
            if not raw:
                return ToolResult(f"{label} capture failed.", status="failed", environment=env)
            elapsed.append(round(time.monotonic()-start, 3))
            with Image.open(io.BytesIO(raw)) as im:
                if crop and (crop[2] > im.width or crop[3] > im.height):
                    return ToolResult("Crop exceeds display.", status="failed", environment=env)
                if index and im.size != display_size:
                    return ToolResult("Display size changed. Look again.", status="failed", environment=env)
                display_size = im.size
                frame = im.crop(crop) if crop else im.copy()
                plain, enlarged = frame, 1
                if not single:
                    frame.thumbnail((1152, 720))
                elif crop and frame.size != im.size:
                    enlarged = _enlarge(frame.size)
                    if enlarged > 1:
                        frame = frame.convert("RGB").resize((frame.width * enlarged, frame.height * enlarged),
                                                            Image.Resampling.BICUBIC)
                images.append(frame)
        if operation and operation.cancel.is_set():
            return ToolResult("Watch cancelled.", status="cancelled", environment=env)
        about = ""
        with Image.open(io.BytesIO(raw)) as whole:
            whole.load()
            if shown is not None:
                shown.append(whole.copy())
            if note:
                about = note(whole)
        if crop and single and crop != [0, 0, im.width, im.height]:
            share = round(100 * (crop[2]-crop[0]) * (crop[3]-crop[1]) / (im.width * im.height))
            about += (f"Only this part of the screen, about {max(1, share)}% of it. "
                      "What lies outside is not in this picture. ") + (
                          f"Enlarged {enlarged} times. " if enlarged > 1 else "") + again
        env = {**env, "screen_size": [im.width, im.height],
               "image_size": list(images[-1].size),
               "viewport": crop or [0, 0, im.width, im.height]}
        hint = 'Use screen pixels. Look again to verify the focused control before typing.'
        if env["image_size"] != env["screen_size"] or env["viewport"] != [0, 0, *env["screen_size"]]:
            width, height = env["image_size"]
            hint = (f'For pointer input set top-level coordinates="image" with x=0..{width-1}, '
                    f'y=0..{height-1} from this image. No manual offsets. '
                    'Use coordinates="screen" only for physical screen pixels. '
                    'Look again to verify the focused control before typing.')
        if single:
            try:
                hint += _horizontal_tracks(plain, enlarged)
            except Exception as exc:
                # Measurement is optional. A valid capture must still reach the
                # model and the auditor, even when the local array library fails.
                hint += f" Track estimates unavailable ({type(exc).__name__})."
        desktop = "Windows primary screen" if private else f"Guest DISPLAY={env['display']}"
        description = (f"{about}{desktop} {im.width}x{im.height} physical pixels. "
                       f"Image {images[-1].size}, viewport {env['viewport']}. Elapsed seconds {elapsed}. "
                       + hint)
        if private:
            result = ToolResult(description, environment=env)
            result.frames = []
            for image in images:
                buffer = io.BytesIO()
                image.save(buffer, "PNG")
                result.frames.append(buffer.getvalue())
            return result
        artifacts = []
        for image, seconds in zip(images, elapsed):
            path = body_path("logs", "computer", uuid.uuid4().hex + ".png")
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            try:
                image.save(tmp, format="PNG")
                os.replace(tmp, path)
            finally:
                tmp.unlink(missing_ok=True)
            artifacts.append({"kind": "image", "path": str(path), "display": env["display"],
                              "elapsed_seconds": seconds})
        if single:
            description += f" Screenshot: {artifacts[0]['path']}"
        return ToolResult(description, environment=env, artifacts=artifacts)
    except PermissionError:
        raise
    except (OSError, ValueError) as exc:
        return ToolResult(f"{label} watch failed ({type(exc).__name__}).", status="failed", environment=env)
