# Last updated: 2026-12-29 09:36:15
# @nova: Exchange correlated voice requests and response events with the Nova Chat WebSocket server.
#   send Cole's transcribed speech in with a fresh request_id, receive her reply events out.
#   Speaks the same protocol the browser UI speaks; the server needs no voice-specific code path.
"""voice_gateway/nova_link.py — talk to Nova over her chat WebSocket.

Outbound: {"type":"message","content":<text>,"speaker":"Cole","register":<r>,"request_id":<hex>}
Inbound frames the voice uses (server contract: nova_chat/response_events.py, 2026-10-05):
    user_message   {id, request_id, author, content}   the server's id for an utterance we sent
    queued         {count, reason}                     sent only to this socket
    message_start  {id, run_id, reply_to, request_id, register, author}
    message_context {id, run_id, request_ids, reply_to_ids, input_revision}  applied follow-ups
    message_segment {..., turn_id, segment_index, content, delivery, audit}  committed audited content
    message_end    {..., content, segment_count, delivery, audit: {status, reason, source}}
    request_end    {request_id, reply_to, register, delivery}  a request dropped before generation
    error          {..., message}
    stopped / stop_pending                             someone stopped her generation
Tokens are ignored: only delivered audited segments or compatible final replies can speak. Everything else
(status, pipeline, eyes, autonomous_*) is not the voice's business.
"""
from __future__ import annotations

import asyncio
import json
import uuid
from dataclasses import dataclass, field

try:
    import websockets
except Exception:  # pragma: no cover - import guard
    websockets = None


@dataclass
class NovaEvent:
    kind: str                       # ack | queued | start | context | segment | end | request_end | error | stopped
    message_id: str = ""
    request_id: str = ""
    reply_to: str = ""
    run_id: str = ""
    register: str = ""
    author: str = ""
    text: str = ""                  # end: delivered content; error: message; ack: utterance
    delivery: str | None = None     # end/request_end; None on an end means old schema
    audit: dict = field(default_factory=dict)
    raw: dict = field(default_factory=dict)


_KINDS = {"user_message": "ack", "queued": "queued", "message_start": "start", "message_context": "context", "message_segment": "segment", "message_end": "end", "turn_end": "end",
          "request_end": "request_end", "error": "error", "stopped": "stopped", "stop_pending": "stopped"}


def _text(value) -> str:
    return value if isinstance(value, str) else ""


def parse_event(frame, author: str = "Nova") -> NovaEvent | None:
    """One server frame -> NovaEvent, or None when the voice has no business with it.

    A missing audit is NOT_RUN, never PASS. A missing `delivery` on message_end stays None so the
    session can refuse to speak old-schema ends (their error path ends with a diagnostic)."""
    if not isinstance(frame, dict):
        return None
    kind = _KINDS.get(frame.get("type"))
    if kind is None:
        return None
    if kind in ("start", "context", "segment", "end", "error") and frame.get("author") != author:
        return None
    ev = NovaEvent(kind=kind, message_id=_text(frame.get("id")), request_id=_text(frame.get("request_id")),
                   reply_to=_text(frame.get("reply_to")), run_id=_text(frame.get("run_id")),
                   register=_text(frame.get("register")), author=_text(frame.get("author")), raw=frame)
    if kind in ("segment", "end"):
        ev.text = _text(frame.get("content"))
        ev.delivery = frame["delivery"] if isinstance(frame.get("delivery"), str) else None
        audit = frame.get("audit") if isinstance(frame.get("audit"), dict) else {}
        ev.audit = {"status": _text(audit.get("status")) or "NOT_RUN",
                    "reason": _text(audit.get("reason")),
                    "source": _text(audit.get("source")) or "none"}
        for key in ("input_revision", "turn_id"):
            if key in audit:
                ev.audit[key] = audit[key]
    elif kind == "request_end":
        ev.delivery = _text(frame.get("delivery")) or "unavailable"
    elif kind == "error":
        ev.text = _text(frame.get("message"))
    elif kind == "ack":
        ev.text = _text(frame.get("content"))
    return ev


def new_request_id() -> str:
    return uuid.uuid4().hex


class NovaLink:
    def __init__(self, url: str, speaker: str = "Cole", register: str = "voice", author: str = "Nova"):
        if websockets is None:
            raise RuntimeError(
                "the 'websockets' package is required: pip install websockets "
                "(see general_tools/faces/voice_gateway/requirements.txt)")
        self.url = url
        self.speaker = speaker
        self.register = register
        self.author = author
        self._ws = None
        self._stop_waiters = {}

    async def __aenter__(self):
        options = {}
        if self.url in ("ws://127.0.0.1:8765/ws", "ws://localhost:8765/ws", "ws://[::1]:8765/ws"):
            # The standalone voice environment may only have its own directory on sys.path.
            import sys
            from pathlib import Path
            sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
            try:
                from general_tools.faces.nova_chat.chat_access import socket_protocol
            finally:
                sys.path.pop(0)
            options["subprotocols"] = ["nova-chat", await asyncio.to_thread(socket_protocol)]
        self._ws = await websockets.connect(self.url, max_size=8 * 1024 * 1024, **options)
        return self

    async def __aexit__(self, *exc):
        try:
            if self._ws:
                await self._ws.close()
        except Exception:
            pass

    async def say(self, text: str, request_id: str | None = None) -> str:
        """Send one utterance as the speaker. Register the request_id BEFORE calling this, so the
        server's acknowledgement can never outrun the pending entry that should catch it."""
        request_id = request_id or new_request_id()
        await self._ws.send(json.dumps({"type": "message", "content": text, "speaker": self.speaker,
                                        "register": self.register, "request_id": request_id}))
        return request_id

    async def stop(self, request_id: str | None = None, *, timeout_s=2.0):
        """Cancel only the owned request when supplied; never fall back to a global stop.

        Scoped cancellation waits for the receipt consumed by events(), so successful socket
        submission cannot be mistaken for matched cancellation. The existing explicit global
        caller remains supported when request_id is omitted.
        """
        if request_id is None:
            await self._ws.send(json.dumps({"type": "stop"}))
            return None
        if not isinstance(request_id, str) or not request_id:
            raise ValueError("A nonempty request_id is required for scoped cancellation")
        future = asyncio.get_running_loop().create_future()
        self._stop_waiters[request_id] = future
        try:
            await self._ws.send(json.dumps({"type": "stop", "request_id": request_id}))
            return await asyncio.wait_for(future, timeout=timeout_s)
        finally:
            if self._stop_waiters.get(request_id) is future:
                self._stop_waiters.pop(request_id, None)

    async def events(self):
        """Async-generate NovaEvents until the socket closes."""
        async for raw in self._ws:
            try:
                frame = json.loads(raw)
            except Exception:
                continue
            ev = parse_event(frame, self.author)
            if ev is not None:
                if ev.raw.get("type") == "stopped" and ev.request_id:
                    waiter = self._stop_waiters.get(ev.request_id)
                    if waiter is not None and not waiter.done():
                        waiter.set_result(ev.raw.get("matched") is True)
                yield ev
