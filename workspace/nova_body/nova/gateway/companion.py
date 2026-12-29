# Last updated: 2026-12-29 11:00:35
# @nova: Translate a paired owner's explicit actions to local Workshop, tracked files and scoped NovaChat replies.
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import secrets
import sqlite3
import time
from datetime import datetime
from pathlib import Path

import httpx
from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException

WORKSPACE = Path(__file__).resolve().parents[3]
ORIGIN = "http://127.0.0.1:8765"
PENDING = {"sending", "accepted", "working", "stopping"}


def shorten(value):
    return (
        value
        if len(value) <= 64000
        else value[:64000] + "\n(Truncated. Full text on desktop.)"
    )


class Problem(Exception):
    def __init__(self, key, status=409):
        self.key, self.status = key, status


def same_workspace(pid, root):
    """The native launcher and controller must belong to this checkout."""
    import psutil

    try:
        process = psutil.Process(pid)
        paths = [
            Path(arg).resolve()
            for arg in process.cmdline()[1:]
            if os.path.isabs(arg) and arg.endswith(".py")
        ]
        return (
            Path(process.cwd()).resolve() == root.resolve()
            or root.resolve() / "general_tools/launch/NovaLauncher.py" in paths
        ) and ((root / "nova_body/nova_paths.py").is_file())
    except (ValueError, OSError, psutil.Error):
        return False


class Files:
    """An optional local provider. A phone supplies only opaque IDs from an eligible listing."""

    def __init__(self, workspace):
        self.reader, self.updated, self.rows = None, 0, {}
        self.lock = asyncio.Lock()
        try:
            from general_tools.faces.observatory.live_files import LiveFiles

            self.reader = LiveFiles(workspace)
        except ImportError:
            pass

    async def list(self):
        if not self.reader:
            raise Problem("missing", 404)
        async with self.lock:
            if time.monotonic() - self.updated > 6 or not self.rows:
                try:
                    rows = (await asyncio.to_thread(self.reader.listing))["files"]
                except Exception:  # noqa: BLE001 - optional source provider, never send a path or provider exception
                    self.rows = {}
                    raise Problem("files_unavailable", 503)
                self.rows = {
                    hashlib.sha256(r["path"].encode()).hexdigest()[:24]: r
                    for r in sorted(rows, key=lambda r: -r["mtime"])
                }
                self.updated = time.monotonic()
        return [dict(row, key=k) for k, row in self.rows.items()]

    async def read(self, key):
        await self.list()
        entry = self.rows.get(key)
        if not entry:
            raise Problem("missing", 404)
        try:
            found = await asyncio.to_thread(self.reader.read, entry["path"])
        except Exception:  # noqa: BLE001 - optional source provider, never send a path or provider exception
            raise Problem("files_unavailable", 503)
        if not found:
            raise Problem("missing", 404)
        return found


class Records:
    """Store only request identifiers, never chat text, in the replay ledger."""

    def __init__(self, path):
        self.path = path
        with sqlite3.connect(path) as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS sent (id TEXT PRIMARY KEY, created INTEGER)"
            )

    def reserve(self, key):
        with sqlite3.connect(self.path) as db:
            cur = db.execute(
                "INSERT OR IGNORE INTO sent VALUES (?,?)", (key, int(time.time()))
            )
            if not cur.rowcount:
                raise Problem("already_sent")


ACTIONS = {
    "click",
    "double_click",
    "triple_click",
    "move",
    "scroll",
    "key",
    "type_text",
    "drag",
    "launch",
    "open_url",
    "focus",
}


def activity(receipt):
    """Describe the action without leaking URLs, commands, paths, keypresses or tool output."""
    if not isinstance(receipt, dict):
        return None
    tool, when = receipt.get("tool"), receipt.get("ts")
    if (
        not isinstance(tool, str)
        or not re.fullmatch("[a-zA-Z0-9_]{1,80}", tool)
        or not isinstance(when, str)
    ):
        return None
    args = receipt.get("args")
    action = args.get("action") if isinstance(args, dict) else None
    label = (
        action.replace("_", " ")
        if isinstance(action, str) and action in ACTIONS
        else ""
    )
    outcome = receipt.get("outcome")
    status = outcome.get("status") if isinstance(outcome, dict) else None
    if status not in (
        "succeeded",
        "failed",
        "partial",
        "cancelled",
        "unknown",
        "uncertain",
        "blocked",
        "unverified",
        "timeout",
        "timed_out",
        "refused",
    ):
        status = "unknown"
    duration = receipt.get("ms")
    return {
        "tool": tool,
        "when": when[:35],
        "target": label,
        "outcome": status,
        "duration": round(duration)
        if isinstance(duration, (int, float)) and 0 <= duration < 1e10
        else 0,
    }


