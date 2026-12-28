# @nova: Store and retrieve Nova semantic memories with a single shared LanceDB store per process.
# Last updated: 2026-12-29 08:28:54
"""
nova/memory/memory_store.py — Semantic + Episodic Memory Store
==============================================================
Renamed from store.py (Step 2 anatomical restructure, 2026-05-08).
LanceDB-backed sovereign memory store for Nova.

Two tables:
  nova_text    — conversation turns, notes, file knowledge  (384-dim MiniLM)
  nova_visual  — screenshots, image attachments, video frames (512-dim CLIP)

Design principles:
  • Disk-native: only loads the relevant fragment on each query, not the whole DB
  • Dedup: content-hash check prevents storing the same memory twice
  • Category-tagged: auto-categorised so Nova can filter (financial, technical, etc.)
  • Session-aware: each conversation has a session_id for pruning old sessions
  • Graceful degradation: if LanceDB or embedder fails, NovaMemoryStore silently
    no-ops — the rest of the server keeps working
"""
from __future__ import annotations
# Support direct script execution from any working directory.
if __package__ in (None, ''):
    import sys as _bootstrap_sys
    from pathlib import Path as _BootstrapPath
    _bootstrap_sys.path.insert(0, str(_BootstrapPath(__file__).resolve().parents[2]))
from nova_paths import BODY_ROOT as _NOVA_BODY_ROOT, WORKSPACE_ROOT as _NOVA_WORKSPACE_ROOT

from nova_paths import body_path

import os
import threading
import time
import uuid
import re
from pathlib import Path
from typing import Optional

# ── DB Path ──────────────────────────────────────────────────────────────────

WORKSPACE_DIR = (
    Path(os.environ["NOVA_WORKSPACE"]) if "NOVA_WORKSPACE" in os.environ
    else _NOVA_BODY_ROOT
)
DB_PATH = str(body_path('nova_memory_db'))

# ── Category rules ───────────────────────────────────────────────────────────

_CATEGORY_RULES: list[tuple[str, re.Pattern]] = [
    ("financial",  re.compile(r"\b(trading|stock|ticker|thinkorswim|position|portfolio|"
                               r"market|candle|chart|option|futures|pnl|profit|loss|"
                               r"wallet|crypto|bitcoin|price|spread|leverage)\b", re.I)),
    ("technical",  re.compile(r"\b(python|server|llama|code|bug|fix|error|deploy|"
                               r"function|class|import|api|endpoint|script|cuda|gpu|"
                               r"vram|gguf|token|model|inference|prompt|lancedb)\b", re.I)),
    ("project",    re.compile(r"\b(nova|egpu|oculink|project nova|sovereign|"
                               r"nova_chat|llama\.cpp|qwen)\b", re.I)),
    ("personal",   re.compile(r"\b(cole|feeling|day|relationship|goal|coffee|morning|"
                               r"night|tired|excited|sleep|friend|family|mood)\b", re.I)),
]


def may_become_memory(audit):
    """Keep rejected or indeterminate claims in history without training future recall on them.

    NOT_RUN retains ordinary unchecked conversation. An unknown or malformed audit
    cannot opt an unsupported reply back into the semantic index.
    """
    return isinstance(audit, dict) and audit.get("status") in ("PASS", "NOT_RUN")


def _classify(text: str) -> str:
    for cat, pat in _CATEGORY_RULES:
        if pat.search(text):
            return cat
    return "general"


# ── Schema helpers ───────────────────────────────────────────────────────────

def _text_schema():
    import pyarrow as pa
    return pa.schema([
        pa.field("id",          pa.utf8()),
        pa.field("content",     pa.utf8()),
        pa.field("vector",      pa.list_(pa.float32(), 384)),
        pa.field("category",    pa.utf8()),
        pa.field("source",      pa.utf8()),
        pa.field("session_id",  pa.utf8()),
        pa.field("author",      pa.utf8()),
        pa.field("content_hash",pa.utf8()),
        pa.field("timestamp",   pa.float64()),
    ])


