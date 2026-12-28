# @nova: Assemble identity, memory and bounded task continuity while excluding private collaboration transport.
# Last updated: 2026-12-29 05:34:03
"""
nova_chat/workspace_context.py -- Workspace File Access for Nova Group Chat
============================================================================
Gives all chat AIs live, direct access to Cole's workspace files.

DESIGN PRINCIPLE:
  AIs inside nova_chat CANNOT fetch GitHub URLs. They can only see what is
  injected into their system prompt. This module reads files directly from
  disk and injects their contents as plain text -- no external links needed.

Always in context (every turn):
  - Live workspace manifest (clean tree, no URLs, generated fresh from disk)
  - All memory/ files (STATUS, JOURNAL, COLE, etc.)

Auto-injected when mentioned by name or context:
  - Any file: mention "server.py" or "nova_chat/server.py" -> contents injected
  - Any directory: mention "nova_chat" or "nova_memory" -> listing + all file
    contents injected recursively (up to per-dir file limit)
  - Fuzzy: "the tools directory", "look at nova_chat", "check autonomy" all work
"""
# Support direct script execution from any working directory.
if __package__ in (None, ''):
    import sys as _bootstrap_sys
    from pathlib import Path as _BootstrapPath
    _bootstrap_sys.path.insert(0, str(_BootstrapPath(__file__).resolve().parents[2]))

from nova_paths import body_path, workspace_path, BODY_ROOT, WORKSPACE_ROOT

import os
import re
from pathlib import Path
from typing import Optional

# Ordered reads: time + date before any reasoning generates. Two facts, cheap.
# No import of nova_body needed (it may not be on sys.path from general_tools);
# stdlib datetime is the same clock and works everywhere.
def _clock_stamp():
    from datetime import datetime
    n = datetime.now()
    hour12 = n.hour % 12 or 12
    return (f"{n:%A, %B} {n.day}, {n.year}, "
            f"{hour12}:{n.minute:02d} {'AM' if n.hour < 12 else 'PM'}")

try:
    from nova.memory.memory_store import get_store
except ImportError:
    # Graceful fallback if nova_lancedb is not yet fully initialized/installed in all environments
    def get_store():
        return None

# When running as a PyInstaller bundle, __file__ resolves inside _internal/.
# NovaLauncher.py sets NOVA_WORKSPACE to the real workspace root before starting
# the servers, so we use that when available.
WORKSPACE_DIR = WORKSPACE_ROOT
NOVA_TOOLS_DIR = BODY_ROOT
GENERAL_TOOLS_DIR = WORKSPACE_DIR / "general_tools"

# ── Limits ────────────────────────────────────────────────────────────────────
TEXT_EXTENSIONS   = {".py", ".md", ".json", ".txt", ".jsonl", ".ps1", ".cmd",
                     ".yaml", ".yml", ".toml", ".ini", ".env"}
SKIP_DIRS         = {"__pycache__", ".git", "node_modules", ".venv", "venv", ".clawhub",
                     "backups", "sessions", "static", "_admin", "models", "llama",
                     "nova_memory_db", "prompt_cache", "Temp", "logs", "Avatar"}
SKIP_FILES        = {"FILE_INDEX.md", "FILE_INDEX_LINK.md", ".drive_sync_cache.json",
                     "sessions_index.json",
                     # Duplicated now in SELF/core (kept on disk as fallback source) —
                     # hide from Nova's context so there is ONE self-model, not two.
                     "NOVA.md", "AGENTS.md", "TOOLS.md", "ORIENT.md",
                     # Generated index artifacts (consumed by tooling, not by Nova) —
                     # keep them for calls.py/logger/drive but keep them out of context.
                     "calls.md", "Calls_Master_Index.md", "GEMINI_INDEX.md",
                     "Logger_Index.md",
                     # Runtime/operational STATE — her senses + executive read these from
                     # disk directly; injecting them as "memory" every turn is noise that
                     # crowds out her real grounding (audit_queue.json alone is 1.3MB).
                     "audit_queue.json", "autonomy_state.json", "cole_intent.json",
                     "interrupt_inbox.json", "touch_state.json", "ui_layout.json",
                     "avatars.json", "nova_status.json",
                     # Shown in the live text instead, so saving an entry does not re-read everything.
                     "REMEMBERED.md"}

