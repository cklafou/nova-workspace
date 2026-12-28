# Last updated: 2026-12-29 07:34:31
# @nova: Environmental perception — I sense my surroundings: which of my watched places
#        changed since I last looked, Cole's standing directive (his word = Priority 0),
#        and whether he's typing. The filesystem is universal, so I read it directly.
"""
nova/senses/environment.py — Nova's perception of her workspace + Cole's presence
=================================================================================
Pure file/logic — no chat/server dependency. The live chat transcript lives in a
tool, so "did Cole just speak in chat" is supplied to the executive via Capabilities;
here we perceive what is on disk: watched-path changes, the mirrored directive, typing.
"""
# Support direct script execution from any working directory.
if __package__ in (None, ''):
    import sys as _bootstrap_sys
    from pathlib import Path as _BootstrapPath
    _bootstrap_sys.path.insert(0, str(_BootstrapPath(__file__).resolve().parents[2]))
from nova_paths import BODY_ROOT as _NOVA_BODY_ROOT, WORKSPACE_ROOT as _NOVA_WORKSPACE_ROOT

from nova_paths import workspace_path

from nova_paths import body_path

import os
import json
import threading
import uuid
from datetime import datetime
from functools import wraps
from pathlib import Path

WORKSPACE_ROOT = (Path(os.environ["NOVA_WORKSPACE"]) if "NOVA_WORKSPACE" in os.environ
                  else _NOVA_WORKSPACE_ROOT)
_COLE_INTENT = body_path('memory') / "cole_intent.json"
_INTERRUPT = body_path('memory') / "interrupt_inbox.json"
_ask_lock = threading.RLock()


def _locked(fn):
    @wraps(fn)
    def run(*args, **kwargs):
        with _ask_lock:
            return fn(*args, **kwargs)
    return run


def fingerprint(watch_paths) -> tuple:
    """A cheap, comparable snapshot of watched files/dirs. Changes when any is touched."""
    parts = []
    for rel in (watch_paths or []):
        p = workspace_path(rel)
        try:
            if p.is_dir():
                entries = sorted(q.name for q in p.iterdir())
                parts.append((rel, len(entries), int(p.stat().st_mtime)))
            elif p.exists():
                st = p.stat()
                parts.append((rel, st.st_size, int(st.st_mtime)))
            else:
                parts.append((rel, -1, 0))
        except Exception:
            parts.append((rel, -2, 0))
    return tuple(parts)


def changed(prev_fp, watch_paths) -> bool:
    return fingerprint(watch_paths) != prev_fp


MAX_ASKS = 5            # his latest few messages, oldest first
ASK_LIFETIME_S = 21600  # older ones stay in the chat record but no longer wake her


def _age_ok(ts, max_age_seconds=ASK_LIFETIME_S):
    try:
        return 0 <= (datetime.now() - datetime.fromisoformat(ts)).total_seconds() < max_age_seconds
    except (TypeError, ValueError):
        return False


def _intent() -> dict:
    try:
        data = json.loads(_COLE_INTENT.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_intent(data) -> None:
    _COLE_INTENT.parent.mkdir(parents=True, exist_ok=True)
    tmp = _COLE_INTENT.with_name(f".{_COLE_INTENT.name}.{uuid.uuid4().hex}.tmp")
    try:
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        os.replace(tmp, _COLE_INTENT)
    finally:
        tmp.unlink(missing_ok=True)


def directive_is_fresh(max_age_seconds=ASK_LIFETIME_S):
    """Old asks remain available as context but do not repeatedly trigger new wakes."""
    return any(_age_ok(ask["ts"], max_age_seconds) for ask in cole_asks())


def cole_asks() -> list:
    """What Cole said lately that is not settled yet, oldest first: [{id, text, ts}].

    2026-12-28: this was one slot. "I'm going to cook dinner before I decide" replaced the request he was
    still deciding about. Nothing here judges which message is a request; she reads them and settles them.

    ── VERIFY THE SPEAKER, DON'T TRUST THE FILENAME (2026-07-21) ────────────────────────────
    The night of 2026-07-21 this file held messages from two Claude models, because the face stamped every
    inbound message "Cole" regardless of who sent it. Everything downstream then honestly told her "Cole
    asked for this", and she spent the night answering questions he never asked. So each record carries its
    speaker, and a record without that stamp is refused. This is her body's own check: a future face that
    forgets the gate cannot reintroduce the bug.
    """
    data = _intent()
    asks = data.get("asks")
    if not isinstance(asks, list):  # a file written before 2026-12-28 holds one record
        asks = [] if data.get("consumed") else [{**data, "id": "a0"}]
    return [{"id": str(a["id"]), "text": a["text"], "ts": a["ts"]} for a in asks
            if isinstance(a, dict) and isinstance(a.get("text"), str) and a["text"].strip()
            and a.get("speaker") == "Cole" and a.get("id") and _age_ok(a.get("ts"))]


def cole_directive() -> str:
    """His newest unsettled message, or '' if none."""
    asks = cole_asks()
    return asks[-1]["text"] if asks else ""


@_locked
def record_cole_directive(text: str, speaker: str = "Cole") -> None:
    """Keep what Cole just said so it survives a cold wake, next to what is still unsettled. The host calls
    this when he speaks. cole_asks() verifies the speaker stamp; its docstring says why."""
    if speaker != "Cole" or not str(text or "").strip():
        return  # checked before anything is read or changed: someone else repeating his words must not remove them
    try:
        text, now = str(text), datetime.now().isoformat()
        data = _intent()
        kept = [{**ask, "speaker": "Cole"} for ask in cole_asks() if ask["text"].strip() != text.strip()]
        number = max([int(data.get("last_id") or 0), *(int(a["id"][1:]) for a in kept if a["id"][1:].isdecimal())]) + 1
        kept.append({"id": f"a{number}", "text": text, "speaker": "Cole", "ts": now})
        # text/speaker/ts/consumed stay as they were for anything that still reads the single record.
        _write_intent({"text": text, "speaker": speaker, "ts": now, "consumed": False,
                       "last_id": number, "asks": kept[-MAX_ASKS:]})
    except Exception as e:
        print(f"[environment] cole_intent write failed: {e}")


@_locked
def consume_cole_directive(ids=None) -> None:
    """Settle these asks, or all of them, so they stop re-surfacing."""
    try:
        data, pending = _intent(), cole_asks()
        left = [] if ids is None else [a for a in pending if a["id"] not in set(ids)]
        if data and (pending or not data.get("consumed")):
            _write_intent({**data, "consumed": not left, "asks": [{**a, "speaker": "Cole"} for a in left]})
    except Exception as e:
        print(f"[environment] cole_intent write failed: {e}")


def cole_typing() -> bool:
    """True if Cole is typing or typed within the last 30s (don't act over him)."""
    try:
        if _INTERRUPT.exists():
            ib = json.loads(_INTERRUPT.read_text(encoding="utf-8"))
            lt = ib.get("last_typed_at", 0)
            import time as _t
            return bool(ib.get("is_typing")) or (lt and (_t.time() - lt) < 30)
    except Exception:
        pass
    return False