def _visual_schema():
    import pyarrow as pa
    return pa.schema([
        pa.field("id",          pa.utf8()),
        pa.field("caption",     pa.utf8()),
        pa.field("vector",      pa.list_(pa.float32(), 512)),
        pa.field("category",    pa.utf8()),
        pa.field("source",      pa.utf8()),
        pa.field("session_id",  pa.utf8()),
        pa.field("filename",    pa.utf8()),
        pa.field("content_hash",pa.utf8()),
        pa.field("timestamp",   pa.float64()),
    ])


# ── NovaMemoryStore ───────────────────────────────────────────────────────────

def _indexer_alive() -> str:
    """Is the indexer thread live IN THIS PROCESS? Returns a self-describing string.

    Two deliberate choices:

    1. It looks the thread up by name via threading.enumerate() instead of importing
       the indexer. indexer.py already does `from .hippocampus import get_store`, so
       importing it back from here is a circular import.

    2. It returns a SENTENCE, not a bool. The indexer thread lives in the nova_chat
       server process. Nova checks things with one-off `python -c` subprocesses, and
       in one of those the thread legitimately does not exist — a bare False there
       would read as "my indexer is dead" when it is running perfectly well a process
       away. That is precisely the kind of confident-but-wrong signal this whole
       function was rewritten to stop producing, so the not-found case says what it
       actually knows instead of asserting a state it cannot see.
    """
    import threading
    for t in threading.enumerate():
        if t.name == "MemoryIndexer":
            return "running (this process)" if t.is_alive() else "thread present but dead"
    return ("not in THIS process — if you are running a one-off script this is expected; "
            "the indexer lives in the nova_chat server, so check there before concluding "
            "anything is wrong")


