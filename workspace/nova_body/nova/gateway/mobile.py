# Last updated: 2026-12-28 23:14:54
# @nova: Pair a single owner device and expose fixed Observatory capabilities through an authenticated private transport.
from __future__ import annotations

import asyncio
import base64
import collections
import hashlib
import hmac
import io
import json
import os
import re
import secrets
import tempfile
import threading
import time
from pathlib import Path

from starlette.applications import Starlette
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from .companion import Problem
from .routes import orient_status
from .server import HEADERS

ASSETS = Path(__file__).resolve().parent
PUBLIC = {
    "": ("orbit.html", "text/html"),
    "orbit.css": ("orbit.css", "text/css"),
    "orbit.js": ("orbit.js", "text/javascript"),
    "sw.js": ("sw.js", "text/javascript"),
    "app.webmanifest": ("app.webmanifest", "application/manifest+json"),
    "192.png": ("192.png", "image/png"),
    "512.png": ("512.png", "image/png"),
}
POLICY = {
    **HEADERS,
    "Content-Security-Policy": HEADERS["Content-Security-Policy"]
    + "; manifest-src 'self'; worker-src 'self'; object-src 'none'",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}
COOKIE = "__Host-observatory"
ID = re.compile(r"[a-f0-9]{32}\Z")


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def clean_image(raw):
    """Accept one bounded JPEG from the phone picker and strip metadata before it reaches NovaChat."""
    from PIL import Image

    try:
        buf = base64.b64decode(raw, validate=True)
        with Image.open(io.BytesIO(buf), formats=["JPEG"]) as src:
            if max(src.size) > 1600 or src.width * src.height > 2560000:
                raise ValueError
            rgb = src.convert("RGB")
            rgb.info.clear()
            out = io.BytesIO()
            rgb.save(out, format="JPEG", quality=88)
        if out.tell() > 2000000:
            raise ValueError
        return "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode(
            "ascii"
        )
    except (OSError, ValueError, TypeError, Image.DecompressionBombError):
        raise Problem("bad_image", 400)


class Pairing:
    """Consent starts on the PC. The network supplies the owner and stable device ID on every call."""

    def __init__(self, folder):
        self.lock = threading.RLock()
        self.secret = secrets.token_urlsafe(36)
        self.path = folder / "paired.json"
        self.origin = ""
        self.port = 0
        self.record = {}
        self.code = self.expires = None
        self.tries = 0
        self.limits = collections.defaultdict(collections.deque)
        try:
            self.record = json.loads(self.path.read_text())
            if not isinstance(self.record, dict):
                self.record = {}
        except (OSError, ValueError):
            pass

    def issue(self):
        with self.lock:
            self.code = f"{secrets.randbelow(100000000):08d}"
            self.expires = time.monotonic() + 600
            self.tries = 0
            return self.code

    def revoke(self):
        with self.lock:
            self.record = {}
            self.code = None
            self.path.unlink(missing_ok=True)

    def pair(self, device, code):
        with self.lock:
            if not self.code or time.monotonic() > self.expires or self.tries >= 5:
                raise Problem("expired", 403)
            self.tries += 1
            if (
                not isinstance(code, str)
                or not code.isascii()
                or not hmac.compare_digest(code, self.code)
            ):
                raise Problem("invalid_code", 403)
            token = secrets.token_urlsafe(32)
            record = {
                "device": digest(device),
                "token": digest(token),
                "until": time.time() + 30 * 86400,
            }
            with tempfile.NamedTemporaryFile(dir=self.path.parent, delete=False) as tmp:
                tmp.write(json.dumps(record).encode())
                tmp.flush()
                os.fsync(tmp.fileno())
            os.replace(tmp.name, self.path)
            self.record, self.code = record, None
            return token

    def valid(self, device, token):
        with self.lock:
            r = self.record
            return (
                isinstance(token, str)
                and bool(token)
                and r.get("device") == digest(device)
                and r.get("until", 0) > time.time()
                and hmac.compare_digest(r.get("token", ""), digest(token))
            )

    def rate(self, write):
        q = self.limits[write]
        now = time.monotonic()
        while q and q[0] <= now - 60:
            q.popleft()
        if len(q) >= (30 if write else 220):
            raise Problem("slow_down", 429)
        q.append(now)


