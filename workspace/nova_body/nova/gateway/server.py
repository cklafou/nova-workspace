# Last updated: 2026-12-29 04:28:44
# @nova: Serve the mobile preview and two protected read-only API operations on an explicit local origin.
from __future__ import annotations

from pathlib import Path

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from .access import GoogleOwner, PreviewAccess
from .routes import Gateway

ASSETS = Path(__file__).resolve().parent
HEADERS = {
    "Cache-Control": "no-store",
    "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; "
                               "connect-src 'self'; img-src 'self'; frame-ancestors 'none'; "
                               "base-uri 'none'; form-action 'none'",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
}
STATIC = {"/": ("phone.html", "text/html"), "/phone.css": ("phone.css", "text/css"),
          "/phone.js": ("phone.js", "text/javascript")}


def create_app(port: int, access: PreviewAccess | GoogleOwner, gateway=None):
    if not isinstance(access, (PreviewAccess, GoogleOwner)):
        raise ValueError("Choose one authentication method.")
    gateway = gateway or Gateway()
    host = f"127.0.0.1:{port}"
    origin = "http://" + host

    async def dispatch(request: Request):
        headers = request.headers
        path = request.scope["path"]
        if (not request.client or request.client.host != "127.0.0.1"
                or headers.getlist("host") != [host]
                or headers.getlist("origin") not in ([], [origin])
                or headers.get("sec-fetch-site") not in (None, "same-origin", "none")
                or any(k == "forwarded" or k.startswith("x-forwarded-") for k in headers)):
            return JSONResponse({"error": "forbidden"}, 403, HEADERS)
        if (request.scope["query_string"] or request.scope.get("raw_path") != path.encode()
                or "//" in path or ".." in path):
            return JSONResponse({"error": "invalid"}, 400, HEADERS)
        if path in STATIC and isinstance(access, PreviewAccess):
            name, mime = STATIC[path]
            return Response((ASSETS / name).read_bytes(), media_type=mime, headers=HEADERS)
        credentials = headers.getlist("authorization")
        token = credentials[0][7:] if len(credentials) == 1 and credentials[0].startswith("Bearer ") else ""
        if not (token and len(token) <= 8192 and token.isascii() and token.isprintable()
                and " " not in token and await run_in_threadpool(access.allows, token)):
            return JSONResponse({"error": "unauthorized"}, 401, HEADERS)
        if path == "/v1/manifest":
            return JSONResponse(await run_in_threadpool(gateway.snapshot), headers=HEADERS)
        if path.startswith("/v1/read/"):
            status, data = await run_in_threadpool(gateway.read, path[len("/v1/read/"):],
                                                   headers.get("x-nova-revision", ""))
            return JSONResponse(data, status, HEADERS)
        return JSONResponse({"error": "missing"}, 404, HEADERS)

    return Starlette(routes=[Route("/{path:path}", dispatch, methods=["GET"])])