MANIFEST_MAX       = 25000  # flat file listing — needs room for full workspace
MEMORY_FILE_MAX    = 20000  # per memory/ file (STATUS.md can be detailed)
# JOURNAL.md is chronological and append-only (March at the top, today at the bottom). The
# always-load used content[:MEMORY_FILE_MAX], which kept the OLDEST ~20KB (March–June) and
# truncated the newest entries — she was carrying spring's journal into every turn while
# today's reflection fell off the end. _fit_memory_file keeps the title + the NEWEST entries
# (the tail) instead, which is both more relevant AND ~8KB smaller in the always-load prefix
# (a small, safe step of the context diet — the cache-cold prompt-eval driver). 2026-08-02.
JOURNAL_ALWAYS_MAX = 12000


def _fit_memory_file(name: str, content: str) -> str:
    """Cap a memory/ file for the always-load. JOURNAL.md keeps its header + newest entries
    (tail); every other memory file keeps the head (they are reference files and all sit under
    MEMORY_FILE_MAX anyway, so this changes only JOURNAL)."""
    if name.lower() == "journal.md" and len(content) > JOURNAL_ALWAYS_MAX:
        head = content[:500]                                   # title + "how to write" preamble
        tail = content[-(JOURNAL_ALWAYS_MAX - 560):]           # the newest entries
        return head + "\n\n[... older entries trimmed to fit; newest below ...]\n\n" + tail
    return content[:MEMORY_FILE_MAX]
ONDEMAND_FILE_MAX  = 50000  # per on-demand file -- server.py is ~23k, no file should hit this
DIR_INJECT_MAX     = 200000 # total chars for directory injection -- nova_chat is ~100k
TOTAL_MAX          = 300000 # Sonnet 4.6=200k tokens, Gemini 2.5Pro=1M tokens -- use the room

# Nova-specific limits — Qwen 3.5 27B Q8 via llama.cpp, 32768 token context.
# Budget breakdown:
#   32768 tokens total
#   -  2048 for SYSTEM_PREFIX
#   -  2048 for max_tokens output (MAX_TOKENS_CHAT)
#   - ~8000 for conversation history (growing sessions)
#   = ~20672 tokens (~82K chars) available for context block
# We cap at 60K chars (~15K tokens) to leave generous headroom for long sessions.
NOVA_ONDEMAND_FILE_MAX = 15000   # per on-demand file — enough for any single .md
NOVA_TOTAL_MAX         = 100000  # ~33K tokens. Window is now 64K (was 32K), so she can carry her
                                 # FULL self-model + ALL real memory (STATUS+COLE+JOURNAL+Design ≈40K)
                                 # and still leave ~17K tokens for live conversation. Junk state
                                 # files are now in SKIP_FILES so this room goes to real grounding.

# ── Nova's self-model: SELF/core/ (ordered, budgeted) ───────────────────────────
# SELF/core/*.md is Nova's single source of self-knowledge (identity, how-she-works,
# body manifest, tools/voice). It is loaded in numeric-prefix order every turn — this
# is the ONE place the self-model is injected, and the reinject endpoint relies on it.
SELF_CORE_DIR      = body_path('SELF', workspace=WORKSPACE_DIR) / "core"
NOVA_SELF_CORE_MAX = 52000   # char ceiling for the always-injected core (full SELF/core ≈50.6K fits now)


def _load_self_core() -> tuple:
    """Load SELF/core/*.md in numeric-prefix order, within NOVA_SELF_CORE_MAX.
    Returns (text, chars). Empty when SELF/core is absent so callers can fall back."""
    if not SELF_CORE_DIR.is_dir():
        return "", 0
    out, total = [], 0
    for p in sorted(SELF_CORE_DIR.glob("*.md")):
        if not p.is_file():
            continue
        try:
            content = p.read_text(encoding="utf-8", errors="replace").strip()
        except Exception:
            continue
        if not content:
            continue
        chunk = f"--- SELF/core/{p.name} ---\n{content}\n"
        if total + len(chunk) > NOVA_SELF_CORE_MAX:
            out.append(f"--- SELF/core/{p.name} ---\n[omitted — SELF/core budget reached]\n")
            break
        out.append(chunk)
        total += len(chunk)
    return "\n".join(out), total


