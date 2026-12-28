# Last updated: 2026-12-28 20:26:57
# @nova: Require the local controller origin for browser calls and a per-worker credential before WebSocket admission.
"""The chat worker trusts local programs. Never proxy this private interface to the internet."""
import json
import secrets

CHAT_HOSTS = {"127.0.0.1:8765", "localhost:8765", "[::1]:8765"}
DESK = "http://127.0.0.1:8767"
LOCAL = {"127.0.0.1", "::1", "::ffff:127.0.0.1"}
TICKET_PATH = "/api/local/ws-ticket"
PROTOCOL = "nova-session."


def _valid_context(scope, headers):
    """Accept exactly one known authority. Do not trust a browser or proxy's claim of locality."""
    hosts = headers.getlist("host")
    if len(hosts) != 1 or hosts[0].lower() not in CHAT_HOSTS:
        return False
    if any(h in ("forwarded", "x-real-ip") or h.startswith("x-forwarded-") for h in headers):
        return False
    origins = headers.getlist("origin")
    sites = headers.getlist("sec-fetch-site")
    if len(origins) > 1 or len(sites) > 1:
        return False
    origin = origins[0] if origins else None
    site = sites[0] if sites else None
    own = "http://" + hosts[0].lower()
    desk = hosts[0] == "127.0.0.1:8765" and origin == DESK
    if scope["type"] == "websocket":
        if site and not origin:
            return False
        if desk:
            return site in (None, "same-site")
        return origin in (None, own) and site in (None, "same-origin")
    # Observatory embeds the controller UI. No other cross-origin API calls are needed.
    if (scope["path"] == "/" and scope["method"] == "GET"
            and headers.get("sec-fetch-dest") in ("iframe", "document")
            and site in (None, "none", "same-origin", "same-site")
            and origin in (None, own, DESK)):
        return True
    if origin not in (None, own) or site not in (None, "same-origin", "none"):
        return False
    if site == "none" and scope["method"] not in ("GET", "HEAD"):
        return False
    return True


PEERS = {"codex": "Codex", "claude": "Claude"}


def authenticate_peer(headers):
    """The regular local ticket is mandatory too. Never derive a peer from chat text."""
    claims = headers.getlist("x-nova-peer")
    if not claims:
        return None
    auth = headers.getlist("authorization")
    if (len(claims) != 1 or claims[0] not in PEERS or len(auth) != 1
            or "origin" in headers or "sec-fetch-site" in headers):
        raise ValueError("Invalid local peer")
    from general_tools.faces.nova_chat.collaboration import default_directory
    try:
        path = default_directory() / "credentials.json"
        token = json.loads(path.read_text(encoding="utf-8-sig"))["tokens"][claims[0]]
        if (isinstance(token, str) and len(token) >= 32 and token.isascii()
                and secrets.compare_digest(auth[0].encode(), ("Bearer " + token).encode())):
            return PEERS[claims[0]]
    except (OSError, LookupError, ValueError, TypeError):
        pass
    raise ValueError("Invalid local peer")


class ChatAccess:
    """Gate both ASGI transports before the controller can read a body or publish any history."""

    def __init__(self, app):
        self.app = app
        self._ticket = secrets.token_urlsafe(32)
        self.rejected_nonlocal = 0

    async def __call__(self, scope, receive, send):
        from starlette.datastructures import Headers
        from starlette.responses import JSONResponse
        kind = scope["type"]
        if kind not in ("http", "websocket"):
            return await self.app(scope, receive, send)
        headers = Headers(scope=scope)
        local = (scope.get("client") or ("",))[0] in LOCAL
        if not local:
            # Keep a per-worker count without recording request details or credentials.
            self.rejected_nonlocal += 1
        valid = local and _valid_context(scope, headers)
        if kind == "websocket":
            protocols = scope.get("subprotocols", [])
            if not (valid and scope["path"] == "/ws" and len(protocols) == 2
                    and protocols[0] == "nova-chat" and protocols[1].isascii()
                    and secrets.compare_digest(protocols[1], PROTOCOL + self._ticket)):
                return await send({"type": "websocket.close", "code": 1008})
            try:
                peer = authenticate_peer(headers)
            except ValueError:
                return await send({"type": "websocket.close", "code": 1008})
            if "origin" in headers:
                scope = dict(scope, nova_local_page=True)
            if peer:
                scope = dict(scope, nova_peer=peer, headers=[
                    (k, v) for k, v in scope["headers"] if k.lower() != b"authorization"])
            # Never reflect the credential as a selected subprotocol.
            async def negotiate(message):
                if message["type"] == "websocket.accept":
                    message["subprotocol"] = "nova-chat"
                await send(message)
            return await self.app(scope, receive, negotiate)
        if not valid:
            return await JSONResponse({"error": "Invalid local request"}, 403)(scope, receive, send)
        if scope["path"] == TICKET_PATH:
            if (scope["method"] != "GET"
                    or headers.getlist("x-nova-socket") != ["1"]):
                return await JSONResponse({"error": "Local client required"}, 403)(scope, receive, send)
            reply = JSONResponse({"protocol": PROTOCOL + self._ticket}, headers={
                "Cache-Control": "no-store", "Cross-Origin-Resource-Policy": "same-origin",
                "X-Content-Type-Options": "nosniff"})
            return await reply(scope, receive, send)

        async def deliver(message):
            if message["type"] == "http.response.start":
                message.setdefault("headers", []).append((
                    b"content-security-policy", b"frame-ancestors 'self' http://127.0.0.1:8767"))
            await send(message)
        return await self.app(scope, receive, deliver)


def socket_protocol():
    """Fetch from the fixed local controller only. Never follow a redirect or use a proxy."""
    from http.client import HTTPConnection
    conn = HTTPConnection("127.0.0.1", 8765, timeout=4)
    try:
        conn.request("GET", TICKET_PATH, headers={"X-Nova-Socket": "1"})
        response = conn.getresponse()
        if response.status != 200:
            raise OSError("Local NovaChat session unavailable")
        import re
        payload = json.loads(response.read(512))
        value = payload.get("protocol") if isinstance(payload, dict) else None
        if not isinstance(value, str) or not re.fullmatch(r"nova-session\.[a-zA-Z0-9_-]{43}", value):
            raise ValueError("Invalid NovaChat credential")
        return value
    finally:
        conn.close()
