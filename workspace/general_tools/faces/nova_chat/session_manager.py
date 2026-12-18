# @nova: Manage body-stored chat sessions and metadata without confusing concurrent conversation owners.
# Last updated: 2026-10-06 03:11:56
"""
nova_chat/session_manager.py -- Persistent Session Management
=============================================================
Manages multiple chat sessions with compression for inactive ones.

- sessions_index.json: lightweight metadata for all sessions (always in RAM)
- Active session: Transcript in memory, raw .jsonl on disk
- Unreferenced inactive sessions: compressed .jsonl.gz
- Queued/running sessions: pinned Transcript identity, raw JSONL retained until last release

Only the user (Cole) can switch active sessions.
Switching reuses a pinned Transcript and defers its compression until all accepted work releases it.
"""
_NOVA_WORKSPACE_ROOT = next((_p for _p in __import__("pathlib").Path(__file__).resolve().parents if (_p / "nova_body" / "nova_paths.py").is_file()), __import__("pathlib").Path(__file__).resolve().parents[3])
__import__("sys").path.append(str(_NOVA_WORKSPACE_ROOT)) if str(_NOVA_WORKSPACE_ROOT) not in __import__("sys").path else None

# Body-owned paths also work when this tool is launched directly.
import sys as _nova_path_sys
from pathlib import Path as _NovaPath
_nova_path_sys.path.insert(0, str((_NOVA_WORKSPACE_ROOT / 'nova_body')))
from nova_paths import body_path
import gzip
import json
import os
import shutil
import uuid
from datetime import datetime
from pathlib import Path

from general_tools.faces.nova_chat.transcript import Transcript

WORKSPACE_DIR   = (
    Path(os.environ["NOVA_WORKSPACE"])
    if "NOVA_WORKSPACE" in os.environ
    else _NOVA_WORKSPACE_ROOT
)
SESSIONS_DIR    = body_path('logs', workspace=WORKSPACE_DIR) / "chat_sessions"
INDEX_PATH      = SESSIONS_DIR / "sessions_index.json"
MAX_NAME_CHARS  = 40