def audit_status(event):
    """Expose only the disposition. Reasons may quote private desktop context."""
    audit = event.get("audit")
    flag = audit.get("status") if isinstance(audit, dict) else None
    return flag if flag in ("PASS", "CONCERN", "INCOMPLETE", "ERROR") else "NOT_RUN"


def combined_audit(*statuses):
    """A last-segment pass cannot certify a previous gap or an unseen part."""
    return next(
        (s for s in ("CONCERN", "INCOMPLETE", "ERROR", "NOT_RUN") if s in statuses),
        "PASS",
    )


class Companion:
    def __init__(self, data, workspace=WORKSPACE):
        self.workspace = workspace
        self.files = Files(workspace)
        self.http = httpx.AsyncClient(
            base_url=ORIGIN, timeout=6, trust_env=False, follow_redirects=False
        )
        self.ledger = Records(data / "receipts.sqlite")
        self.ws = self.reader = None
        self.thread = None
        self.messages = {}
        self.pid = None
        self.bound_at = -100
        self.mode = "offline"
        self.activity = {}
        self._latest_steps = {}
        self.lock = asyncio.Lock()

    async def local(self, path, payload=None, headers=None):
        try:
            res = await self.http.request(
                "GET" if payload is None else "POST",
                path,
                json=payload,
                headers=headers,
            )
            if res.status_code == 409:
                raise Problem("busy")
            if res.status_code == 404:
                raise Problem("missing", 404)
            if not 200 <= res.status_code < 300:
                raise Problem("unavailable", 503)
            return res.json()
        except (ValueError, httpx.HTTPError):
            raise Problem("uncertain" if payload is not None else "offline", 503)

    async def bind(self, fresh=False):
        if not fresh and time.monotonic() - self.bound_at < 6 and self.pid:
            return
        version = await self.local("/api/version")
        pid = version.get("pid")
        if not isinstance(pid, int) or not same_workspace(pid, self.workspace):
            raise Problem("wrong_controller", 503)
        if pid != self.pid and self.ws:
            await self.ws.close()
        self.pid, self.bound_at = pid, time.monotonic()

    async def snapshot(self):
        try:
            await self.bind()
            life, people, runtime = await asyncio.gather(
                self.local("/api/nova/lifecycle"),
                self.local("/api/collaboration/state"),
                self.local("/api/runtime/state"),
                return_exceptions=True,
            )
            if isinstance(people, Exception):
                raise Problem("offline", 503)
            if isinstance(life, Exception):
                life = {"state": "unknown"}
            if isinstance(runtime, Exception):
                runtime = {"unavailable": True}
            self.mode = (
                life.get("state")
                if life.get("state") in ("on", "off", "starting", "stopping", "error")
                else "unknown"
            )
            work = runtime.get("work_owner") or {}
            steps = {}
            for item in runtime.get("receipts") or []:
                row = activity(item)
                if row:
                    self.activity[row["when"], row["tool"]] = row
                    outcome = item.get("outcome")
                    run = outcome.get("run_id") if isinstance(outcome, dict) else None
                    if not isinstance(run, str) or not run:
                        continue
                    try:
                        # Runtime uses local time. Send an absolute time to a travelling phone.
                        at = datetime.fromisoformat(row["when"]).timestamp()
                    except (ValueError, OverflowError, OSError):
                        continue
                    if run not in steps or at >= steps[run]["at"]:
                        steps[run] = {"at": at, "tool": row["tool"],
                                      "target": row["target"], "outcome": row["outcome"]}
            self._latest_steps = steps
            while len(self.activity) > 30:
                self.activity.pop(next(iter(self.activity)))
            return {
                "mode": self.mode,
                "busy": bool(work.get("active")),
                "autonomy": bool(runtime.get("autonomy_enabled")),
                "room": True,
                "latest": people["latest_seq"],
                "runtime": not runtime.get("unavailable"),
                "tools": list(self.activity.values()),
                "active": len(runtime.get("operations", [])),
                "sharing": bool(
                    (runtime.get("computer", {}).get("windows") or {}).get("enabled")
                ),
                "people": [
                    {k: p.get(k) for k in ("id", "state", "last_seen", "last_read")}
                    for p in people["participants"]
                    if p.get("id") in {"codex", "claude"}
                ],
                "canStart": self.mode == "off" and not life.get("busy"),
                "pending": sum(r["state"] in PENDING for r in self.messages.values()),
            }
        except (Problem, KeyError, ValueError, AttributeError, TypeError) as exc:
            self.mode = "offline"
            self._latest_steps = {}
            return {
                "mode": "offline",
                "room": False,
                "people": [],
                "latest": 0,
                "reason": getattr(exc, "key", "unavailable"),
            }

    async def events(self, after):
        try:
            return await self._events(after)
        except (KeyError, TypeError, AttributeError):
            raise Problem("unavailable", 503)

    async def _events(self, after):
        await self.bind()
        data = await self.local(f"/api/collaboration/events?after={after}")
        return {
            "rows": [
                {k: row.get(k) for k in ("seq", "participant", "text", "created_at")}
                for row in data["events"]
            ],
            "more": data["has_more"],
            "cursor": data["cursor"],
        }

    async def enter(self):
        async with self.lock:
            await self.bind()
            if not self.ws or not self.thread:
                if self.ws:
                    await self.ws.close()
                    if self.reader:
                        await self.reader
                ticket = (
                    await self.local(
                        "/api/local/ws-ticket", headers={"X-Nova-Socket": "1"}
                    )
                )["protocol"]
                if not re.fullmatch(r"nova-session\.[a-zA-Z0-9_-]{43}", ticket):
                    raise Problem("unavailable", 503)
                ws = await connect(
                    "ws://127.0.0.1:8765/ws",
                    subprotocols=["nova-chat", ticket],
                    proxy=None,
                    open_timeout=5,
                    close_timeout=1,
                    max_size=64 * 1024 * 1024,
                    ping_interval=None,
                )
                try:
                    async with asyncio.timeout(7):
                        while True:
                            event = json.loads(await ws.recv())
                            if event.get("type") == "sessions_init":
                                if event.get("chat_only") or not event.get("active_id"):
                                    raise Problem("nova_off")
                                if event.get("conversation_guard") != 1:
                                    raise Problem("update_controller")
                                self.thread = event["active_id"]
                                break
                except BaseException:
                    await ws.close()
                    raise
                self.ws = ws
                self.reader = asyncio.create_task(self.listen(ws))
        return self.replies()

    def replies(self):
        rows = []
        newest = {}
        for r in self.messages.values():
            if r["thread"] != self.thread:
                continue
            row = {k: v for k, v in r.items()
                   if k not in ("request", "reply_to", "thread", "parts", "run_id")}
            rows.append(row)
            if r.get("run_id"):
                newest[r["run_id"]] = row
        # Follow-ups can share a run. Only the latest covered prompt owns its step.
        for run, row in newest.items():
            if row["state"] == "working" and run in self._latest_steps:
                row["step"] = self._latest_steps[run]
        return {"thread": self.thread, "messages": rows}

    async def listen(self, ws):
        try:
            async for raw in ws:
                if self.ws is not ws:
                    break
                try:
                    self.accept(json.loads(raw))
                except (ValueError, KeyError, TypeError, AttributeError):
                    continue
        except (OSError, WebSocketException):
            return
        finally:
            if ws is self.ws:
                self.ws = None
                for r in self.messages.values():
                    if r["state"] in PENDING:
                        r["state"] = "uncertain"

    def accept(self, event):
        if not isinstance(event, dict):
            return
        try:
            self._apply(event)
        except (ValueError, TypeError, KeyError, AttributeError):
            return

    def _apply(self, event):
        kind = event.get("type")
        if kind == "session_switched":
            self.thread = event.get("session_id") or self.thread
            return
        if kind not in {
            "user_message",
            "message_start",
            "message_segment",
            "message_end",
            "error",
            "request_end",
            "stopped",
        }:
            return
        covered = []
        for r in self.messages.values():
            if r["state"] not in PENDING:
                continue
            rid = r["request"]
            if (
                kind in {"error", "request_end", "stopped"}
                and event.get("request_id") == rid
            ):
                if kind == "stopped":
                    r["state"] = "stopping" if event.get("matched") else "uncertain"
                elif event.get("code") == "conversation_changed":
                    r["state"] = "conversation_changed"
                elif (
                    event.get("code") in {"input_not_durable", "duplicate_request_id"}
                    or event.get("delivery") == "unavailable"
                ):
                    r["state"] = "not_sent"
                else:
                    r["state"] = (
                        "cancelled"
                        if event.get("delivery") == "cancelled"
                        else "uncertain"
                    )
                continue
            if event.get("conversation_id") != r["thread"]:
                continue
            if (
                kind == "user_message"
                and event.get("request_id") == rid
                and event.get("author") == "Cole"
                and event.get("id")
                and not r["reply_to"]
            ):
                r["state"], r["reply_to"] = "accepted", event.get("id")
                continue
            if not r["reply_to"] or event.get("author") != "Nova":
                continue
            pairs = list(
                zip(event.get("request_ids") or [], event.get("reply_to_ids") or [])
            )
            if (rid, r["reply_to"]) not in pairs:
                continue
            covered.append(r)
        if not covered:
            return
        last = covered[-1]
        if kind in ("message_start", "message_segment"):
            run = event.get("run_id")
            for r in covered:
                r["run_id"] = run if isinstance(run, str) else None
        if kind == "message_start":
            for r in covered:
                r["state"] = "working"
        if kind == "message_segment" and event.get("delivery") == "delivered":
            index = event.get("segment_index")
            if (
                type(index) != int
                or not 0 < index <= 512
                or not isinstance(event.get("content"), str)
            ):
                return
            for r in covered[:-1]:
                if r["parts"]:
                    last["audit"] = (
                        combined_audit(last["audit"], r["audit"])
                        if last["parts"]
                        else r["audit"]
                    )
                last["parts"].update(r["parts"])
                r["reply"] = ""
                r["audit"] = "NOT_RUN"
                r["parts"] = {}
            if index in last["parts"]:
                return
            last["audit"] = (
                combined_audit(last["audit"], audit_status(event))
                if last["parts"]
                else audit_status(event)
            )
            last["parts"][index] = shorten(event["content"])
            last["reply"] = shorten(
                "\n\n".join(last["parts"][k] for k in sorted(last["parts"]))
            )
            last["state"] = "working"
        if kind == "message_end":
            delivery = event.get("delivery")
            if delivery == "delivered":
                if "audit" in event or not last["parts"]:
                    last["audit"] = (
                        combined_audit(last["audit"], audit_status(event))
                        if last["parts"]
                        else audit_status(event)
                    )
                count = event.get("segment_count")
                if type(count) is int and (
                    count != len(last["parts"])
                    or max(last["parts"], default=0) != count
                ):
                    last["audit"] = combined_audit(last["audit"], "NOT_RUN")
                if not last["parts"]:
                    last["reply"] = shorten(str(event.get("content") or ""))
                for r in covered:
                    r["state"] = "delivered" if last["reply"] else "empty"
            elif delivery in ("empty", "cancelled", "suppressed", "error"):
                for r in covered:
                    r["state"] = delivery

    async def act(self, action, key, text="", thread="", target="", image=""):
        async with self.lock:
            if action != "stop":
                await self.bind(True)
            if action == "workshop":
                row = await self.local(
                    "/api/collaboration/messages",
                    {"client_message_id": "obs-" + key, "text": text},
                )
                return {"seq": row["seq"]}
            if action == "start":
                life = await self.local("/api/nova/lifecycle")
                if life.get("state") != "off" or life.get("busy"):
                    raise Problem("busy")
                self.ledger.reserve(key)
                await self.local("/api/nova/start", {})
                return {"state": "starting"}
            if not self.ws or self.thread != thread:
                raise Problem("conversation_changed")
            if action == "stop":
                r = self.messages.get(target)
                if not r or r["thread"] != thread or r["state"] not in PENDING:
                    raise Problem("not_pending")
                self.ledger.reserve(key)
                r["state"] = "stopping"
                await self.ws.send(
                    json.dumps({"type": "stop", "request_id": r["request"]})
                )
                return {"state": "stopping"}
            if action != "nova":
                raise Problem("missing", 404)
            if sum(r["state"] in PENDING for r in self.messages.values()) >= 5:
                raise Problem("busy")
            self.ledger.reserve(key)
            rid = "obs_" + secrets.token_hex(24)
            self.messages[key] = {
                "id": key,
                "text": text,
                "attached": bool(image),
                "reply": "",
                "parts": {},
                "audit": "NOT_RUN",
                "thread": thread,
                "request": rid,
                "reply_to": None,
                "state": "sending",
                "time": int(time.time()),
            }
            while len(self.messages) > 40:
                self.messages.pop(
                    next(
                        i for i, m in self.messages.items() if m["state"] not in PENDING
                    )
                )
            try:
                await self.ws.send(
                    json.dumps(
                        {
                            "type": "message",
                            "content": text,
                            "request_id": rid,
                            "speaker": "Cole",
                            "conversation_id": thread,
                            "register": "text",
                            **(
                                {"images": [{"dataUrl": image, "name": "phone.jpg"}]}
                                if image
                                else {}
                            ),
                        }
                    )
                )
            except (OSError, WebSocketException):
                self.messages[key]["state"] = "uncertain"
                raise Problem("uncertain", 503)
            return {"state": "sending"}

    async def close(self):
        if self.ws:
            await self.ws.close()
        if self.reader:
            await self.reader
        await self.http.aclose()
