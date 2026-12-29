# Last updated: 2026-12-29 09:29:44
# @nova: Authenticate read-only gateway requests using one configured Google account or an isolated local preview.
from __future__ import annotations

from functools import partial
import secrets
import time
from dataclasses import dataclass, field


@dataclass(frozen=True)
class GoogleOwner:
    """Backend for native Google ID tokens. Configure both values outside the project."""
    audience: str
    subject: str = field(repr=False)

    def __post_init__(self):
        if not isinstance(self.audience, str) or not isinstance(self.subject, str) or not (
                self.audience.strip() and self.subject.strip()):
            raise ValueError("Configure both a Google client ID and an enrolled account subject.")

    def allows(self, token: str) -> bool:
        # Use Google's maintained verifier. Neither the account nor audience comes from the caller.
        try:
            from google.auth.transport.requests import Request
            from google.oauth2.id_token import verify_oauth2_token
            claims = verify_oauth2_token(token, partial(Request(), timeout=4), self.audience)
            return (claims.get("iss") in ("https://accounts.google.com", "accounts.google.com")
                    and claims.get("aud") == self.audience
                    and claims.get("sub") == self.subject
                    and type(claims.get("exp")) is int and claims["exp"] > time.time())
        except Exception:
            return False


class PreviewAccess:
    """Short-lived, per-process local preview. No fallback from Google sign-in."""
    def __init__(self):
        self.token = secrets.token_urlsafe(32)
        self.expires = time.monotonic() + 900

    def allows(self, token: str) -> bool:
        return time.monotonic() < self.expires and secrets.compare_digest(token, self.token)