# ── Workspace manifest ────────────────────────────────────────────────────────

# NOTE: manifest generation is now merged into WorkspaceContext._refresh() below.
# _build_manifest() kept only for callers outside WorkspaceContext if any.
def _build_manifest() -> str:
    """Standalone manifest builder (used only for one-off calls)."""
    paths = []
    for p in sorted(_context_paths()):
        if p.is_file() and p.suffix.lower() in TEXT_EXTENSIONS:
            if any(skip in p.parts for skip in SKIP_DIRS):
                continue
            if p.name in SKIP_FILES:
                continue
            rel = str(p.relative_to(WORKSPACE_DIR)).replace("\\", "/")
            paths.append(rel)
    header = (
        "# Nova Workspace — All Files (relative paths from workspace root)\n"
        "# To read any file: it will be auto-injected when you mention its name.\n"
        f"# Total readable files: {len(paths)}\n"
    )
    listing = "\n".join(paths)
    result = header + listing
    if len(result) > MANIFEST_MAX:
        result = result[:MANIFEST_MAX] + "\n... (listing truncated — workspace very large)"
    return result


def _get_always_load() -> list:
    """Return relative paths for always-loaded memory files."""
    paths = []
    memory_dir = body_path('memory', workspace=WORKSPACE_DIR)
    if memory_dir.exists():
        for f in sorted(memory_dir.iterdir()):
            if f.is_file() and f.suffix.lower() in {".md", ".json"}:
                if f.name not in SKIP_FILES:
                    paths.append(f"nova_body/memory/{f.name}")
    return paths


# ── WorkspaceContext ──────────────────────────────────────────────────────────