class SessionMeta:
    """Lightweight session metadata -- always kept in RAM."""
    def __init__(self, session_id: str, name: str = "", created: str = "",
                 last_active: str = "", message_count: int = 0, preview: str = ""):
        self.session_id   = session_id
        self.name         = name or f"Session {session_id[:6]}"
        self.created      = created or datetime.now().isoformat()
        self.last_active  = last_active or datetime.now().isoformat()
        self.message_count = message_count
        self.preview      = preview  # last message snippet

    def to_dict(self) -> dict:
        return {
            "session_id":    self.session_id,
            "name":          self.name,
            "created":       self.created,
            "last_active":   self.last_active,
            "message_count": self.message_count,
            "preview":       self.preview,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "SessionMeta":
        return cls(**d)


class SessionManager:
    """
    Manages all chat sessions.
    One instance lives for the lifetime of the server process.
    """

    def __init__(self):
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
        self._index: dict[str, SessionMeta] = {}   # session_id -> meta
        self._active_id: str = ""
        self._active_transcript: Transcript | None = None
        self._retained: dict[str, tuple[Transcript, int]] = {}

        self._load_index()

        # Resume most recent session, or create a fresh one
        if self._index:
            most_recent = max(self._index.values(), key=lambda m: m.last_active)
            self._activate(most_recent.session_id)
        else:
            self.new_session()

    # ── Index persistence ──────────────────────────────────────────────────────

    def _load_index(self):
        if INDEX_PATH.exists():
            try:
                data = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
                for d in data:
                    meta = SessionMeta.from_dict(d)
                    # Only keep sessions that still have files on disk
                    if self._session_exists(meta.session_id):
                        self._index[meta.session_id] = meta
            except Exception as e:
                print(f"[sessions] Index load error: {e}")

    def _save_index(self):
        try:
            data = [m.to_dict() for m in self._index.values()]
            temporary = INDEX_PATH.with_name(INDEX_PATH.name + ".tmp")
            temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
            os.replace(temporary, INDEX_PATH)
        except Exception as e:
            print(f"[sessions] Index save error: {e}")

    # ── File paths ─────────────────────────────────────────────────────────────

    def _jsonl_path(self, session_id: str) -> Path:
        return SESSIONS_DIR / f"{session_id}_chat.jsonl"

    def _gz_path(self, session_id: str) -> Path:
        return SESSIONS_DIR / f"{session_id}_chat.jsonl.gz"

    def _session_exists(self, session_id: str) -> bool:
        return (self._jsonl_path(session_id).exists() or
                self._gz_path(session_id).exists())

    # ── Compression ────────────────────────────────────────────────────────────

    def _compress(self, session_id: str):
        """Publish a complete gzip before removing raw data; pinned writers keep JSONL."""
        if session_id in self._retained:
            return
        raw = self._jsonl_path(session_id)
        gz = self._gz_path(session_id)
        temporary = gz.with_name(gz.name + ".tmp")
        if raw.exists():
            try:
                with open(raw, "rb") as f_in:
                    with gzip.open(temporary, "wb", compresslevel=6) as f_out:
                        shutil.copyfileobj(f_in, f_out)
                os.replace(temporary, gz)
                raw.unlink()
            finally:
                temporary.unlink(missing_ok=True)

    def _decompress(self, session_id: str):
        """Publish a complete decompressed log; existing raw JSONL is authoritative."""
        raw = self._jsonl_path(session_id)
        gz = self._gz_path(session_id)
        temporary = raw.with_name(raw.name + ".tmp")
        if gz.exists() and not raw.exists():
            try:
                with gzip.open(gz, "rb") as f_in:
                    with open(temporary, "wb") as f_out:
                        shutil.copyfileobj(f_in, f_out)
                os.replace(temporary, raw)
            finally:
                temporary.unlink(missing_ok=True)

    def retain(self, session_id: str, transcript: Transcript) -> bool:
        """Pin the canonical transcript before accepted work can outlive a face switch."""
        if session_id not in self._index or getattr(transcript, "session_id", None) != session_id:
            return False
        previous = self._retained.get(session_id)
        if previous is not None:
            if previous[0] is not transcript:
                return False
            self._retained[session_id] = (transcript, previous[1] + 1)
            return True
        if self._active_id != session_id or self._active_transcript is not transcript:
            return False  # do not resurrect a stale object after a session was reloaded
        self._retained[session_id] = (transcript, 1)
        return True

    def retain_existing(self, session_id: str):
        """Open/pin a recovered session without changing the user's selected conversation."""
        if session_id not in self._index:
            return None
        previous = self._retained.get(session_id)
        if previous is not None:
            self._retained[session_id] = (previous[0], previous[1] + 1)
            return previous[0]
        if session_id == self._active_id:
            self.retain(session_id, self._active_transcript)
            return self._active_transcript
        self._decompress(session_id)
        transcript = Transcript(session_id=session_id)
        raw = self._jsonl_path(session_id)
        if raw.exists():
            # Recovery must not publish over a partially loaded/corrupt history.
            messages = [json.loads(line) for line in raw.read_text(encoding="utf-8").splitlines() if line.strip()]
            transcript.messages.extend(messages)
        self._retained[session_id] = (transcript, 1)
        return transcript

    def release(self, session_id: str, transcript: Transcript) -> bool:
        """Release one accepted request; the last inactive writer can now be compressed."""
        previous = self._retained.get(session_id)
        if previous is None or previous[0] is not transcript:
            return False
        if previous[1] > 1:
            self._retained[session_id] = (transcript, previous[1] - 1)
            return True
        del self._retained[session_id]
        if session_id != self._active_id:
            transcript.flush_all()
            try:
                self._compress(session_id)
            except OSError as error:
                # The full raw file survives failed gzip publication; cleanup must
                # still release other requests and report their terminal outcomes.
                print(f"[sessions] Deferred compression failed for {session_id}: {error}")
        return True

    # ── Session lifecycle ──────────────────────────────────────────────────────

    def new_session(self, name: str = "") -> str:
        """Create a new blank session, make it active. Returns session_id."""
        # Flush and compress current active session first
        self._flush_active()

        session_id = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        if session_id in self._index or self._session_exists(session_id):
            session_id += "_" + uuid.uuid4().hex[:8]
        meta = SessionMeta(session_id=session_id, name=name or "New Session")
        self._index[session_id] = meta
        self._save_index()

        self._active_id = session_id
        self._active_transcript = Transcript(session_id=session_id)
        print(f"[sessions] New session: {session_id}")
        return session_id

    def switch_session(self, session_id: str) -> bool:
        """
        Switch active session. Cole-only operation.
        Returns True on success, False if session not found.
        """
        if session_id == self._active_id:
            return True
        if session_id not in self._index:
            return False

        self._flush_active()
        self._activate(session_id)
        return True

    def _activate(self, session_id: str):
        """Load a session from disk into memory."""
        retained = self._retained.get(session_id)
        if retained is not None:
            self._active_id = session_id
            self._active_transcript = retained[0]
        else:
            self._decompress(session_id)
            self._active_id = session_id
            self._active_transcript = Transcript(session_id=session_id)

            # Load existing messages from disk
            raw = self._jsonl_path(session_id)
            if raw.exists():
                try:
                    with open(raw, encoding="utf-8") as f:
                        for line in f:
                            line = line.strip()
                            if line:
                                msg = json.loads(line)
                                self._active_transcript.messages.append(msg)
                except Exception as e:
                    print(f"[sessions] Load error for {session_id}: {e}")

        # Update last_active
        if session_id in self._index:
            self._index[session_id].last_active = datetime.now().isoformat()
            self._save_index()

        count = len(self._active_transcript.messages)
        print(f"[sessions] Activated {session_id} ({count} messages)")

        # Flush all in-memory messages to disk.  This recovers any messages
        # that were added to the session after the last successful _persist()
        # call — e.g. if individual appends were silently failing mid-session.
        self._active_transcript.flush_all()

    def _flush_active(self):
        """Compress the current active session to disk."""
        if self._active_id and self._active_id in self._index:
            self._active_transcript.flush_all()
            self._compress(self._active_id)
        self._active_id = ""
        self._active_transcript = None

    def rename_session(self, session_id: str, new_name: str) -> bool:
        """Rename a session. Returns True on success."""
        if session_id not in self._index:
            return False
        self._index[session_id].name = new_name[:MAX_NAME_CHARS]
        self._save_index()
        return True

    def delete_session(self, session_id: str) -> bool:
        """Delete a session permanently. Cannot delete active session."""
        if session_id == self._active_id or session_id in self._retained:
            return False
        if session_id not in self._index:
            return False
        self._jsonl_path(session_id).unlink(missing_ok=True)
        self._gz_path(session_id).unlink(missing_ok=True)
        del self._index[session_id]
        self._save_index()
        return True

    def archive_session(self, session_id: str) -> bool:
        """Move a session to logs/chat_sessions/archives/. Cannot archive active session."""
        if session_id == self._active_id or session_id in self._retained:
            return False
        if session_id not in self._index:
            return False
        archive_dir = SESSIONS_DIR / "archives"
        archive_dir.mkdir(parents=True, exist_ok=True)
        # Move .jsonl or .jsonl.gz — whichever exists
        for src in [self._jsonl_path(session_id), self._gz_path(session_id)]:
            if src.exists():
                dst = archive_dir / src.name
                src.rename(dst)
        del self._index[session_id]
        self._save_index()
        return True

    # ── Accessors ──────────────────────────────────────────────────────────────

    @property
    def active(self) -> Transcript:
        return self._active_transcript

    @property
    def active_id(self) -> str:
        return self._active_id

    def get_all_meta(self) -> list[dict]:
        """Return all session metadata sorted by last_active descending."""
        return [
            m.to_dict()
            for m in sorted(
                self._index.values(),
                key=lambda m: m.last_active,
                reverse=True
            )
        ]

    def update_meta_from_message(self, msg: dict, *, session_id=None, transcript=None):
        """Update the owning session even if the face selected another conversation."""
        session_id = self._active_id if session_id is None else session_id
        transcript = self._active_transcript if transcript is None else transcript
        if session_id not in self._index:
            return
        if not msg or "author" not in msg:
            return
        meta = self._index[session_id]
        meta.message_count = len(transcript.messages)
        meta.last_active   = datetime.now().isoformat()
        meta.preview       = msg.get("content", "")[:60]

        # Auto-name from first Cole message
        if (meta.name in ("New Session", f"Session {session_id[:6]}")
                and msg.get("author") == "Cole" and "content" in msg):
            meta.name = msg["content"][:MAX_NAME_CHARS]

        self._save_index()