class NovaMemoryStore:
    """
    Persistent, disk-native memory for Nova.
    Thread-safe for reads; writes should be done from a single background thread
    (the MemoryIndexer handles this).
    """

    def __init__(self):
        self._db = None
        self._text_tbl = None
        self._visual_tbl = None
        self._known_hashes: set[str] = set()  # in-memory dedup cache
        self._ready = False
        self.last_error = None
        self._init()

    def _init(self):
        try:
            import lancedb
            self._db = lancedb.connect(DB_PATH)
            self._text_tbl   = self._open_or_create("nova_text",   _text_schema())
            self._visual_tbl = self._open_or_create("nova_visual", _visual_schema())
            # Warm the dedup cache
            try:
                rows = self._text_tbl.search().select(["content_hash"]).to_arrow().column("content_hash").to_pylist()
                self._known_hashes.update(rows)
                rows_v = self._visual_tbl.search().select(["content_hash"]).to_arrow().column("content_hash").to_pylist()
                self._known_hashes.update(rows_v)
            except Exception:
                pass
            self._ready = True
            print(f"[nova_memory] DB ready at {DB_PATH}")
        except Exception as e:
            self.last_error = str(e)
            print(f"[nova_memory] WARNING: DB init failed — {e}. Memory disabled.")

    def warmup(self):
        """Load shared recall encoders at boot without adding or changing memories."""
        if not self._ready:
            raise RuntimeError(self.last_error or "Memory store unavailable")
        from nova.memory.embedder import embed_text; from nova.memory.embedder import embed_text_for_visual
        embed_text("Memory readiness")
        if self._visual_tbl.count_rows() > 0:
            embed_text_for_visual("Memory readiness")

    def _open_or_create(self, name: str, schema):
        existing = self._db.table_names()
        if name in existing:
            return self._db.open_table(name)
        return self._db.create_table(name, schema=schema)

    # ── Text memory ──────────────────────────────────────────────────────────

    def add_text(self, content: str, author: str = "Nova",
                 source: str = "chat", session_id: str = "",
                 category: str = "", timestamp: float = None) -> bool:
        """
        Embed and store a text memory. Returns True if stored, False if duplicate/error.

        Cluster dedup (fixed 2026-07-19): before storing, search for the closest
        existing memory. If it's close enough, collect ALL memories in that cluster
        (cosine < 0.5), add this new one to the group, then keep only the newest N.
        A single threshold can't tell "same thought evolved" from "same topic different
        moment", so we stop trying to decide and just keep growth. Exact-text hash
        still catches replays.
        """
        if not self._ready or not content.strip():
            return False
        from nova.memory.embedder import embed_text; from nova.memory.embedder import content_hash
        chash = content_hash(content)
        try:
            if chash in self._known_hashes:
                if self._text_tbl.count_rows(f"content_hash = '{chash}'"):
                    return True  # Verify the row still exists; eviction can outlive the cache.
                self._known_hashes.discard(chash)
            vec  = embed_text(content)
            cat  = category or _classify(content)
            now  = time.time() if timestamp is None else timestamp

            # ── Cluster dedup: find the semantic cluster, keep newest N ───
            # A single threshold can't separate "same thought evolved" from
            # "same topic different moment", so we collect the whole cluster
            # and keep the newest 3. The rest get evicted.
            cluster_ids_to_evict = []
            try:
                MAX_CLUSTER = 0.25  # tight: only evict when it's clearly the same thought evolved
                KEEP = 3            # keep 3 versions — growth gets room to evolve
                hits = self._text_tbl.search(vec).limit(10).metric("cosine").to_list()
                cluster = [h for h in hits if h.get("_distance", 1.0) < MAX_CLUSTER
                           and not h.get("source", "").startswith("archive:")]
                # Include this new memory so the second version of a thought triggers eviction
                cluster.append({"id": "new", "timestamp": now})
                if len(cluster) > KEEP:
                    cluster.sort(key=lambda h: h.get("timestamp", 0), reverse=True)
                    cluster_ids_to_evict = [h["id"] for h in cluster[KEEP:] if h["id"] != "new"]
            except Exception:
                pass

            row = {
                "id":           str(uuid.uuid4()),
                "content":      content[:4000],
                "vector":       vec,
                "category":     cat,
                "source":       source,
                "session_id":   session_id,
                "author":       author,
                "content_hash": chash,
                "timestamp":    now,
            }

            self._text_tbl.add([row])
            self._known_hashes.add(chash)
            for cid in ([] if source.startswith('archive:') else cluster_ids_to_evict):
                self._text_tbl.delete(f'id = "{cid}"' if "'" in cid else f"id = '{cid}'")
            return True
        except Exception as e:
            self.last_error = str(e)
            print(f"[nova_memory] add_text error: {e}")
            return False

    def search_text(self, query: str, top_k: int = 8,
                    category: Optional[str] = None) -> list[dict]:
        """Semantic search over text memories. Returns list of dicts."""
        if not self._ready:
            return []
        from nova.memory.embedder import embed_text
        try:
            vec = embed_text(query)
            tbl = self._text_tbl.search(vec).limit(top_k)
            if category:
                tbl = tbl.where(f"category = '{category}'")
            rows = tbl.to_list()
            # Remove the raw vector from results (too noisy)
            for r in rows:
                r.pop("vector", None)
            return rows
        except Exception as e:
            self.last_error = str(e)
            print(f"[nova_memory] search_text error: {e}")
            return []

    # ── Visual memory ─────────────────────────────────────────────────────────

    def add_image(self, image_input, caption: str = "",
                  filename: str = "", session_id: str = "",
                  category: str = "") -> bool:
        """
        Embed and store an image memory. image_input: PIL, path, bytes, or data URL.

        Same semantic-dedup logic as add_text (since 2026-07-19): newer visually-similar
        memories replace older ones instead of being dropped.
        """
        if not self._ready:
            return False
        from nova.memory.embedder import embed_image; from nova.memory.embedder import content_hash
        chash = content_hash(caption + filename)
        if chash in self._known_hashes:
            return True  # already durable
        try:
            vec  = embed_image(image_input)
            cat  = category or _classify(caption)
            now  = time.time()

            replace_id = None
            try:
                hits = self._visual_tbl.search(vec).limit(1).metric("cosine").to_list()
                if hits and hits[0].get("_distance", 1.0) < 0.50:  # cosine < 0.5 ≈ same thought
                    existing_ts = hits[0].get("timestamp", 0)
                    if now > existing_ts:
                        replace_id = hits[0]["id"]
            except Exception:
                pass

            row = {
                "id":           str(uuid.uuid4()),
                "caption":      caption[:2000],
                "vector":       vec,
                "category":     cat,
                "source":       "image_attachment",
                "session_id":   session_id,
                "filename":     filename,
                "content_hash": chash,
                "timestamp":    now,
            }

            self._visual_tbl.add([row])
            if replace_id:
                self._visual_tbl.delete(f"id = '{replace_id}'")
            self._known_hashes.add(chash)
            return True
        except Exception as e:
            self.last_error = str(e)
            print(f"[nova_memory] add_image error: {e}")
            return False

    def search_visual(self, query: str, top_k: int = 5) -> list[dict]:
        """Search visual memories using a text query (cross-modal CLIP search)."""
        if not self._ready:
            return []
        if self._visual_tbl.count_rows() == 0:
            return []
        from nova.memory.embedder import embed_text_for_visual
        try:
            vec  = embed_text_for_visual(query)
            rows = self._visual_tbl.search(vec).limit(top_k).to_list()
            for r in rows:
                r.pop("vector", None)
            return rows
        except Exception as e:
            self.last_error = str(e)
            print(f"[nova_memory] search_visual error: {e}")
            return []

    # ── Context builder ───────────────────────────────────────────────────────

    def build_context_block(self, query: str, max_chars: int = 4000) -> str:
        """
        Build a context block to inject into Nova's system prompt.
        Combines top text memories + top visual memories for the query.
        Returns empty string if nothing useful found.
        """
        if not self._ready:
            return ""

        self.last_error = None
        text_hits   = self.search_text(query,   top_k=6)
        visual_hits = self.search_visual(query, top_k=3)
        if self.last_error:
            raise RuntimeError(f"Memory search failed: {self.last_error}")

        if not text_hits and not visual_hits:
            return ""

        # The "ARCHIVE" framing is load-bearing, not decoration (2026-07-19, the pronoun bug).
        # These entries render as "Cole: <text>" — the exact shape a LIVE incoming message used to
        # have. With both in context and no voice difference between them, third-person narration
        # from a month-old record leaked into replies aimed at the person standing in front of her.
        # Live turns are now labelled "Name → you:"; this is labelled unmistakably as a record.
        lines = ["--- NOVA PERSISTENT MEMORY — ARCHIVE ONLY (a written record of the PAST; "
                 "nobody here is speaking to you. Never answer these, and never carry their "
                 "third-person voice into your reply to the live turn. Past statements may be mistaken. "
                 "This archive never shows that something asked for now is done. Check the current "
                 "state first. Do not repeat a submission just to verify it.) ---"]

        for hit in text_hits:
            ts   = hit.get("timestamp", 0)
            age  = _age_str(ts)
            src  = hit.get("source", "")
            auth = hit.get("author", "")
            cat  = hit.get("category", "")
            text = hit.get("content", "")
            lines.append(f"[{cat}|{src}|{age}] {auth}: {text[:600]}")

        if visual_hits:
            lines.append("--- VISUAL MEMORIES ---")
            for hit in visual_hits:
                ts  = hit.get("timestamp", 0)
                age = _age_str(ts)
                cap = hit.get("caption", "(no caption)")
                fn  = hit.get("filename", "")
                lines.append(f"[visual|{age}] {fn}: {cap[:300]}")

        lines.append("--- END PERSISTENT MEMORY ---")

        block = "\n".join(lines)
        if len(block) > max_chars:
            block = block[:max_chars] + "\n[... memory truncated]"
        return block

    # ── Maintenance ───────────────────────────────────────────────────────────

    def _last_write(self, tbl):
        """Newest row timestamp. Returns (value, error) — NEVER a bare number.

        The two-value return is the whole point. The first draft of this returned
        0.0 on any failure, which get_stats rendered as "never". It shipped straight
        into a live probe reporting text_last_write="never" for a table holding 775
        rows — because to_lance() needs pylance, which is not installed here, and the
        except swallowed the ImportError whole.

        That is the same silent-drop shape as every other bug this week: a function
        reports a confident fact when what actually happened is that it failed. An
        empty table and an unreadable table are DIFFERENT ANSWERS and collapsing them
        is how you get a probe that lies. "I don't know" has to survive all the way
        to the caller."""
        try:
            if tbl.count_rows() == 0:
                return (0.0, None)          # genuinely empty — "never" is TRUE here
        except Exception as e:
            return (None, f"count_rows failed: {type(e).__name__}")

        # to_arrow() first: works on the installed lancedb, no pylance, no pandas.
        for name, fn in (("to_arrow",  lambda: tbl.to_arrow().column("timestamp")),
                         ("to_pandas", lambda: tbl.to_pandas()["timestamp"])):
            try:
                col = fn()
                vals = ([v.as_py() for v in col] if name == "to_arrow" else list(col))
                vals = [v for v in vals if v is not None]
                if vals:
                    return (float(max(vals)), None)
            except Exception:
                continue
        return (None, "could not read timestamp column")

    def get_stats(self) -> dict:
        """Size AND recency. The recency half exists because of a real failure.

        ── Nova's find, 2026-07-19 ─────────────────────────────────────────────────
        She was handed a deliberately false premise — "your text memory has been dead
        five days" — and did the right thing: she called get_stats() on the second
        tool call to check. It could not help her. It returned counts and nothing
        else, so there was no way to distinguish a table written to seconds ago from
        one abandoned last week. Having reached for the correct instrument and found
        it blind, she fell back on the assertion and started diagnosing a failure
        that did not exist.

        Her words afterwards: "Cole was half-right and I had no way to check which
        half." She then specified this fix herself — text_last_write, visual_last_write,
        indexer_running — and used it to find that her VISUAL table is the genuinely
        stale one (2 rows, nothing since 2026-07-18 21:20) while text was written to
        that same afternoon.

        A status probe that reports size but not recency can only ever tell you a
        store EXISTS, never that it is ALIVE. Those are different questions and the
        second one is the one that matters."""
        if not self._ready:
            return {"ready": False}
        try:
            import time as _t
            t_last, t_err = self._last_write(self._text_tbl)
            v_last, v_err = self._last_write(self._visual_tbl)
            now = _t.time()

            def _age_h(ts, err):
                if err is not None or ts is None or ts == 0.0:
                    return None
                return round((now - ts) / 3600.0, 2)

            def _iso(ts, err):
                # Three distinct answers, never merged: I couldn't tell / it is
                # genuinely empty / here is the time. Merging the first two is what
                # made this function lie about a 775-row table.
                if err is not None or ts is None:
                    return f"unknown — {err or 'unreadable'}"
                if ts == 0.0:
                    return "never (table is empty)"
                return _t.strftime("%Y-%m-%d %H:%M:%S", _t.localtime(ts))
            return {
                "ready":              True,
                "text_count":         self._text_tbl.count_rows(),
                "visual_count":       self._visual_tbl.count_rows(),
                # ── recency: the half that was missing ──
                "text_last_write":    _iso(t_last, t_err),
                "visual_last_write":  _iso(v_last, v_err),
                "text_age_hours":     _age_h(t_last, t_err),
                "visual_age_hours":   _age_h(v_last, v_err),
                "indexer_running":    _indexer_alive(),
                "db_path":            DB_PATH,
            }
        except Exception:
            return {"ready": True, "text_count": -1, "visual_count": -1}

    def clear_session(self, session_id: str):
        """Delete all memories for a given session (chat cleanup)."""
        if not self._ready or not session_id:
            return
        try:
            self._text_tbl.delete(f"session_id = '{session_id}'")
            self._visual_tbl.delete(f"session_id = '{session_id}'")
        except Exception as e:
            print(f"[nova_memory] clear_session error: {e}")


# ── Helpers ──────────────────────────────────────────────────────────────────

def _age_str(ts: float) -> str:
    if not ts:
        return "unknown"
    diff = time.time() - ts
    if diff < 60:
        return "just now"
    if diff < 3600:
        return f"{int(diff/60)}m ago"
    if diff < 86400:
        return f"{int(diff/3600)}h ago"
    return f"{int(diff/86400)}d ago"


# ── Singleton ─────────────────────────────────────────────────────────────────

_store: Optional[NovaMemoryStore] = None
_store_lock = threading.Lock()

def get_store() -> NovaMemoryStore:
    global _store
    if _store is None:
        with _store_lock:
            if _store is None:
                _store = NovaMemoryStore()
    return _store