class WorkspaceContext:
    """
    Manages workspace file + directory context for a nova_chat session.
    Reads everything from local disk -- no GitHub URLs required.
    """

    def __init__(self):
        self._manifest: str = ""          # live tree, regenerated each session
        self._always: dict = {}           # path -> content (memory/ files)
        self._on_demand: dict = {}        # path/dir -> content, per message turn
        self._known_files: dict = {}      # lowercase name -> full relative path
        self._known_dirs: dict = {}       # lowercase dirname -> Path object
        self._stem_to_files: dict = {}    # bare stem (no ext) -> [rel_path, ...] for O(1) lookup
        self._manifest_mtime_sum: float = 0.0  # fingerprint to avoid redundant rglob

        self._refresh()

    def _refresh(self):
        """Single-pass walk: rebuild manifest, index, stem lookup, and memory files."""
        self._always.clear()
        self._known_files.clear()
        self._known_dirs.clear()
        self._stem_to_files.clear()

        paths_for_manifest: list[str] = []
        new_mtime_sum: float = 0.0

        for p in _context_paths():
            if any(skip in p.parts for skip in SKIP_DIRS):
                continue
            rel = str(p.relative_to(WORKSPACE_DIR)).replace("\\", "/")

            if p.is_file() and p.suffix.lower() in TEXT_EXTENSIONS:
                if p.name in SKIP_FILES:
                    continue

                # --- Manifest ---
                paths_for_manifest.append(rel)
                try:
                    new_mtime_sum += p.stat().st_mtime
                except OSError:
                    pass

                # --- File index ---
                name = p.name.lower()
                # Prefer shorter (more specific) path
                if name not in self._known_files or len(rel) < len(self._known_files[name]):
                    self._known_files[name] = rel
                # Partial paths: nova_chat/server.py
                parts_list = rel.split("/")
                for i in range(len(parts_list)):
                    partial = "/".join(parts_list[i:]).lower()
                    if partial not in self._known_files:
                        self._known_files[partial] = rel

                # --- Stem index for bare-word lookup ---
                stem = p.stem.lower()
                if p.suffix.lower() in {".py", ".md"}:
                    if stem not in self._stem_to_files:
                        self._stem_to_files[stem] = []
                    if rel not in self._stem_to_files[stem]:
                        self._stem_to_files[stem].append(rel)

            elif p.is_dir() and p.name not in SKIP_DIRS and not p.name.startswith("."):
                name = p.name.lower()
                if name not in self._known_dirs:
                    self._known_dirs[name] = p

        # Only rebuild manifest string if files changed
        if new_mtime_sum != self._manifest_mtime_sum:
            self._manifest_mtime_sum = new_mtime_sum
            paths_for_manifest.sort()
            header = (
                "# Nova Workspace — All Files (relative paths from workspace root)\n"
                "# To read any file: it will be auto-injected when you mention its name.\n"
                f"# Total readable files: {len(paths_for_manifest)}\n"
            )
            result = header + "\n".join(paths_for_manifest)
            if len(result) > MANIFEST_MAX:
                result = result[:MANIFEST_MAX] + "\n... (listing truncated — workspace very large)"
            self._manifest = result

        # Load memory/ files
        for rel in _get_always_load():
            parts_list = rel.replace("\\", "/").split("/")
            mem_path = workspace_path(rel)
            if mem_path.exists():
                try:
                    content = mem_path.read_text(encoding="utf-8", errors="replace")
                    self._always[rel] = _fit_memory_file(parts_list[-1], content)
                except Exception as e:
                    self._always[rel] = f"[read error: {e}]"

    # ── Per-message update ────────────────────────────────────────────────────

    def update_for_message(self, message: str):
        """
        Scan message for file and directory references and inject their contents.
        Works on natural language -- no special syntax required.
        Clears previous on-demand cache each turn (stays fresh).

        Detection layers:
          1. @file:path  -- explicit syntax
          2. file.py     -- filename with extension
          3. mentor      -- bare stem word (finds mentor.py automatically)
          4. nova_chat   -- directory/package name
          5. tools/path  -- path-style reference
        """
        self._on_demand.clear()
        msg_lower = message.lower()

        # 1. Explicit @file: syntax
        for m in re.finditer(r"@file:([\w/\\.\-]+)", message):
            self._inject_file(m.group(1).replace("\\", "/"))

        # 2. Filenames with extensions: mentor.py, nova_chat/server.py
        for candidate in re.findall(
            r"[\w][\w/\\.\-]*\.(?:py|md|json|jsonl|txt|ps1|yaml|yml|toml|cmd)",
            message, re.IGNORECASE
        ):
            norm     = candidate.lower().replace("\\", "/")
            basename = norm.split("/")[-1]
            if norm in self._known_files:
                self._inject_file(self._known_files[norm])
            elif basename in self._known_files:
                self._inject_file(self._known_files[basename])

        # 3. Bare stem words: "mentor" -> mentor.py  — uses pre-built O(1) index
        for word in re.findall(r"\b([a-z][a-z0-9_]{2,})\b", msg_lower):
            candidates = self._stem_to_files.get(word, [])
            # Deduplicate
            seen, unique = set(), []
            for path in candidates:
                if path not in seen:
                    seen.add(path); unique.append(path)
            if len(unique) == 1:
                self._inject_file(unique[0])

        # 4. Directory/package names: "nova_chat", "nova_advisor"
        for dir_name, dir_path in self._known_dirs.items():
            if re.search(r"\b" + re.escape(dir_name) + r"\b", msg_lower):
                self._inject_directory(dir_path)

        # 5. Path-style refs: "general_tools/nova_chat", "nova_advisor/"
        for ref in re.findall(r"[\w]+(?:/[\w]+)+/?", message):
            ref_norm = ref.strip("/").lower()
            if ref_norm in self._known_dirs:
                self._inject_directory(self._known_dirs[ref_norm])
            elif ref_norm in self._known_files:
                self._inject_file(self._known_files[ref_norm])


    def _inject_file(self, rel_path: str):
        """Read a single file from disk into on-demand context."""
        norm = rel_path.replace("\\", "/").lower()
        if any(norm.endswith("/" + k) or norm == k
               for k in self._on_demand):
            return  # already have it

        # Resolve to actual Path
        candidates = []
        parts = rel_path.replace("\\", "/").split("/")
        candidates.append(workspace_path(rel_path))
        # Try case-insensitive lookup via index
        if norm in self._known_files:
            real_rel = self._known_files[norm]
            candidates.insert(0, workspace_path(real_rel))

        for p in candidates:
            # Automatic injection excludes local dependencies and the private room;
            # Nova's deliberate host/file tools remain independent.
            if any(part.casefold() in {".venv", "venv"} for part in p.parts):
                return
            if p.resolve().is_relative_to((WORKSPACE_DIR / "Temp" / "collaboration").resolve()):
                return
            if p.exists() and p.is_file() and p.suffix.lower() in TEXT_EXTENSIONS:
                try:
                    content = p.read_text(encoding="utf-8", errors="replace")
                    key = str(p.relative_to(WORKSPACE_DIR)).replace("\\", "/")
                    self._on_demand[key] = content[:ONDEMAND_FILE_MAX]
                    return
                except Exception as e:
                    rel_str = str(parts)
                    self._on_demand[rel_str] = f"[read error: {e}]"
                    return

        # Last resort: rglob by filename
        filename = parts[-1]
        for match in (p for p in _context_paths() if p.name == filename):
            if any(skip in match.parts for skip in SKIP_DIRS):
                continue
            if match.is_file() and match.suffix.lower() in TEXT_EXTENSIONS:
                try:
                    content = match.read_text(encoding="utf-8", errors="replace")
                    key = str(match.relative_to(WORKSPACE_DIR)).replace("\\", "/")
                    self._on_demand[key] = content[:ONDEMAND_FILE_MAX]
                    return
                except Exception:
                    pass

        self._on_demand[rel_path] = "[file not found on disk]"

    def _inject_directory(self, dir_path: Path):
        """
        Inject a directory listing + all readable file contents recursively.
        Respects DIR_INJECT_MAX total chars to avoid blowing context.
        """
        dir_key = str(dir_path.relative_to(WORKSPACE_DIR)).replace("\\", "/")
        if dir_key in self._on_demand:
            return  # already injected this dir this turn

        total = 0
        injected = []

        # Build listing header
        listing_lines = [f"Directory: {dir_key}/", ""]
        for p in sorted(_context_paths(dir_path)):
            if any(skip in p.parts for skip in SKIP_DIRS):
                continue
            rel = str(p.relative_to(WORKSPACE_DIR)).replace("\\", "/")
            if p.is_dir() and p.name not in SKIP_DIRS:
                listing_lines.append(f"  📁 {rel}/")
            elif p.is_file() and p.suffix.lower() in TEXT_EXTENSIONS:
                listing_lines.append(f"  📄 {rel}")

        listing = "\n".join(listing_lines)
        injected.append(("__listing__/" + dir_key, listing))
        total += len(listing)

        # Inject each file's contents
        for p in sorted(_context_paths(dir_path)):
            if any(skip in p.parts for skip in SKIP_DIRS):
                continue
            if not p.is_file() or p.suffix.lower() not in TEXT_EXTENSIONS:
                continue
            if p.name in SKIP_FILES:
                continue
            if total >= DIR_INJECT_MAX:
                injected.append(("__truncated__/" + dir_key,
                                 "[directory injection truncated -- too many files]"))
                break
            try:
                content = p.read_text(encoding="utf-8", errors="replace")
                key = str(p.relative_to(WORKSPACE_DIR)).replace("\\", "/")
                chunk = content[:ONDEMAND_FILE_MAX]
                injected.append((key, chunk))
                total += len(chunk)
            except Exception:
                pass

        for key, content in injected:
            self._on_demand[key] = content

    def pin_file(self, rel_path: str) -> tuple:
        """Pin a file into always-loaded context (persists across turns)."""
        self._inject_file(rel_path)
        norm = rel_path.replace("\\", "/")
        # Find the actual key used
        for key, content in list(self._on_demand.items()):
            if key.endswith(norm.split("/")[-1]) or key == norm:
                if content and not content.startswith("["):
                    self._always[f"[pinned] {key}"] = content
                    del self._on_demand[key]
                    return True, content
                break
        return False, "[file not found]"

    # ── Context building ──────────────────────────────────────────────────────

    def build_context_block(self) -> str:
        """
        Assemble the full context string injected into AI system prompts.
        Contains: workspace manifest, memory files, on-demand files/dirs.
        All content is the actual file text -- no GitHub links.
        """
        parts = []
        total = 0

        parts.append("=" * 70)
        parts.append("NOVA WORKSPACE — LIVE CONTEXT")
        parts.append("All file contents below are read directly from disk.")
        parts.append("Do NOT reference external URLs to look up file contents --")
        parts.append("everything you need is already inline below.")
        parts.append("=" * 70)
        parts.append("")

        # Workspace tree (compact, no URLs)
        parts.append("--- WORKSPACE TREE ---")
        parts.append(self._manifest)
        parts.append("")
        total += len(self._manifest)

        # Always-loaded memory files
        for rel, content in self._always.items():
            if not content or content.startswith("[file not found]"):
                continue
            header = f"--- {rel} ---"
            chunk = f"{header}\n{content}\n"
            if total + len(chunk) > TOTAL_MAX:
                parts.append(f"{header}\n[omitted -- context budget reached]\n")
                break
            parts.append(chunk)
            total += len(chunk)

        # On-demand: directories first (listings), then files
        listings  = {k: v for k, v in self._on_demand.items() if k.startswith("__listing__/")}
        filedata  = {k: v for k, v in self._on_demand.items() if not k.startswith("__")}
        truncated = {k: v for k, v in self._on_demand.items() if k.startswith("__truncated__/")}

        if listings or filedata:
            parts.append("--- AUTO-INJECTED (mentioned in message) ---")

        for key, listing in listings.items():
            dir_name = key.replace("__listing__/", "")
            header = f"--- DIRECTORY: {dir_name}/ ---"
            chunk = f"{header}\n{listing}\n"
            if total + len(chunk) <= TOTAL_MAX:
                parts.append(chunk)
                total += len(chunk)

        for key, content in filedata.items():
            header = f"--- FILE: {key} ---"
            chunk = f"{header}\n{content}\n"
            if total + len(chunk) > TOTAL_MAX:
                parts.append(f"{header}\n[omitted -- context budget reached]\n")
                break
            parts.append(chunk)
            total += len(chunk)

        for key, msg in truncated.items():
            parts.append(f"[{key.replace('__truncated__/', '')}: {msg}]")

        parts.append("")
        parts.append("=" * 70)
        parts.append("END WORKSPACE CONTEXT")
        parts.append("=" * 70)

        return "\n".join(parts)

    def build_nova_context_block(self) -> str:
        """
        Budgeted context block for Nova; the model client fits the final prompt to its window.
        Always includes core identity files (AGENTS.md, NOVA.md, TOOLS.md) plus
        memory/ files (STATUS.md, JOURNAL.md, COLE.md, etc.) so Nova always has
        her full identity and grounding context, regardless of launch path.
        """
        from nova.context.messages import LIVE_SPLIT
        parts = []
        # Changing text is collected here and added after LIVE_SPLIT. Do not move any of it
        # above the self-model: that makes the model re-read everything for every message.
        live = [f"[NOW — {_clock_stamp()}]"]  # e.g. "Sunday, August 2, 2026, 12:26 PM"
        from nova.memory.remembered import for_prompt
        kept = for_prompt()
        if kept:
            live.append(kept)
        total = sum(map(len, live))

        # Read the canonical board on every build; no cached copy or state mutation.
        try:
            from nova.thinking import task_board as tasking; from nova.thinking import wake_cycle as executive
            resume = tasking.render_resume_context(executive.active_focus(), max_chars=6000)
        except Exception:
            resume = "[Task continuity unavailable: could not read the canonical task board/focus; do not infer its state.]"
        if resume:
            live.append(resume)
            total += len(resume)

        # ── Self-model: SELF/core/ (ordered, budgeted) — single source of truth ──
        # SELF/core/*.md (identity, how-I-work, body manifest, tools/voice) is loaded
        # in numeric-prefix order every turn. This is the ONE place Nova's self-model
        # is injected; the reinject endpoint relies on it too. Falls back to the legacy
        # root identity files only if SELF/core is not yet populated.
        _self_core, _sc_chars = _load_self_core()
        if _self_core:
            parts.append(_self_core)
            total += _sc_chars
        else:
            # SELF/core is the single self-model source. If it is somehow missing,
            # surface that loudly rather than silently injecting nothing.
            parts.append(
                "--- [SELF/core MISSING] ---\n"
                "Nova's self-model could not be loaded. Run "
                "general_tools/build_manifest.py to rebuild SELF/core.\n")

        # Always-loaded memory files (grounding context — always present)
        if self._always:
            parts.append("--- MEMORY (always loaded) ---")
            for key, content in self._always.items():
                header = f"--- FILE: {key} ---"
                trimmed = content[:NOVA_ONDEMAND_FILE_MAX]
                chunk = f"{header}\n{trimmed}\n"
                if total + len(chunk) > NOVA_TOTAL_MAX:
                    break
                parts.append(chunk)
                total += len(chunk)

        # On-demand: files/dirs explicitly mentioned in this message
        # Skip files already emitted in the identity block to avoid duplication
        # (TOOLS.md + NOVA.md + AGENTS.md are 30K chars — doubling them blows context)
        _already_emitted = {"agents.md", "nova.md", "tools.md"}
        _on_demand_filtered = {
            k: v for k, v in self._on_demand.items()
            if k.split("/")[-1].lower() not in _already_emitted
        }
        if _on_demand_filtered:
            live.append("--- FILES MENTIONED IN THIS MESSAGE ---")
            listings = {k: v for k, v in _on_demand_filtered.items() if k.startswith("__listing__/")}
            filedata = {k: v for k, v in _on_demand_filtered.items() if not k.startswith("__")}

            for key, listing in listings.items():
                dir_name = key.replace("__listing__/", "")
                header = f"--- DIRECTORY: {dir_name}/ ---"
                chunk = f"{header}\n{listing}\n"
                if total + len(chunk) <= NOVA_TOTAL_MAX:
                    live.append(chunk)
                    total += len(chunk)

            for key, content in filedata.items():
                header = f"--- FILE: {key} ---"
                trimmed = content[:NOVA_ONDEMAND_FILE_MAX]
                chunk = f"{header}\n{trimmed}\n"
                if total + len(chunk) > NOVA_TOTAL_MAX:
                    live.append(f"{header}\n[omitted — Nova's context budget reached]\n")
                    break
                live.append(chunk)
                total += len(chunk)

        return "\n".join([*parts, LIVE_SPLIT, *live])


    async def prepare_nova_context(self, query: str, **diagnostics) -> str:
        """Prepare the same identity, file context and automatic recall for every face."""
        import asyncio
        import time
        from nova.runtime.model import provider_diagnostics
        started = time.perf_counter()
        if query:
            await asyncio.to_thread(self.update_for_message, query)
        provider_diagnostics.record_phase("context_update", started, **diagnostics)
        started = time.perf_counter()
        memory = await asyncio.to_thread(self.build_nova_memory_context, query)
        provider_diagnostics.record_phase("context_memory", started, **diagnostics)
        started = time.perf_counter()
        grounding = self.build_nova_context_block()
        provider_diagnostics.record_phase("context_workspace", started, **diagnostics)
        if not memory:
            return grounding
        # Recall differs for every message, so it goes after the split. It leads the live text
        # because very large mentioned files are what may be cut from the end.
        from nova.context.messages import LIVE_SPLIT
        stable, _, live = grounding.partition(LIVE_SPLIT)
        return f"{stable.rstrip()}\n{LIVE_SPLIT}\n{memory}\n{live.lstrip()}"

    def build_nova_memory_context(self, query: str) -> str:
        """
        Assemble the LanceDB-backed semantic memory context for Nova.
        This queries the persistent database (lance) for memories relevant to 'query'.
        """
        store = get_store()
        if not store:
            return ""
        return store.build_context_block(query)

    def get_file_list_summary(self) -> str:
        always_count = len(self._always)
        on_demand_count = len([k for k in self._on_demand if not k.startswith("__")])
        return f"{always_count} memory files + live manifest" + (
            f" + {on_demand_count} on-demand" if on_demand_count else ""
        )

    def reload(self):
        """Reload everything from disk (called on new session or session switch)."""
        self._refresh()


def _context_paths(start=None):
    """Inventory ordinary project files without entering sealed weights or runtime stores."""
    base = Path(start or WORKSPACE_DIR)
    if any(part.casefold() in {".venv", "venv"} for part in base.parts):
        return
    for root, directories, files in os.walk(base, followlinks=False):
        directories[:] = [name for name in directories if name not in SKIP_DIRS
                          and not name.startswith('.') and not (Path(root) / name).is_symlink()]
        for name in directories + files:
            yield Path(root) / name
