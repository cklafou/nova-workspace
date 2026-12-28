# Last updated: 2026-12-29 07:35:36
# @nova: Share one per-launch credential between Nova's own local programs, out of reach of web pages.
"""A local port answers anything on this PC, including any web page open in a browser.

A service that has bound its port publishes a random token to a private file under the user's
local application data. Nova's own programs read it and send it as a Bearer header. The file is
outside the repository and the Drive folders, and a restart replaces the token.

Never put the token in a URL, a page, a log line or a child process environment.
"""
import json
import os
import secrets
import tempfile
import time
from pathlib import Path

SERVICES = {"launcher", "novachat"}      # port 8799 and port 8765


def _path(service: str) -> Path:
    if service not in SERVICES:
        raise ValueError(f"Unknown local service: {service!r}")
    return Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Project_Nova" / "sessions" / f"{service}.json"


def _read(service: str) -> dict:
    path = _path(service)
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def new_token() -> str:
    return secrets.token_urlsafe(32)


def publish(service: str, port: int, token: str) -> None:
    """Call only after the port is bound, so a second launch cannot replace a live token."""
    path = _path(service)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, pending = tempfile.mkstemp(prefix=f".{service}-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            json.dump({"port": port, "pid": os.getpid(), "token": token}, out)
        for attempt in range(10):
            try:
                os.replace(pending, path)
                return
            except PermissionError:      # Windows refuses while a client has the old file open
                if attempt == 9:
                    raise
                time.sleep(0.05)
    finally:
        Path(pending).unlink(missing_ok=True)


def headers(service: str) -> dict:
    """Read the file on every call, so clients survive a service restart. Empty when it is down."""
    token = _read(service).get("token")
    if not isinstance(token, str) or not token.isascii() or not token.replace("-", "").replace("_", "").isalnum():
        return {}
    return {"Authorization": f"Bearer {token}"}


def accepts(token: str, supplied: list) -> bool:
    """Check every Authorization value of a request against the service's own token."""
    expected = f"Bearer {token}".encode()
    return bool(token) and len(supplied) == 1 and secrets.compare_digest(supplied[0].encode("utf-8", "replace"), expected)


def clear(service: str, token: str) -> None:
    """Remove the file on shutdown, unless a newer launch already owns it."""
    if _read(service).get("token") == token:
        try:
            _path(service).unlink(missing_ok=True)
        except OSError:
            pass                         # a stale token opens nothing once the port is closed