class Mobile:
    def __init__(self, link, companion, workspace):
        self.link, self.c, self.workspace = link, companion, workspace
        self.state, self.checked = {}, -100
        self.orient, self.queried = "unavailable", -100

    async def manifest(self):
        if time.monotonic() - self.queried > 30:
            self.orient = await asyncio.to_thread(
                orient_status, self.workspace / "nova_body"
            )
            self.queried = time.monotonic()
        actions = ["status"]
        if time.monotonic() - self.checked > 2:
            self.state = await self.c.snapshot()
            self.checked = time.monotonic()
        if self.state.get("room"):
            actions += ["room", "workshop"]
        if self.state.get("mode") == "on":
            actions += ["chat", "nova", "stop"]
        if self.state.get("canStart"):
            actions += ["start"]
        if self.c.files.reader:
            actions += ["files", "source"]
        details = {"orient": self.orient, "actions": actions, "schema": 2}
        rev = digest(json.dumps([details["schema"], actions]))[:20]
        return {**details, "revision": rev, "status": self.state}

    async def handle(self, request):
        try:
            return await self.dispatch(request)
        except Problem as exc:
            return JSONResponse({"error": exc.key}, exc.status, POLICY)
        except Exception:  # noqa: BLE001 - redact internal errors at the device boundary
            return JSONResponse(
                {"error": "uncertain" if request.method == "POST" else "unavailable"},
                503,
                POLICY,
            )

    async def dispatch(self, request):
        h = request.headers
        link = self.link
        path = request.scope["path"]
        post = request.method == "POST"

        def one(field, default=""):
            values = h.getlist(field)
            if len(values) > 1:
                raise Problem("forbidden", 403)
            return values[0] if values else default

        device = one("x-verified-device")
        if not (
            request.client
            and request.client.host == "127.0.0.1"
            and link.origin
            and one("host") == f"127.0.0.1:{link.port}"
            and hmac.compare_digest(
                one("x-internal-secret").encode(), link.secret.encode()
            )
            and re.fullmatch(r"[1-9][0-9]{0,19}/[A-Za-z0-9_-]{1,128}", device)
            and one("origin") in (("", link.origin) if not post else (link.origin,))
            and one("sec-fetch-site") in ("", "same-origin", "none")
            and not any(k == "forwarded" or k.startswith("x-forwarded-") for k in h)
        ):
            raise Problem("forbidden", 403)
        if (
            request.scope["query_string"]
            or request.scope.get("raw_path") != path.encode()
            or "//" in path
            or ".." in path
        ):
            raise Problem("invalid", 400)
        if not post and path[1:] in PUBLIC:
            name, mime = PUBLIC[path[1:]]
            return Response(
                (ASSETS / name).read_bytes(), media_type=mime, headers=POLICY
            )
        if one("x-observatory") != "2" or one("sec-fetch-site") not in (
            "",
            "same-origin",
        ):
            raise Problem("forbidden", 403)
        if path != "/do/stop":
            link.rate(post)
        body = {}
        if post:
            limit = 1600000 if path == "/do/nova" else 32768
            if (
                one("content-type") != "application/json"
                or not 0 < int(one("content-length", "0")) <= limit
            ):
                raise Problem("invalid", 400)
            try:
                body = json.loads(await request.body())
            except (ValueError, RecursionError):
                raise Problem("invalid", 400)
            if not isinstance(body, dict) or any(type(v) != str for v in body.values()):
                raise Problem("invalid", 400)
        if path == "/pair" and post and set(body) == {"code"}:
            token = link.pair(device, body["code"])
            res = JSONResponse({"paired": True}, headers=POLICY)
            res.set_cookie(
                COOKIE,
                token,
                secure=True,
                httponly=True,
                samesite="strict",
                max_age=30 * 86400,
                path="/",
            )
            return res
        if not link.valid(device, request.cookies.get(COOKIE)):
            raise Problem("pair", 401)
        if path == "/forget" and post and not body:
            link.revoke()
            res = JSONResponse({"forgotten": True}, headers=POLICY)
            res.delete_cookie(COOKIE, secure=True, httponly=True, samesite="strict")
            return res
        if path == "/manifest" and not post:
            return JSONResponse(await self.manifest(), headers=POLICY)
        read = re.fullmatch(r"/get/([a-z]+)(?:/([0-9a-f]+))?", path)
        write = re.fullmatch(r"/do/(workshop|nova|stop|start)", path)
        if not (write if post else read):
            raise Problem("missing", 404)
        name = (write if post else read)[1]
        if name != "stop" or not post:
            info = await self.manifest()
            if name not in info["actions"]:
                raise Problem("missing", 404)
            if one("x-nova-revision") != info["revision"]:
                raise Problem("refresh", 409)
        if post:
            needed = {
                "workshop": {"id", "text"},
                "nova": {"id", "text", "thread"},
                "stop": {"id", "thread", "target"},
                "start": {"id"},
            }[name]
            if name == "nova" and "image" in body:
                needed.add("image")
                body["image"] = await asyncio.to_thread(clean_image, body["image"])
            if (
                set(body) != needed
                or not ID.fullmatch(body["id"])
                or ("target" in body and not ID.fullmatch(body["target"]))
                or ("thread" in body and not 0 < len(body["thread"]) <= 180)
                or ("text" in body and not 0 < len(body["text"].strip()) <= 6000)
            ):
                raise Problem("invalid", 400)
            if not link.valid(device, request.cookies.get(COOKIE)):
                raise Problem("pair", 401)
            body["key"] = body.pop("id")
            result = await self.c.act(name, **body)
            self.checked = -100
        elif name == "source" and read[2] and len(read[2]) == 24:
            result = await self.c.files.read(read[2])
        elif name == "room" and read[2] and read[2].isdecimal() and len(read[2]) <= 12:
            result = await self.c.events(int(read[2]))
        elif name == "files" and not read[2]:
            result = {"files": await self.c.files.list()}
        elif name == "chat" and not read[2]:
            result = await self.c.enter()
        elif name == "status" and not read[2]:
            result = info["status"]
        else:
            raise Problem("missing", 404)
        return JSONResponse(result, headers=POLICY)

    def app(self):
        return Starlette(
            routes=[Route("/{path:path}", self.handle, methods=["GET", "POST"])]
        )
