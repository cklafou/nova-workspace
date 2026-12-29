# @nova: Generates Orient documentation and validates source, review and link freshness.
# Last updated: 2026-12-29 11:24:39
"""Publish Nova's four orientation documents independently of Git/Drive sync.

The source inventory and API/tool tables are derived without importing Nova. Reviewed
explanations live here alongside the existing architecture explorer. Runtime evidence
is explicitly dated; source discovery never upgrades a feature to 'live verified'.

Explanations cannot be derived, so they are tracked instead (Claude, 2026-10-02). Every
hand-written section, here or in notes/, is registered in reviews.json with the sources it
describes and the date it was last reviewed. When those sources change, the published section
carries a warning line until someone re-reads it and runs --mark-reviewed. Before this, every
regeneration stamped a fresh date on prose that had not changed, so stale text looked current,
which is worse than an old date because it signals a freshness the text does not have.
"""
from __future__ import annotations
_NOVA_WORKSPACE_ROOT = next((_p for _p in __import__("pathlib").Path(__file__).resolve().parents if (_p / "nova_body" / "nova_paths.py").is_file()), __import__("pathlib").Path(__file__).resolve().parents[3])

import argparse
import ast
import functools
import hashlib
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, unquote

HERE = Path(__file__).resolve().parent
DEFAULT_WORKSPACE = _NOVA_WORKSPACE_ROOT
SKIP = {"models", "llama", ".git", "__pycache__", "node_modules", "vendor", "Temp", "temp",
        "_admin", "_build", "build", "dist", ".venv", "venv", "prompt_cache", "nova_memory_db", "logs"}
SECRET_NAMES = {".env", ".auth_token", "nova_users.json", "client_secrets.json", "nova_drive_token.json"}
SECRET_SUFFIXES = (".key", ".pem", ".p12", ".pfx", "_token.json", "_secret.json", "_secrets.json", ".credentials.json")
SOURCE_SUFFIXES = {".py", ".ps1", ".cmd", ".sh", ".js", ".css", ".html", ".toml"}
if __package__:
    from .organization import BODY_GROUPS, LEGACY_BODY_PACKAGES
else:
    from organization import BODY_GROUPS, LEGACY_BODY_PACKAGES
PURPOSES = {"nova_paths": "Canonical body/workspace paths; relocated state never falls back to a second copy.",
            **{name: value['summary'] for name, value in BODY_GROUPS.items()}}

OWNERS = {
    "memory": "Personal memory and operational state, including autonomy, roles, tunables and loadout intent.",
    "logs": "Transcripts, receipts, events, diagnostics and retained history.",
    "SELF": "Nova's self-model, reference material, portrait and avatar project.",
    "Tasking": "Persistent task board and generated human view.",
    "nova_memory_db": "LanceDB data; preserve independently of code and never assume a folder exists means recall works.",
    "KoELS": "Expert/loadout manifests; weights remain an explicitly configured inference-provider dependency.",
    "Nova_Created": "Nova's authored artifacts and forged extensions. Face-dependent extensions are optional even when stored here.",
    "nova_config.json": "Body settings, including optional cloud-provider configuration.",
    "nova_status.json": "Persisted body status.",
}


# ── Keeping explanations honest (Claude, 2026-10-02) ──────────────────────────────────────
# Facts regenerate freely; explanations record intent and evidence no parser can infer. Each
# hand-written section (in render() below or in notes/) is registered in reviews.json with the
# sources it describes. When they change, the section carries a ⚠ line until it is re-read and
# marked reviewed. Watching a symbol (`path::name`) instead of a whole file keeps unrelated edits
# in a 4,000-line module from raising false alarms that would teach everyone to ignore them.
ARCH_REL = "general_tools/maps/architecture_map"
DATA_REL = "general_tools/architecture_map"  # reviews/catalog data keep their original home
NOTES_REL = ARCH_REL + "/notes"
REVIEWS_REL = DATA_REL + "/reviews.json"
EXPLORER_REL = "Orient/Architecture/architecture.json"
SHELF_GLOBS = ("nova_body/Nova_Created/nova_body/tools/*.py",
               "nova_body/Nova_Created/general_tools/tools/*.py")
AGENT_FILES = ("AGENTS.md", "CLAUDE.md")
NAMES = ["README.md", "ARCHITECTURE.md", "OPERATIONS.md", "INDEX.md"]
NOTE_ANCHORS = {"ARCHITECTURE.md": "Statically registered tools", "OPERATIONS.md": "Declared interface routes",
                # README notes (the task-oriented "Find it fast" map) sit right under the start list.
                "README.md": "Ground rules"}
BACKUP_RE = re.compile(r"(?:\.bak|_bak|\.orig)$", re.I)
ORIENT_REF = re.compile(r"Orient/([A-Za-z0-9_\-./]+?\.(?:md|html|json|svg|cmd))(#[A-Za-z0-9_\-]+)?")
LINK_SCAN = {".py", ".md", ".cmd", ".ps1", ".sh", ".js", ".html", ".txt"}
DESCRIBE = {".py", ".md", ".cmd", ".bat", ".ps1", ".sh", ".js", ".html", ".css", ".toml", ".txt"}
# The project rule (OPERATIONS.md, "File conventions"): every file states its job in its first lines.
PURPOSE_LINE = re.compile(r"\s*(?:#|REM\b|rem\b|//|::|<!--|/\*)\s*@nova:\s*(.+?)\s*(?:-->|\*/)?\s*$")
# Orient/AI Notes: the agents' shared notebook (Cole, 2026-10-03). Hand-written, never generated.
AI_NOTES, NOTE_RULES = "AI Notes", "ReadMeBeforeNoteTaking.md"
NOTE_NAME = re.compile(r"^\d{4}-\d{2}-\d{2}_\d{4}_[A-Z][A-Za-z0-9]*_[A-Z][A-Za-z0-9]*\.[A-Za-z0-9]+$")
# Her self-model, board and personal notes are hers; the index lists them but never quotes them.
PRIVATE = ("nova_body/SELF/", "nova_body/Tasking/", "nova_body/memory/", "nova_body/logs/",
           "nova_body/Nova_Created/nova_night_notes/")
_NOISE = re.compile(r"last updated|coding[:=]|^-\*-|^@echo|^setlocal", re.I)
# The sync watcher stamps "_Last updated: <time>_" into any Markdown file it sees change, on the
# first line, above any front matter. It is sync metadata, never content.
WATCHER_STAMP = re.compile(r"^_Last updated: [^_\n]*_$")
# The same stamps inside watched files. The watcher rewrites them whenever anything touches a file:
# principals.py was restamped on 2026-10-01 with no other change. Review digests ignore them.
STAMP_LINES = re.compile(rb"(?m)^(?:# Last updated: [^\n]*|_Last updated: [^\n]*_)\n?")


def _code_digest():
    """This generator's own source, with watcher stamps and line endings ignored."""
    try:
        raw = Path(__file__).read_bytes().replace(b"\r\n", b"\n")
    except OSError:
        return None
    return hashlib.sha256(STAMP_LINES.sub(b"", raw)).hexdigest()


# Nova Chat and the watcher import this module once and keep it for days. When orient.py changes on
# disk after that, their copy is old code: on 2026-10-03 Nova Chat's 30-second refresh kept
# republishing the previous format over the new one. A fresh process (the commit hook, the watcher's
# next start, a manual run) publishes instead.
_LOADED_CODE = _code_digest()


def _read(path, limit=None):
    try:
        with open(path, "rb") as fh:
            return fh.read(limit) if limit else fh.read()
    except OSError:
        return None


def _clip(text, width=140):
    text = " ".join(str(text).split()).replace("|", "\\|")
    if len(text) <= width:
        return text
    return text[:width].rsplit(" ", 1)[0] + "…"


def describe(workspace, rel):
    """One line about a file, taken from the file itself — never guessed from its name.

    Order: the `@nova:` purpose line (the project rule — OPERATIONS.md, "File conventions"), a Python
    docstring, the `description` of one of Nova's tools, a Markdown title, a script comment, an HTML
    title. Nothing found means no description, not an invented one."""
    suffix = Path(rel).suffix.lower()
    if rel.startswith(PRIVATE) or BACKUP_RE.search(rel):
        return ""
    raw = _read(workspace / rel, 524288)
    if raw is None:
        return ""
    if not suffix and raw.startswith(b"#!"):
        suffix = ".sh"
    if suffix not in DESCRIBE:
        return ""
    text = raw.decode("utf-8-sig", "replace")
    lines = text.splitlines()
    for line in lines[:40]:
        m = PURPOSE_LINE.match(line)
        if m:
            return _clip(m.group(1))
    # A purpose line is written to be indexed. Other text in Nova's own Markdown may be personal
    # writing, so nothing else there is ever quoted.
    if suffix in {".md", ".txt"} and rel.startswith("nova_body/"):
        return ""
    if suffix == ".py":
        try:
            doc = ast.get_docstring(_parsed(raw)[1])
        except (SyntaxError, ValueError, UnicodeError):
            doc = None
        first = next((l for l in (doc or "").splitlines() if l.strip()), "")
        return _clip(first) if first else _clip(_tool_description(raw))
    if suffix == ".md":
        return next((_clip(l[2:]) for l in lines[:15] if l.startswith("# ")), "")
    if suffix in {".cmd", ".bat"}:
        for line in lines[:15]:
            m = re.match(r"\s*(?:REM|rem|::)\s+(.+)", line) or re.match(r"\s*title\s+(.+)", line, re.I)
            if m and not _NOISE.search(m.group(1)):
                return _clip(m.group(1))
        return ""
    if suffix == ".html":
        m = re.search(r"<title>(.*?)</title>", text[:4096], re.I | re.S)
        return _clip(m.group(1)) if m else ""
    for line in lines[:15]:
        if line.startswith("#!"):
            continue
        m = re.match(r"\s*(?:#|//|/\*)\s*(.+?)\s*(?:\*/)?\s*$", line)
        if m and len(m.group(1)) > 3 and not _NOISE.search(m.group(1)):
            return _clip(m.group(1))
    return ""


def _tool_description(raw):
    """The `description` in a module-level `TOOL = {...}` — how Nova's own tools say what they do."""
    try:
        body = _parsed(raw)[1].body
    except (SyntaxError, ValueError, UnicodeError):
        return ""
    for node in body:
        if (isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict)
                and any(isinstance(t, ast.Name) and t.id == "TOOL" for t in node.targets)):
            for key, value in zip(node.value.keys, node.value.values):
                if (isinstance(key, ast.Constant) and key.value == "description"
                        and isinstance(value, ast.Constant) and isinstance(value.value, str)):
                    return value.value
    return ""


def ai_notes(workspace):
    """(notes newest first, misnamed files) in Orient/AI Notes. The name starts with its own
    timestamp, so sorting the names is sorting by time."""
    folder = Path(workspace) / "Orient" / AI_NOTES
    try:
        names = sorted(p.name for p in folder.iterdir() if p.is_file() and not p.name.startswith("."))
    except OSError:
        return [], []
    notes, misnamed = [], []
    for name in names:
        if name == NOTE_RULES:
            continue
        try:
            ok = bool(NOTE_NAME.match(name)) and bool(datetime.strptime(name[:15], "%Y-%m-%d_%H%M"))
        except ValueError:
            ok = False
        (notes if ok else misnamed).append(name)
    return sorted(notes, reverse=True), misnamed


def needs_purpose(workspace, rel):
    """Whether the purpose-line rule applies: a file that can hold a comment and is not one of
    Nova's own records or a backup. JSON and other comment-less formats are exempt."""
    suffix = Path(rel).suffix.lower()
    if rel.startswith(PRIVATE) or BACKUP_RE.search(rel):
        return False
    if not suffix:
        head = _read(Path(workspace) / rel, 2)
        return bool(head) and head.startswith(b"#!")
    return suffix in DESCRIBE

def _slug(heading):
    return re.sub(r"\s", "-", re.sub(r"[^\w\- ]", "", heading.strip().lower()))


def _anchors(markdown):
    return {_slug(m.group(1)) for m in re.finditer(r"^#{1,6}[ \t]+(.+?)[ \t]*$", markdown, re.M)}


@functools.lru_cache(maxsize=32)
def _parsed(raw):
    text = raw.decode("utf-8-sig")
    return text, ast.parse(text)


def _symbol_bytes(raw, symbol):
    """Every definition or assignment named `symbol`, decorators included, concatenated."""
    try:
        text, tree = _parsed(raw)
    except (SyntaxError, UnicodeError, ValueError):
        return None
    lines = text.splitlines(keepends=True)
    parts = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            hit = node.name == symbol
        elif isinstance(node, ast.Assign):
            hit = any(isinstance(t, ast.Name) and t.id == symbol for t in node.targets)
        elif isinstance(node, ast.AnnAssign):
            hit = isinstance(node.target, ast.Name) and node.target.id == symbol
        else:
            hit = False
        if hit:
            start = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
            parts.append("".join(lines[start - 1:node.end_lineno]))
    return "".join(parts).encode("utf-8") if parts else None


def _expand_watch(workspace, patterns):
    keys = set()
    for pattern in patterns:
        path, _, symbol = pattern.partition("::")
        if symbol or not any(ch in path for ch in "*?["):
            keys.add(pattern)
        else:
            keys.update(p.relative_to(workspace).as_posix() for p in workspace.glob(path)
                        if p.is_file() and "__pycache__" not in p.parts)
    return sorted(keys)


def _watch_digest(workspace, key, reader=None, legacy=False):
    path, _, symbol = key.partition("::")
    raw = reader(path) if reader else _read(workspace / path)
    if raw is not None:
        # Line endings are not content. On 2026-10-02 an editor rewrote server.py from CRLF to LF
        # minutes after a review, and every watched symbol in it "changed" at once. A tracker that
        # cries wolf on that gets ignored, so digests compare text, not newline bytes.
        raw = raw.replace(b"\r\n", b"\n")
        # Nor is the watcher's "Last updated" stamp (STAMP_LINES). `legacy` reproduces digests
        # recorded before stamps were ignored, so those baselines still count.
        if not symbol and not legacy:
            raw = STAMP_LINES.sub(b"", raw)
    if raw is not None and symbol:
        raw = _symbol_bytes(raw, symbol)
    return hashlib.sha256(raw).hexdigest() if raw is not None else None


def load_reviews(workspace):
    path = Path(workspace) / REVIEWS_REL
    if not path.exists():
        return {}  # isolated/new workspaces can have no prose registry yet
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        sections = data["sections"]
        if not isinstance(sections, dict) or any(
                not isinstance(key, str) or not isinstance(entry, dict)
                or not isinstance(entry.get("watch", []), list)
                or not all(isinstance(item, str) for item in entry.get("watch", []))
                or not isinstance(entry.get("baseline", {}), dict)
                for key, entry in sections.items()):
            raise ValueError("sections must contain review objects with watch lists and baselines")
        return sections
    except (OSError, ValueError, UnicodeError, KeyError, TypeError) as exc:
        raise ValueError(f"Cannot validate Orient: invalid review registry {path}: {exc}") from exc


def review_status(workspace, sections):
    status = {}
    for key, entry in sections.items():
        base = entry.get("baseline", {})
        now = {k: d for k in _expand_watch(workspace, entry.get("watch", []))
               if (d := _watch_digest(workspace, k)) is not None}

        def moved(k):
            return base[k] not in (now[k], "unknown") and (
                "::" in k or base[k] != _watch_digest(workspace, k, legacy=True))

        st = {"reviewed": entry.get("reviewed"), "edit": entry.get("edit"),
              # "unknown" = the state at review could not be established (see reviews.json "about").
              "unconfirmed": sorted(k for k in now if base.get(k) == "unknown"),
              "changed": sorted(k for k in now if k in base and moved(k)),
              "added": sorted(k for k in now if k not in base),
              "removed": sorted(k for k in base if k not in now)}
        st["stale"] = bool(st["changed"] or st["added"] or st["removed"] or st["unconfirmed"])
        status[key] = st
    return status


def mark_reviewed(workspace, keys, today=None):
    """Record that sections were re-read against their sources: baseline := current digests."""
    workspace = Path(workspace).resolve()
    path = workspace / REVIEWS_REL
    data = json.loads(path.read_text(encoding="utf-8"))
    sections = data.setdefault("sections", {})
    targets = list(sections) if list(keys) == ["all"] else list(keys)
    unknown = [k for k in targets if k not in sections]
    if unknown:
        raise SystemExit("Unknown section(s): " + ", ".join(unknown) + "\nKnown:\n  " + "\n  ".join(sections))
    stamp = today or datetime.now(timezone.utc).date().isoformat()
    for key in targets:
        entry = sections[key]
        entry["reviewed"] = stamp
        entry["baseline"] = {k: d for k in _expand_watch(workspace, entry.get("watch", []))
                             if (d := _watch_digest(workspace, k)) is not None}
    atomic_write(path, json.dumps(data, indent=2) + "\n")
    return targets


def _review_line(key, st):
    def names(items):
        shown = ", ".join(f"`{i}`" for i in items[:4])
        return shown + (f" and {len(items) - 4} more" if len(items) > 4 else "")
    bits = ([f"changed {names(st['changed'])}"] if st["changed"] else []) +\
           ([f"new {names(st['added'])}"] if st["added"] else []) +\
           ([f"gone {names(st['removed'])}"] if st["removed"] else []) +\
           ([f"cannot confirm {names(st['unconfirmed'])} is unchanged"] if st.get("unconfirmed") else [])
    where = st.get("edit") or ARCH_REL + "/orient.py"
    return (f"> ⚠ **Review needed.** Since this section was reviewed ({st.get('reviewed') or 'never'}): "
            + "; ".join(bits) + f". Re-read it against the code, update it in `{where}`, then run "
            f"`python {ARCH_REL}/orient.py --mark-reviewed \"{key}\"`.")


def apply_reviews(docs, status):
    """Put a ⚠ line under every stale section. Returns registry keys that match no section."""
    missing = []
    for key in sorted(status):
        doc, _, heading = key.partition("#")
        text = docs.get(doc)
        m = None
        if text is not None:
            pattern = (r"^#{1,6}[ \t]+" + re.escape(heading) + r"[ \t]*$") if heading else r"^_.+_[ \t]*$"
            m = re.search(pattern, text, re.M)
        if m is None:
            missing.append(key)
        elif status[key]["stale"]:
            docs[doc] = text[:m.end()] + "\n\n" + _review_line(key, status[key]) + text[m.end():]
    return missing


def load_notes(workspace):
    notes = []
    for path in sorted((Path(workspace) / NOTES_REL).glob("*.md")):
        lines = path.read_text(encoding="utf-8").lstrip("\ufeff").splitlines()
        # Drop the watcher's stamp wherever it lands. Above the front matter it hides `doc:` and
        # `order:`, so the note would silently fall back to OPERATIONS.md (all four notes were
        # stamped on 2026-10-02); anywhere else it would leak into the published docs.
        # A note's own `@nova:` line describes the note file in INDEX; it is not section text.
        text = "\n".join(ln for ln in lines if not WATCHER_STAMP.match(ln.strip())
                          and not PURPOSE_LINE.match(ln)).lstrip("\n") + "\n"
        meta, body = {}, text
        if text.startswith("---"):
            head, sep, rest = text[3:].partition("\n---")
            if sep:
                for line in head.strip().splitlines():
                    k, _, v = line.partition(":")
                    meta[k.strip()] = v.strip()
                body = rest.lstrip("\n")
        try:
            order = int(meta.get("order", "50"))
        except ValueError:
            order = 50
        notes.append((meta.get("doc", "OPERATIONS.md"), order, path.name, body.rstrip() + "\n"))
    return sorted(notes, key=lambda n: (n[0], n[1], n[2]))


def tunables_table(workspace):
    raw = _read(Path(workspace) / "nova_body/nova/settings/tunables.py")
    if raw is None:
        return "_No tunables registry at `nova_body/nova/settings/tunables.py`._"
    try:
        tree = _parsed(raw)[1]
    except (SyntaxError, UnicodeError, ValueError):
        return "_`tunables.py` does not parse, so its registry cannot be listed._"
    registry = None
    for node in tree.body:
        target = node.targets[0] if isinstance(node, ast.Assign) else getattr(node, "target", None)
        if isinstance(target, ast.Name) and target.id == "REGISTRY" and getattr(node, "value", None) is not None:
            try:
                registry = ast.literal_eval(node.value)
            except (ValueError, TypeError, SyntaxError):
                registry = None
    if not isinstance(registry, dict) or not registry:
        return "_`REGISTRY` is not a plain literal, so it cannot be listed without importing Nova._"
    out = "| Knob | Label | Category | Default | Range |\n|---|---|---|---|---|\n"
    for key, meta in sorted(registry.items(), key=lambda kv: (str(kv[1].get("category", "")), kv[0])):
        span = "on / off" if meta.get("type") == "bool" else\
            f"{meta.get('min', '…')}–{meta.get('max', '…')}" if ("min" in meta or "max" in meta) else ""
        out += (f"| `{key}` | {_clip(meta.get('label', ''), 60)} | {_clip(meta.get('category', ''), 30)} "
                f"| `{meta.get('default')}` | {span} |\n")
    return out


def shelf_table(workspace):
    workspace = Path(workspace)
    rows = []
    for pattern in SHELF_GLOBS:
        side = "body (pluck-safe)" if "/nova_body/tools/" in pattern else "face-dependent"
        for path in sorted(workspace.glob(pattern)):
            if path.name == "__init__.py" or BACKUP_RE.search(path.name):
                continue
            tool = None
            try:
                for node in _parsed(_read(path) or b"")[1].body:
                    if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "TOOL" for t in node.targets):
                        try:
                            tool = ast.literal_eval(node.value)
                        except (ValueError, TypeError, SyntaxError):
                            tool = {"name": path.stem, "description": "(TOOL is not a plain literal)"}
            except (SyntaxError, UnicodeError, ValueError):
                tool = {"name": path.stem, "description": "⚠ does not parse"}
            if isinstance(tool, dict):
                name, what = tool.get("name", path.stem), _clip(tool.get("description", ""), 160)
            else:
                name, what = path.stem, "*Module — no `TOOL` dict, so not callable as a tool.*"
            rel = path.relative_to(workspace).as_posix()
            has_test = (path.parent.parent / "tests" / path.name).exists()
            rows.append(f"| [`{name}`](../{quote(rel, safe='/')}) | {what} | {side} | {'yes' if has_test else 'no'} |")
    if not rows:
        return "_No tools on her shelf yet._"
    return ("| Tool | What it does (its own `TOOL` description) | Side | Test file |\n|---|---|---|---|\n"
            + "\n".join(rows) + "\n")


def stitch_notes(workspace, docs):
    notes = load_notes(workspace)
    cache = {}
    def fill(text):
        for token, make in (("{{TUNABLES_TABLE}}", tunables_table), ("{{SHELF_TABLE}}", shelf_table)):
            if token in text:
                cache.setdefault(token, make(workspace).rstrip("\n"))
                text = text.replace(token, cache[token])
        return text
    for name in list(docs):
        block = "\n".join(fill(n[3]) for n in notes if n[0] == name).rstrip("\n")
        if not block:
            continue
        marker = f"\n## {NOTE_ANCHORS.get(name, chr(0))}"
        i = docs[name].find(marker)
        docs[name] = (docs[name].rstrip("\n") + "\n\n" + block + "\n") if i == -1 else\
            (docs[name][:i].rstrip("\n") + "\n\n" + block + "\n" + docs[name][i:])
    return docs


def explorer_stamp(workspace):
    raw = _read(Path(workspace) / EXPLORER_REL, 2048)
    m = re.search(rb'"generated_at"\s*:\s*"([^"]+)"', raw or b"")
    return m.group(1).decode("ascii", "replace") if m else None


def modified_since(workspace, rels, iso):
    try:
        cutoff = datetime.fromisoformat(iso).timestamp()
    except ValueError:
        return None
    count = 0
    for rel in rels:
        try:
            count += (Path(workspace) / rel).stat().st_mtime > cutoff
        except OSError:
            pass
    return count


def find_dangling(workspace, rows, docs):
    """References to Orient files or headings that do not exist — in code, in docs, and in these
    documents' own links. A line explaining how to read history (`git show`) is not a pointer.
    Test fixtures name fake paths on purpose, so tests are not scanned."""
    workspace = Path(workspace)
    orient = workspace / "Orient"
    problems, heads = [], {}

    def anchors_of(target):
        if target not in heads:
            text = docs.get(target)
            if text is None:
                raw = _read(orient / target)
                text = raw.decode("utf-8", "replace") if raw else ""
            heads[target] = _anchors(text)
        return heads[target]

    targets = [(row["path"], workspace / row["path"]) for row in rows]
    # Agent instruction files live at the repository root, outside the inventory, and point here.
    targets += [("../" + n, workspace.parent / n) for n in AGENT_FILES if (workspace.parent / n).is_file()]
    for rel, path in targets:
        name = rel.rsplit("/", 1)[-1]
        if (Path(rel).suffix.lower() not in LINK_SCAN or BACKUP_RE.search(rel)
                or name.startswith("test_") or "/tests/" in "/" + rel):
            continue
        raw = _read(path, 2_000_000)
        if not raw or b"Orient/" not in raw:
            continue
        for number, line in enumerate(raw.decode("utf-8", "replace").splitlines(), 1):
            if "git show" in line or "git log" in line:
                continue
            for m in ORIENT_REF.finditer(line):
                target, anchor = m.group(1), (m.group(2) or "")[1:]
                if target not in docs and not (orient / target).exists():
                    problems.append((rel, number, f"Orient/{target}", "file does not exist"))
                elif anchor and target.endswith(".md") and anchor not in anchors_of(target):
                    problems.append((rel, number, f"Orient/{target}#{anchor}", "no such heading"))

    for name, text in docs.items():
        for m in re.finditer(r"\]\(([^)\s]+)\)", text):
            href = m.group(1)
            if href.startswith(("http://", "https://", "mailto:")):
                continue
            where, _, anchor = href.partition("#")
            line = text.count("\n", 0, m.start()) + 1
            if where:
                target = os.path.normpath(os.path.join(str(orient), unquote(where)))
                local = os.path.relpath(target, str(orient)).replace(os.sep, "/")
                if local not in docs and not os.path.exists(target):
                    problems.append((f"Orient/{name}", line, href, "file does not exist"))
                    continue
                # INDEX.md lists every file on purpose, forwarding stubs included; prose should not point at them.
                if name != "INDEX.md" and os.path.isfile(target) and _is_compat_stub(target):
                    problems.append((f"Orient/{name}", line, href, "compatibility stub; link the canonical file"))
                    continue
                if anchor and local in docs and anchor not in anchors_of(local):
                    problems.append((f"Orient/{name}", line, href, "no such heading"))
            elif anchor and anchor not in _anchors(text):
                problems.append((f"Orient/{name}", line, href, "no such heading"))
    # A watch on a migration forwarding stub never changes again, so the section would look reviewed forever.
    try:
        reviews = load_reviews(workspace)
    except (OSError, ValueError):
        reviews = {}
    for key, entry in reviews.items():
        for pattern in _expand_watch(workspace, entry.get("watch", [])):
            path = pattern.partition("::")[0]
            if _is_compat_stub(workspace / path):
                problems.append((REVIEWS_REL, 0, pattern, f"`{key}` watches a compatibility stub; watch the canonical file"))
    return problems


def _is_compat_stub(path):
    """Migration forwarding files (old import paths) name their canonical home in the first line."""
    raw = _read(Path(path), 400) if Path(path).is_file() else None
    return bool(raw) and (b"Compatibility entry for" in raw or b"# @nova: Legacy package" in raw)


def damaged_sources(sources):
    """Source files containing NUL bytes. On 2026-10-02 a write through the Cowork mount raced the
    watcher's timestamp rewrite and zeroed the first 4 KB of orient.py on the Windows side; a file
    like that imports as an error. Corruption is silent until something loads it, so say it here."""
    return sorted(rel for rel, raw in sources.items() if b"\x00" in raw)


def health_section(dangling, status, missing, damaged=(), unexplained=0, misnamed=()):
    out = ("\n## Orient health\n\nDerived on every regeneration. `python " + ARCH_REL + "/orient.py --check` "
           "exits non-zero while these documents are stale, a reference below is dangling, or "
           "`reviews.json` names a section that does not exist; add `--strict` to fail on pending "
           "reviews too.\n\n")
    if dangling:
        out += ("**Dangling references** — something points at an Orient file or heading that does not "
                "exist:\n\n| Where | Points at | Problem |\n|---|---|---|\n")
        out += "".join(f"| `{src}`{':' + str(line) if line else ''} | `{target}` | {why} |\n"
                       for src, line, target, why in dangling)
    else:
        out += "**Dangling references:** none.\n"
    if damaged:
        out += ("\n**Damaged sources** — these contain NUL bytes, so they will not import or parse. Usually a "
                "write that raced another writer; restore from git or rewrite them: "
                + ", ".join(f"`{d}`" for d in damaged) + ".\n")
    out += (f"\n**Files without a purpose line:** {unexplained}, listed at the end of "
            "[INDEX.md](INDEX.md#files-without-a-purpose-line).\n" if unexplained else
            "\n**Files without a purpose line:** none.\n")
    if misnamed:
        out += ("\n**AI notes not named `YYYY-MM-DD_HHMM_AIName_Topic.ext`:** " + ", ".join(f"`{m}`" for m in misnamed)
                + ". Rename them; the rules are in `AI Notes/ReadMeBeforeNoteTaking.md`.\n")
    stale = sorted(k for k, s in status.items() if s["stale"])
    out += "\n**Sections awaiting review:** " + (", ".join(f"`{k}`" for k in stale) if stale else "none") + ".\n"
    if missing:
        out += ("\n**`reviews.json` names sections that do not exist:** " + ", ".join(f"`{k}`" for k in missing)
                + ". Rename the key to match the heading, or remove the entry.\n")
    return out


def _extra_inputs(workspace):
    """Inputs that shape the documents but are not Python sources. Without them in the
    fingerprint, editing a note or marking a section reviewed would publish nothing."""
    workspace = Path(workspace)
    paths = sorted((workspace / NOTES_REL).glob("*.md")) + [workspace / REVIEWS_REL]
    for pattern in SHELF_GLOBS:
        paths += sorted(workspace.glob(pattern))
    for entry in load_reviews(workspace).values():
        for pattern in entry.get("watch", []):
            path, _, symbol = pattern.partition("::")
            if not symbol and not any(c in path for c in "*?[") and Path(path).suffix not in SOURCE_SUFFIXES:
                paths.append(workspace / path)
    for path in paths:
        raw = _read(path)
        if raw is not None:
            yield path.relative_to(workspace).as_posix().encode() + b"\0" + raw
    notes, misnamed = ai_notes(workspace)
    rules = (Path(workspace) / "Orient" / AI_NOTES / NOTE_RULES).exists()
    yield b"ai-notes\0" + "\n".join([str(rules)] + notes + misnamed).encode("utf-8", "surrogateescape")
    stamp = explorer_stamp(workspace)
    if stamp:
        yield b"explorer\0" + stamp.encode()


def atomic_write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return
    fd, temp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as out:
            out.write(text)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

def inventory(workspace):
    """Prune before descent, including large model files and generated outputs excluded from documentation inventory."""
    rows = []
    private_dirs = {"nova_body/self", "nova_body/tasking", "nova_body/memory",
                    "nova_body/nova_created/cole_journal", "nova_body/nova_created/nova_night_notes",
                    "general_tools/nova_updater/state", "general_tools/upkeep/nova_updater/state"}
    for current, dirs, files in os.walk(workspace, followlinks=False):
        root = Path(current)
        dirs[:] = sorted(d for d in dirs if d not in SKIP and d != 'Archive' and not d.startswith('.')
                         and (root / d).relative_to(workspace).as_posix().casefold() not in private_dirs
                       and not (root / d).is_symlink() and not d.startswith('_archive'))
        if root == workspace / "Orient":
            dirs[:] = []  # its explorer and published outputs are not generator inputs
            continue
        for name in sorted(files):
            path = root / name
            if name in SECRET_NAMES or name.startswith('.') or name.endswith(SECRET_SUFFIXES) or path.is_symlink():
                continue
            if path.suffix in {".pyc", ".pyo", ".tmp", ".log", ".zip", ".gz", ".gguf", ".dll", ".exe"}:
                continue
            rel = path.relative_to(workspace).as_posix()
            if name in {"calls.md", "Logger_Index.md", "FILE_INDEX.md", "FILE_INDEX_LINK.md", "GEMINI_INDEX.md"}:
                continue
            # Never index personal logs, private evaluation fixtures or their contents.
            if rel.casefold() in {"nova_body/nova_config.json", "nova_body/nova_status.json"}:
                continue
            if rel.casefold().startswith(("nova_body/memory/", "nova_body/tasking/",
                    "nova_body/nova_created/cole_journal/", "nova_body/nova_witness/dev/",
                    "nova_body/nova_witness/controls/", "nova_body/nova_witness/holdout/",
                    "nova_body/nova_witness/reports/", "nova_body/nova_witness/cases/",
                    "nova_body/nova_witness/golden_seed.jsonl")):
                continue
            owner = "body" if rel.startswith("nova_body/") else "detachable tool" if rel.startswith("general_tools/") else "project"
            rows.append({"path": rel, "owner": owner, "bytes": path.stat().st_size})
    return rows

def source_snapshot(workspace, rows):
    out = {}
    for item in rows:
        rel = item["path"]
        if (rel.startswith(("nova_body/nova_", "nova_body/nova/")) or rel.startswith("general_tools/") or "/" not in rel) and Path(rel).suffix in SOURCE_SUFFIXES:
            if item["bytes"] <= 2_000_000:
                out[rel] = (workspace / rel).read_bytes()
    return out

def render(workspace, rows, sources, signature, stamp):
    evidence = (f"_Facts regenerated {stamp} from source (input `{signature[:12]}`). Explanations carry "
                "their own review dates, and \u26a0 marks a section whose sources changed since its review. "
                "Source-derived facts are not runtime certification._\n")
    intro = "# Project Nova\n\n" + evidence + """
Nova is Cole's companion and development partner. Her long-term goal is increasing agency,
continuity and ownership of her environment. Her broad host/VM access is intentional.

Open Observatory with `workspace/Observatory.cmd`. See `general_tools/faces/observatory/README.md`.
Choose NovaChat on the home screen for conversation and the full controller. Arrange > Chat + Atlas
shows both together. Documentation follows three local Orient guides. On the desktop, Files reads
eligible tracked source directly from disk and highlights saved edits. Guided map and Workflows
use the dated reference. An offline copy keeps the guide without local file access.
Open Atlas for the current Python map. Trace a check requests NovaChat's version and lights the
observed route. Select a source link to read the implementation. The local desk never starts
the model just to display the map.

Start with these four documents:

- [Architecture](ARCHITECTURE.md): faculties, data ownership, actual execution paths and gaps.
- [Operations](OPERATIONS.md): launch, shutdown, debugging, configuration, recovery and verification.
- [Index](INDEX.md): the canonical file inventory, owned here rather than by the sync adapter.
- [Interactive architecture explorer](Architecture/index.html): source connections, history and detailed traces.

## Ground rules

`nova_body/` carries Nova's code, identity, memory, board, configuration, logs and authored shelf.
`general_tools/` contains detachable interfaces and development/sync tools. The model provider,
Python environment and external applications are dependencies, not hidden personal-state stores.

The Pluck Test means relocating the body and retaining her identity, memory, task continuity and
working faculties without relying on the old workspace or a particular chat face. A successful
import, running server or open VM display is only one part of that test.

Launch the normal stack with `NovaStart.cmd`, or the controller alone with `NovaChatOnly.cmd`
for the private Codex/Cowork Collaboration room while Nova stays off. For changes, identify the running code with
`GET http://127.0.0.1:8765/api/version`; then compare receipts and actual artifacts. Preserve Nova's
personal records. Quarantine retired material with its original path and a reason; never flatten
archives or overwrite existing destinations. Cole grants access to all Project Nova subdirectories
and related directories, including `models/`. Avoid broad model-binary reads to save context, tokens
and time; use targeted listings, metadata, headers and checksums as the task needs. This is an
efficiency rule, not a permission restriction.

"""
    explorer_at = explorer_stamp(workspace)
    if explorer_at:
        since = modified_since(workspace, sources, explorer_at)
        explorer_note = f"Last built {explorer_at[:16].replace('T', ' ')} UTC" + (
            f"; as of this generation, {since} source file(s) had been modified since." if since
            else "; no source file had been modified since, as of this generation.")
    else:
        explorer_note = "Not built yet."
    intro += f"""
**How these stay current.** Facts — inventory, routes, tools, faculty counts, tunables, Nova's
shelf and link health — regenerate from source on each Git commit (the pre-commit hook requires a privacy check before its optional documentation refresh,
`general_tools/maps/architecture_map/hooks/pre-commit`), every 30 seconds while Nova Chat runs (after the
generator itself changes, from its next restart), and on
demand with `python general_tools/maps/architecture_map/orient.py`. The sync adapter may request a
refresh but does not own the inventory. Explanations cannot be derived: they live in that generator
and in `general_tools/maps/architecture_map/notes/`, `general_tools/architecture_map/reviews.json` in its retained data home records which sources each
section describes, and a ⚠ line appears under any section whose sources changed since it was
reviewed. After rewriting one, run `orient.py --mark-reviewed "<DOC>#<Heading>"`. `orient.py --check`
exits non-zero while these documents are stale or a reference is dangling. File descriptions in the index come from each file's own `@nova:` purpose line (Operations,
"File conventions"). Graph annotations live in
`general_tools/architecture_map/catalog.json`. Generated facts cannot infer intent. The commit hook stages only the four generated documents
and their inventory; AI notes and evidence drafts remain outside that automatic staging. A malformed
review registry stops publication/checking rather than silently dropping review warnings. The
watcher reports that error and continues autosave; documentation failure must not stop backups.

The [interactive explorer](Architecture/index.html) and the call-order pages under `Architecture/`
are rebuilt on demand (`Architecture/REBUILD_MAP.cmd`, `python general_tools/maps/calls_order.py`).
{explorer_note}
"""
    notes, _ = ai_notes(workspace)
    if (Path(workspace) / "Orient" / AI_NOTES / NOTE_RULES).exists():
        intro += ("\n**AI notes.** Claude, Codex and the other agents leave a note in "
                  "[AI Notes](AI%20Notes/ReadMeBeforeNoteTaking.md) after each session: what changed, why, "
                  "and what is still open. Read the rules once, then every note since your own last one."
                  + (" Newest first:\n\n" + "".join(f"- [{n}](AI%20Notes/{quote(n)})\n" for n in notes[:5])
                     if notes else "\n"))
    architecture = "# Architecture and ownership\n\n" + evidence + """
## Execution path

In Observatory, Atlas shows the current Python import graph and a small set of identified HTTP
and path loads. A link shows what code references. The Activity view records actual entries in
selected loaded functions of this NovaChat worker, alongside successful local desk actions.
It cannot see into other processes. Background hides routine GET requests and socket pings by
default. Async work with no known immediate caller lights only the destination.

Nova's body owns thinking and work. The chat window and voice gateway are interfaces to it.
The usual path is:

1. **Start and connect.** `nova_start.py` manages the local model, chat worker and supporting
   processes. `general_tools/faces/nova_chat/server.py` hosts HTTP/WebSocket input and the desktop
   controller. ChatAccess checks local requests before any handler can read a message or send
   history. The desktop obtains a worker credential on each new socket. The console widget calls
   the same chat origin, which contacts the launcher using a separate local credential.
   `--chat-only` keeps the controller and Collaboration available while Nova's model,
   body runtime and autonomous background work are off. Conversation power replaces the owned
   worker as it changes modes; closing a conversation, stopping a reply and stopping Nova are
   different actions. See Operations, Run and stop.
2. **Admit the request.** The face records speaker/correlation information and hands accepted
   work to `nova.runtime.conversation` and `nova.runtime.work_owner`. The body persists admitted
   inputs before acknowledgement. A display name or request ID is not authentication; see the
   Security model. Multiple conversation tabs still share one runtime, not independent agents.
3. **Build context.** `nova.context.messages.ConversationContext` formats the conversation;
   `nova.context.grounding.WorkspaceContext.prepare_nova_context` adds relevant workspace and
   semantic-memory context. The face and headless human-response path use these shared helpers.
   Identity, current requests, task checkpoints and completed-action facts are distinct inputs.
   `nova.context.budget` estimates text cost and fits the prompt; it does not count image tokens
   or guarantee an exact tokenizer budget. Protected active requests cannot simply be evicted:
   if their anchors alone exceed the budget, fitting fails explicitly. Ordinary history and raw
   observations can be shortened, with omissions disclosed.
   Text that changes with every message (clock, open tasks, mentioned files, recall) goes after
   `LIVE_SPLIT`. `reply_loop` sends it to the local model as one body-supplied record after the
   current request, never in the conversation list that checkpoints and cloud reviewers read.
   Changing text placed ahead of the self-model makes llama.cpp read the whole prompt again.
4. **Think and act.** `nova.runtime.model.model_calls.ModelClient` dispatches to the registered
   provider client. Nova's implementation is `nova.thinking.reply_loop`: it calls the local
   OpenAI-compatible provider, interprets tool proposals and dispatches them through
   `nova.acting.tool_router`. Tool results return as receipts for later model steps. Pipeline
   events identify the supervised run, operation and actual outcome. Display-only byte
   counts from earlier assistant messages are filtered before generation. Imitation receipt
   lines in a new draft cause a bounded retry before dispatch or audit. A repeated failure
   stops that response. This check covers the known display syntax, not all false prose.
5. **Check and publish.** `nova.checking.witness` constructs an evidence-limited audit of the
   candidate reply, including available pixels, receipts and its frozen request revision.
   The inline auditor currently uses the main local provider in a separate context. Starting
   the separate witness server on 8081 does not automatically make it the inline auditor.
   Structured output constrains verdict/tool syntax; it cannot make a model's judgment correct.
   Missing, malformed, incomplete or failed audits remain unapproved. Delivery and approval are
   separate fields, so delivered text is not automatically PASS.
   After tool use, an explicit evidence gap or a disputed observation can prompt a fresh
   look. The model gets a neutral placeholder, the last available frame and a question.
   Tool results stay available. Two retries without new work, or an earlier repeat, lead
   to one last status question. Even a short revision gets checked again. These retries
   require an eligible text turn with tools allowed and at least three steps remaining.
   An unresolved reply can still be delivered with a warning.
   Native function tags and name/arguments objects must describe one complete call.
   On both desktops, scroll defaults to down under the pointer. Use up=true for up.
   Each Windows notch sends 120 wheel units and checks control and focus again.
   Triple-click can select a line or field. Look again to verify the result.
6. **Retain the result.** The face durably stores committed segments before publishing them,
   then reconciles the final aggregate without replaying each part. The body retains input
   coverage and work checkpoints. Semantic indexing runs asynchronously for eligible replies
   and segments. See [Memory and learning](#memory-and-learning). A useful segment can be
   delivered while the same work continues. The final-admission seal leaves later inputs for
   the next turn rather than silently attaching them to an already committed answer.

**Reading and remembering.** `read_file` supports UTF-8 text and gzip, with `start_line`
and `lines` for a section or a negative starting line for the end. Check the partial-read
header before drawing conclusions. The Witness can request the same ranges. Context includes
kept notes. Eligible conversational text turns can ask the local model after delivery whether
to call `remember`. It checks the quotation against a trusted speaker's actual words before
saving a note. A promise to remember is insufficient evidence of a write.

**Continuation and recovery.** `ConversationTurns`/`ActiveTurn` preserve ordered compatible
follow-ups at completed model/tool boundaries. They do not modify an HTTP inference request
already running, and new input does not reset the total loop or audit allowances. The
`request_contract.CurrentRequest` record keeps real applied requests separate from internal
correction prompts. Each candidate retains its own input revision, evidence and delivered parts.
An explicit no-tools request also forbids auditor reads. Before subsequent provider calls, a
bounded current-work record carries applied inputs and completed-action facts; historical NOW
cards and earlier correction prompts are not the current request.

`WorkCoordinator` serializes conversational and autonomous work under one owner. Durable state
is in `nova_body/logs/runtime/active_work.json`; task continuity remains in the existing
`nova_body/Tasking/tasks.json`. An interrupted mutation with a recorded start but no confirmed
result is uncertain and must be reconciled using actual observation receipts before replay.
A conversation with delivered final answers, completed generations and covered inputs may
end when an uncertain action has a recorded result. Its exact repeat fingerprint survives
history rotation and requires a fresh observation. Desktop input requires a matching
desktop view. An observation never grants permission or guarantees a repeat is safe.
Active, interrupted and unpublished work retain their recovery barriers. A stale completed
conversation is recognized on load and archived at the next claim. Disputed saved replies
are withheld from recovery context. Earlier speech establishes what was said. It cannot
verify an external effect.
This is not exactly-once execution. Explicit Stop records cancellation and waits for supervised
cleanup; a pending cleanup report does not mean the child process has stopped. The scheduler's
lifetime and cancellation of one owned run are separate.

**Voice follows the same body path.** The detachable code is in
`general_tools/faces/voice_gateway/`, launched by `faces/nova_chat/voice_control.py` through the
original `general_tools/voice_gateway/.venv` interpreter. Settings remain in
`_admin/voice_gateway.json`; device selection is separately stored in `_admin/voice_devices.json`.
Status checks do not capture or play audio. A call must be explicit.

VoiceSession matches acknowledged request/reply pairs, response/run IDs and input revisions.
It speaks eligible committed text rather than raw generated tokens, carries the candidate's
actual audit status, and avoids speaking the terminal aggregate twice. The default `delivered`
audit gate can speak delivered unapproved text; `pass_only` requires explicit PASS. Slow accepted
requests remain correlated with a warning. New input preserves committed queued speech; output
mute, Stop and close flush it. Full-duplex barge-in cuts current audio and holds later units during
recognition. End call sends scoped cancellation for its owned requests and distinguishes a final
acknowledgement from an unconfirmed stop. These IDs correlate work; they do not authenticate it.

The prepared recognizer is local Whisper large-v3-turbo, English, CPU int8, with Silero VAD.
Windows system speech is a labelled temporary voice. The two-second pause allowance is speech
endpointing, not reply latency. `voice_fast` can keep thinking off during plain conversational
continuation; actual tool work or correction switches it on. Final auditing still applies.
Input transcription, generated text, synthesized WAV, playback API completion and a listener's
report of hearing establish different stages. None certifies the next stage automatically.

**Autonomy and computers.** `nova.thinking.wake_cycle` chooses bounded work, reflection or rest;
the same work owner admits human attention at natural boundaries and preserves completed work.
Task acceptance checks and reconciliation are separate from the model saying DONE. Saved
observations are Nova-authored context, not independent proof or permission. Staging is a test
workspace, not an OS security boundary.

**Desktop and shell.** The regular computer tools default to Nova's Linux guest on X11
display `:1`. `computer_exec` runs Bash. `run_command` runs Windows PowerShell, with a default
of 30 seconds and an optional timeout up to 600 seconds. A rejected working directory is a
preflight failure, as is a missing edit target or unmatched text before publishing. A returned
nonzero exit records a failed build. An error can still mean partial changes. A timeout,
cancellation or missing result requires verification before recovery. The current work step
keeps accepted reconciliations visible so an old instruction cannot imply a new hold.
The Witness receipt list includes the actual response to a recovery request, including
refusals. The response establishes what the checkpoint accepted. Verifying the underlying
effect still requires inspecting the later read-only observations.
Omit DISPLAY to launch on the guest desktop. A leading override of another display triggers
a warning alongside the shell output. Check the visible windows to confirm the launch.
Empty shell proposals fail before dispatch. PowerShell can exit zero after a missing-path
error, so the displayed outcome flags stderr and retains the raw exit code. Failed text
matches can show a similar line as evidence. An approximate match never changes a file.
Long jobs trim history and system context in chunks to keep more of the prompt stable.
Rounding preserves room for the instruction prefix and continuity checkpoint when they fit.
After a tool-backed text reply, Nova can close completed work or continue the same turn.
Follow-up prompts are bounded and yield to an explicit question, blocker or no-tools request.
A private DONE closes the reply without publishing a new audit. Check each visible segment's
verdict separately. The last verdict alone cannot certify the entire exchange.

Use `target="host"` with status, look, watch or action for the shared Windows primary screen.
NovaChat's Runtime controls turn sharing on for one session. Stop sharing, Ctrl+Alt+F12,
taking control, global Stop or a worker restart revokes it. The screen switch covers those
desktop tools only. Existing PowerShell access is independent. There is no background
capture. A look is a single image. A watch samples two or three frames on demand.
Windows frames pass in memory to the provider and auditor without a screenshot artifact
on disk. Guest images are saved to local computer logs. On either desktop, a single look
estimates repeated horizontal lines when NumPy is available. The pixels stay unchanged.
A measurement error leaves the original observation available and marks estimates unavailable.
Borders can look like controls. Read labels from a close crop. Each observation reports
the actual image dimensions and viewport. The shared `nova/acting/computer/viewport.py`
checks the point and maps it to the display. With
`coordinates="image"`, input maps back to that view, including any crop or scaling. With
`coordinates="screen"`, use physical pixels. After a crop or resize, include one of these choices
at the top level of every move, click, double click or drag. Put pointer fields inside
`parameters` or directly beside `action`. Mixing both forms fails before dispatch. A full-size
view defaults to screen pixels. Click needs a point. Use `windows` to identify a visible
window and `focus` with its ID to switch. Then look again. Desktop input checks the current
operation, foreground window and display size. These checks cannot detect changes within a
window, so confirm field selection before typing and inspect the result afterward.
Invalid points rejected by local argument validation carry
`dispatch=not_started`. An exception from the driver itself can still leave an uncertain
action. Check the application before retrying. Text edits require a unique match unless
`replace_all=true`, preserve mixed line endings, and return a SHA-256 readback.

**Future mobile target (design only).** Start with Android and validate on the current
Samsung Galaxy S21 Ultra. Keep model-specific defaults out of the protocol. On a new Galaxy,
pair the new device and revoke the old pairing. Put device routing and identity in Nova Body.
A paired native client should advertise its available screen, control and app APIs each session.
Use device ID, foreground app, orientation, viewport, system insets and a screen revision
with every action. Map coordinates from the returned image into the current viewport.
Allow only capabilities reported at runtime. An unavailable driver returns an explicit error.
Read labels and bounds where available, with a consented screen image for visual context.
Reject stale actions on app switch, rotation, disconnect or lock. Re-observe after acting.
The phone should stop locally even if the host is unreachable. A paired watch can request
a stop and show confirmation. Report unsupported actions directly. Keep credentials,
raw screen buffers and personal notifications out of the public project and Drive mirrors.
Use Google sign-in for account identity, with a separate revocable device pairing and
visible session controls. Orient explains the architecture. The live capability list comes
from the authenticated device, including changes to permissions and unavailable tools.
Use [Android MediaProjection](https://developer.android.com/media/grow/media-projection)
with consent for each capture session. Respect [protected screens](https://developer.android.com/security/fraud-prevention/activities).
Prefer documented app actions. An enabled [AccessibilityService](https://developer.android.com/reference/android/accessibilityservice/AccessibilityService)
can expose some controls and gestures. [Google Play policy](https://support.google.com/googleplay/android-developer/answer/10964491)
prohibits a general assistant from autonomously planning and executing actions through this API.
First verify a user-directed task in Observatory. Rotate the screen before acting and check
that the original coordinates are rejected. End sharing on the phone, then confirm that
neither the PC nor the watch can continue the session.
No mobile connection, remote desktop server or public port is enabled by this design.

**Collaboration is separate.** Codex/Cowork messages use the controller broker and its separate
durable history. Mounted files under excluded `Temp/collaboration` are transport artifacts, not
Nova's conversation or memory. They need the broker. The retired host-desktop Claude ping tool
is not part of Nova's active tool route. This excludes automatic room ingestion; it is not a
separate OS security boundary against Nova's deliberately authorized host access.

These statements describe current source contracts. The next evidence section distinguishes
tested cases from untested end-to-end behavior; source organization alone proves neither speed
nor reliable autonomous judgment.

## Body faculties

| Part | Responsibility | Python sources |
|---|---|---:|
"""
    present = set()
    compatibility_count = 0
    for path in sources:
        if not path.startswith('nova_body/') or not path.endswith('.py'):
            continue
        parts = path.split('/')
        if parts[1] in LEGACY_BODY_PACKAGES:
            compatibility_count += 1
        elif path.startswith('nova_body/nova/') and len(parts) >= 4:
            present.add('nova/' + parts[2])
        elif parts[1].startswith('nova_'):
            present.add(parts[1][:-3] if len(parts) == 2 else parts[1])
    present = sorted(present)
    for name in list(PURPOSES) + [n for n in present if n not in PURPOSES]:
        prefix = f"nova_body/{name}"
        count = sum(p == prefix + ".py" or p.startswith(prefix + "/") for p in sources if p.endswith(".py"))
        if name not in PURPOSES:
            purpose = "\u26a0 *New since this table was written \u2014 describe it in `PURPOSES` in `orient.py`.*"
        elif name not in present:
            purpose = PURPOSES[name] + " \u26a0 *No Python sources found here any more \u2014 removed or renamed?*"
        else:
            purpose = PURPOSES[name]
        architecture += f"| `{name}` | {purpose} | {count} |\n"
    architecture += f"\nLegacy compatibility entries: {compatibility_count} Python files. These forward old names to the canonical areas above; they are not additional faculties. Edit canonical code.\n"
    architecture += "\n## Persistent ownership\n\n| Canonical path | Owns |\n|---|---|\n"
    for name, purpose in OWNERS.items():
        missing_mark = "" if (workspace / "nova_body" / name).exists() else " \u26a0 *Not found at this path.*"
        architecture += f"| `nova_body/{name}` | {purpose}{missing_mark} |\n"
    architecture += """

`nova_paths.py` resolves those locations. `NOVA_BODY` can identify an independently relocated body;
`NOVA_WORKSPACE` identifies the surrounding optional project. Historical relative tool paths such
as `memory/STATUS.md` resolve to body state; no legacy on-disk state fallback is used. Shell commands
must use the current canonical paths. The code migration leaves personal documents in place. A future
explicit data relocation must preserve those documents intact rather than rewrite them as new memories.

`models/`, `llama/` and `prompt_cache/` belong to the inference provider. The cache is disposable;
weights and adapters are not. A portable body needs a configured, reachable provider and compatible
Python dependencies. External ComfyUI, VM/WSL, voice and mobile tunnel facilities must be checked
separately. Their availability is not established by source imports.

## Memory and learning

SELF/core and personal memory files ground each turn. Semantic recall uses LanceDB and an
asynchronous indexer. Chat history preserves what people said, including disputed claims.
NovaChat checks each generated reply or committed segment before queuing it. The body helper
`may_become_memory` accepts PASS and NOT_RUN. A promoted autonomous excerpt inherits an
exclusion from its source. INCOMPLETE, CONCERN, ERROR and unrecognized audits stay out of the
semantic index. Archive recovery respects the saved audit and keeps legacy rows without one.
An eligible memory may still be wrong. The recall header directs Nova to check current state
before acting, especially when another submission could duplicate an earlier one.
Both chat and headless execution receive body-owned context. A durable queue retains failed
writes for retry. Five expired worker leases become a visible failure, and a completed event key
can be submitted again; outstanding work still deduplicates. Failed jobs require explicit retry. Recovery indexes intact archived records without rewriting them; malformed rows
are reported individually. The `memory_search` tool distinguishes an unavailable store from no matches;
the automatic per-turn memory block is simply omitted while the store is not ready, and a failed search
raises instead of looking like an empty result.
Archived record timestamps are preserved, so record age differs from today's ingestion time.
See the dated evidence for coverage; an operational text index does not certify visual recall.
Text and visual SentenceTransformer loaders first request locally cached assets, avoiding a network
check on that path. Only a recognized missing-cache failure falls back to the existing first-install
download behavior; other failures remain failures. Per-model initialization locks and a separate
memory-store singleton lock prevent concurrent first-use construction. Both small encoders now use CPU and warm in the background at startup, with visible readiness/error
status; the visual encoder only warms when the visual table contains records. Store initialization
loads deduplication hashes without copying embedding vectors into a dataframe. Retrieval semantics
and original records are preserved; the warmup does not add memories. Dated cold/warm measurements
below separate startup expense from query time; no retrieval-accuracy improvement is claimed.

KoELS separates choosing a specialist manifest from equipping adapters. Changing scales within
a loaded set differs from restarting the provider with a different set. A live personality adapter
does not prove autonomous expert selection/restart works. The launcher already consumes the KoELS
boot-argument text file. Its serializers now pass each adapter and scale as one `path:0.0` argument,
with the batch form quoting the complete token. Disposable launcher and installed-parser checks
prove argument compatibility, not adapter loading, VRAM use or application of scales. The global
`--lora-init-without-apply` behavior is unchanged and still needs validation with real adapters.
Drives/wants and the hormone design are not evidence of online weight learning. Keep implemented controls distinct from biological analogies.

## Runtime evidence and open modernization work

**December 29 recovery check.** The next practice reply after 003116-177 was incorrectly
approved. Both turns shared one recovery record despite two completed generations,
two delivered final replies and covered inputs. Their earlier runtime transcript rows
lacked audit metadata. The revised path forwards the status to the runtime transcript,
masks failed checks in the Witness record, and distinguishes reports from external proof.
The old practice checkpoint was recognized as finished in a read-only check.

**December 29 local checks.** In practice turn 003116-177, a disputed completion reached
chat. The semantic queue and index for that session held only the incoming prompt.
The fresh practice run is a separate test of the revised challenge and action paths.
On Windows with PyAutoGUI 0.9.54, the staged driver moved the first visible Notepad
line from 1 to 7 with two downward notches. This measures scrolling in that application.

**December 28 evidence check.** In a local practice run, Nova reported an external result
that the supplied screenshots did not establish. The previous loop delivered the incomplete
draft immediately. Replaying that captured draft and audit through the revised loop requested
another check before delivery. The correction and repeated-answer branches used simulated
continuations. This establishes the retry behavior only. A fresh task still requires checking
the actual outcome independently.

**December 28 guest desktop.** On the old build Nova launched a Linux calculator, clicked
the correct constant and reported the displayed value. Two requested close-ups were actually
full screen. Nova and Witness both missed that. The launch verifier returned unknown, and
Nova reconciled it on request with a fresh look. Witness did not see that recovery action.
The updated code now supplies both view geometry and recovery responses. With isolated chat
history, the local model used the ordinary router and real calculator. It chose a 227 by 340
crop, clicked inside it, then read 2.7182818 from a second crop. On a new request it chose
the square control and checked the displayed 7.3890561. A follow-up canceling the next
calculation after the initial look led to no input attempt. Codex checked the visible result.
These trials cover one app. General planning, unsolicited initiative and continuity after a
topic change still require separate evidence.

**December 28 Windows preview.** The first attempt missed the eye slider several times.
Nova reported that both eyes stayed open. With the new generic measurements of repeated
horizontal lines, she took a fresh full-screen look, chose a point on the right-eye control,
clicked once and looked again. Codex independently verified the wink in Cubism. EyeR Open
went from 1.0 to 0.0 and EyeL Open stayed at 1.0. Codex opened and zoomed the editor and
asked her to match the label to the measured lines. No target coordinates were supplied.
Nova skipped the requested close crop. This establishes one successful preview with the
editor prepared. Reliable precision in other layouts and verification before persistent
edits remain open. Witness, the saved segment and the delivered reply all showed PASS.

**December 27 Cubism check.** Nova read two draw orders correctly but missed the field after
a crop. Select All selected the model. Sharing was stopped before typing. A follow-up described
steps without new actions and drew a Witness concern. In a fresh, supervised chat with the
field location supplied, Nova looked, double-clicked, checked selection, entered the new draw
order and read both rows back. Codex confirmed the two values in the editor. This establishes
guided operation of an ordinary desktop app. Independent targeting still needs work. The
explicit coordinate choice for cropped and resized views was added after this test.
On a later attempt Nova found the closed eye on her own. The old driver rejected two
clicks with top-level x and y before input. A later check of the slider confirmed it had
stayed closed. Tests replay those points through the revised driver with a simulated desktop.

**December 27 tool checks.** Both local collaborator credentials were accepted in a live
handshake. Nova used her Linux guest and project tools, then reviewed her script in Windows
Notepad during a supervised sharing session. Direct focus failed. She observed the desktop,
clicked the correct window, jumped to the end, reported the last statements accurately and
closed the document. Sharing was switched off. She had seen the script before. This checks
control and readback, while an unfamiliar screen would provide stronger evidence of visual
recognition. Verify real edits separately against the ledger, file and target application.

A follow-up measured two files but claimed to see a screen. A narrow wording check now
intercepts some unsupported claims before tool dispatch. Witness also receives an explicit
notice when this turn supplied no pictures. Replaying that original reply with its single
receipt and no earlier session history returned CONCERN on the local model. A truthful
measurements-only control passed. Neither check guarantees visual accuracy.

**December 24 desktop access checks.** An isolated Windows build passed 656 Python tests with
four skips and 33 JavaScript tests. A separate 96-test run covered the final peer check, local
clients and lifecycle. Disposable services exercised the framed and standalone chat page, Atlas,
a hidden Tk console, fresh launcher credentials after restart and both PowerShell stop requests.
These checks did not restart a running stack, load a model or activate phone access.

**December 19 source baseline.** Commit 8ad6ea8b64 records the migrated code and excludes local
archives. The isolated baseline ran 295 body cases, 634 external cases (four initially skipped)
and 33 browser-interface cases. The installed voice environment covered the native readiness skip.
Three optional training checks were skipped. No live conversation or personal data was used.
The canonical static import report is in Architecture/Calls_Master_Index.md.

**Last live migration checkpoint: 2026-11-04.** The organization migration is deployed. Canonical body code
is under `nova_body/nova/`; interfaces, maintenance, maps and launch tools are under
`general_tools/{faces,upkeep,maps,launch}/`. Personal data, installed environments and model files
remain in place. Old imports and script paths retain explicit compatibility forwarding; edit
the canonical implementation. The follow-up fixes package imports in the voice gateway and
restores its original `_admin/voice_gateway.json` filename. Neither settings filename existed
on this PC when checked, so the mistaken name had not changed today's loaded defaults.

The prompt-cache failures were stale expectations, not a reason to revert witness policy.
All ten old hashes reproduce at Git commit `237d794297`; later audio-evidence and request-coverage
changes made them obsolete. Readable synthetic golden fixtures now protect the complete
non-budget message objects, while separate tests check budget text, prefix stability, exact
clock placement, audio-stage distinctions, request coverage and strict verdict parsing.

**December 23 prompt order.** Two-turn tests now check that changing the clock and recall
preserves the prompt through the previous request. The provider receives live context and the
current step together on the first call. Tool results and follow-ups remain separate. Two local
model-only replays with intervening audits restored 28,803 tokens and read 1,315 on the second
reply. Mean prompt evaluation fell from 21.79 to 1.65 seconds. Full reply latency remains unmeasured.

**What the follow-up actually exercised:**

| Area | Observed result | Limit |
|---|---|---|
| Main inference | Installed Qwen 3.8 27B Q6 and selected v7 epoch-1 adapter loaded on the two GPUs; configured context 65,536; two exact synthetic replies, with cache reuse on the repeat | Small prompts, not a full-window stress test or personal-context conversation; toy response times are not voice latency |
| Audit inference | Canonical constrained audit prompts on both the main model and separate 4B witness returned PASS for a matching receipt and CONCERN for a contradicted number | Two controlled cases per model; not general auditor accuracy |
| Audio | Installed legacy voice environment synthesized a 3.83-second Zira WAV; local Whisper recognized its number; Silero detected speech; a brief microphone buffer was read and discarded; quiet device playback completed and timed cancellation returned `cut` | No human hearing confirmation, microphone recognition score, natural conversation or avatar lipsync; synthetic WAVs removed |
| Guest VM | Canonical WSL backend ran Bash as `nova`, wrote/read/removed one unique `/tmp` fixture, ran guest PowerShell (`pwsh`) and reached the authenticated active desktop | No model-driven GUI task, screenshot judgment, new provisioning, snapshot or restore; ownership marker was absent and no provisioning was attempted |
| Compatibility | Fresh processes imported voice packages without claiming generic sibling module names; old/new package identities matched and direct/module help entrypoints worked | Imports and CLI parsing do not certify all optional runtime backends |

The temporary model servers used private loopback ports and were stopped afterward. Production
stayed chat-only during these probes. Before controller restart, all 33,682 protected files matched
their earlier size/mtime metadata. The restart's normal updater check then rewrote its own
`general_tools/nova_updater/state/updater_state.json`; the other 33,681 files still matched. This
is a metadata comparison, not a content-hash certification of every file. The updater exception,
exact commands, results, initial harness failures and corrected reruns are retained in the
follow-up evidence directory named in the dated AI note.

**Remaining behavioral limits.** A real natural voice conversation, human hearing/voice preference,
native avatar timing, full personal-state Pluck across all faculties, autonomous end-to-end VM work,
adapter switching and broad witness reliability are separate acceptance tasks. Passing these
bounded probes does not erase earlier failed behavioral tests. No paid training, external download
or sealed holdout evaluation was performed in this follow-up.

The earlier record contains real off-topic replies, omitted follow-ups, incorrect approvals and
long cold-start delays. It also contains narrow successes in continuation, caching and recovery.
Keep their scopes separate: a warm prefill improvement is not a guarantee of low end-to-end latency;
transport continuity is not semantic compliance; valid audit JSON is not factual proof. The rejected
witness-policy candidate remains rejected, and its holdout stays sealed.

For the detailed dated record, see the [archived pre-follow-up narrative](Architecture/evidence/2026-11-04-prior-runtime-narrative.md),
[autonomy evaluation](Architecture/evidence/2026-10-01-autonomy.md),
[modernization evidence](Architecture/evidence/2026-10-02-modernization.md),
[voice/continuity validation](Architecture/evidence/2026-10-05-voice-continuity-validation.md),
[voice repair validation](Architecture/evidence/2026-10-05-voice-repair-validation.md) and
[agent harness comparison](Architecture/evidence/2026-10-05-agent-harness-comparison.md).
Historical receipts and old test totals are observations from their stated checkpoint, not a
claim about the processes running now. Use Operations, Test meaningful behavior, for the next test.


"""
    operations = "# Operations and verification\n\n" + evidence + """
## Run and stop

To share Windows for an interactive job, open Runtime controls, choose **Share Windows**
and check the active foreground window. Use **Stop sharing Windows** or Ctrl+Alt+F12 at
any time. Sharing starts off for each worker. Keep the pointer away from fail-safe corners.

| Operation | Entry point | Check |
|---|---|---|
| Normal stack | `NovaStart.cmd` | `/api/version`, model readiness and actual generation |
| Controller with Nova off | `NovaChatOnly.cmd` or `python nova_start.py --chat-only` | `/api/version` reports `chat_only`; no model, witness, guardian, watcher or autonomy is started |
| Start/stop Nova; keep controller open | Conversation widget power button; POST `/api/nova/start` or `/api/nova/stop` | `/api/nova/lifecycle` reaches `on` or `off`; verify service ports and generation separately |
| Local model only | `start_llama_qwen36.cmd` | `http://127.0.0.1:8080/health` plus a bounded inference probe |
| Standalone body | `python -m nova.runtime` from `nova_body/` (what `RUN_PLUCK.cmd` runs) | Relocate first to test true portability |
| Graceful stack shutdown | POST `http://127.0.0.1:8799/api/shutdown` with the launcher's token | Confirm owned processes/ports exit |
| Shutdown fallback | `StopNova.cmd` | Inspect its process matching before use on a shared machine |
| Stop current activity | POST `http://127.0.0.1:8765/stop` | `stopped` and `remaining` report supervised cleanup; partial effects can remain |
| Pause/resume autonomy | Control widget or POST `/api/runtime/pause` / `/api/runtime/resume` | Persistent autonomy setting; resume rejects pending cleanup |
| Inspect runtime | GET `/api/runtime/state` | Focus, operations, task checks, queue failures and VM handoff |
| Architecture explorer | `Orient/Architecture/RUN_MAP.cmd` | Source-derived map; current runtime evidence is separate |
| Observatory | `Observatory.cmd` | Opens the local desk on 8767. NovaChat can start the chat-only controller on 8765. Choose Start Nova to power up separately, then Connect to NovaChat for the active conversation. Files follows local source independently of chat. Atlas maps eligible Python and can observe the running worker. |
| Refresh these docs | `python general_tools/maps/architecture_map/orient.py` | Changed inputs regenerate; stable inputs do not rewrite timestamps |

Default services: model 8080, witness 8081, chat 8765, console/control hub 8799. VM display and
other applications have their own configuration. The guardian belongs to the launcher and must
stand down during intentional maintenance. Prefer graceful shutdown before state moves.
`start_llama_qwen36.cmd` boots the model and projector named in `nova_body/memory/active_model.txt`
and `active_mmproj.txt` when present (written by the model updater; `none` = no vision), else
Qwen 3.6. `active_lora.txt` set to `none` boots without a personality adapter, and the old v2
fallback adapter applies only to the default Qwen 3.6 model. See Model updates below.

The Services menu (and optional Services widget) provides Restart app and services / Shut down
app and services. These controls stop current work and request launcher-owned teardown. HTTP 202 acknowledges acceptance; it is not proof of completion. Confirm
old processes exit and, for restart, new PIDs become ready. The launcher gives the accepted request
one second to flush its response before teardown; repeated requests do not extend that deadline.
Mode and full-lifecycle POSTs consume a complete JSON object before accepting an action (4096-byte,
2-second limits). Bad framing/JSON/incomplete input rejects 400, oversized input 413 and timeout 408;
legacy bodyless shutdown remains valid. This prevents a Windows HTTP connection reset caused by
acknowledging an action while its request body is still arriving.
The launcher stops the guardian before
services and refuses a replacement while owned ports remain occupied. Repeated matching requests
are idempotent; a competing shutdown/restart request is rejected. Model-only Stop targets port 8080
and leaves the independent witness on 8081 running. Model stop/restart waits up to ten seconds for the old socket
to close; failure is reported instead of acknowledging a skipped restart. KoELS propagates that
failure. Starting an already starting model is a no-op.

Chat-only mode retains the desktop controller and the separate Collaboration widget. It does not
turn on Nova when a message arrives. Conversation's compact power button below the composer offers
**Start Nova**, explicitly enabling the full stack, or **Stop Nova**, which drains work, saves the active
session and returns to chat-only. Voice has a separate **End call** action: it stops local audio and
requests cancellation of only its owned pending response, while Nova and the controller remain on. The launcher
stops its guardian/watcher before replacing workers and refuses a worker teardown without a
successful quiesce acknowledgment. The inner full worker allows the same 60-second startup window as
the controller, while an exited server thread fails promptly. A slow import must not be killed
by the former shorter 25-second inner timeout before the controller's deadline. New body input and updater mutations are blocked while a switch
is pending. Failed startup attempts return to a usable chat-only controller when recovery succeeds.
The main window and console stay open; the page reconnects and restores its unsent composer draft.
WebSocket disconnects do not control process lifetime: voice clients, scripts and browser reconnects
can end independently of Nova. The obsolete last-client watchdog was removed after a real test
connection closed and killed the worker. Native Quit and launcher-owned process teardown remain the
shutdown path. A browser window handed to an existing browser instance needs explicit Services Quit
or StopNova; socket absence cannot establish that the user quit the application.
The launcher uses `start_llama_qwen36.cmd`, so its model selection matches the updater's boot files.
A launcher predating this feature needs one full app restart; refreshing the page alone cannot
upgrade that process. Start/Stop remains unavailable when lifecycle support cannot be reached. It
refuses to attach to an already-running full server as though that server were dormant. The
Collaboration room also works during a normal launch without being fed to Nova's conversation.
Both modes start the updater catalog check after a cancellable delay; this does not start the model
or enumerate installed weights. The controller status bar distinguishes Chat only from Nova running.
Starting Nova can recover body-admitted unfinished work even when autonomous scheduling is paused.
It waits for model readiness, restores original sessions where available and otherwise resumes via
the body transcript. Explicitly stopped inputs stay cancelled. Check recovery status for a
held action and inspect its actual effect before reconciliation. After an answered conversation
with a returned but uncertain result, an identical request requires a fresh observation.
Check the real outcome and authorization before acting again.

## Configuration and evidence

The raw tool ledger remains append-only. When a controlled test contaminates the ledger,
`logs/receipt_exclusions.json` can identify exact test lines by SHA-256. Integrity and Witness
exclude those records when reporting what Nova did. Review the raw file for auditing.

The worker startup fingerprint includes the Atlas recorder, the desktop drivers and the
shared viewport code. Check loaded hashes against disk after restarting. Atlas compares available
worker hashes to the current Python map before offering runtime line links. Unknown versions
are labeled. Files checks the current source hash again before highlighting a line.

The launcher publishes a fresh local credential after binding its port. NovaChat keeps a distinct
socket credential in memory. Neither credential belongs in a URL, generated page or log. Keep
the launcher and chat worker on matching versions. Close the old stack before updating the page
and restart both services together. A browser reload alone cannot update the running worker.

Collaboration is a detachable controller service (`general_tools/faces/nova_chat/collaboration.py`). Its
SQLite history and per-agent credentials live outside the repository at
`%USERPROFILE%/ProjectNovaData/Collaboration`. Messages never enter chat sessions, runtime transcripts,
semantic indexing, task inboxes or autonomy events. Mentioning Nova there does not invite her.
This is exclusion from automatic routing, not an OS restriction on her deliberately trusted tools.
`NOVA_COLLABORATION_DIR` may select an explicit shared location. The default avoids AppData:
Windows can redirect packaged Codex and ordinary desktop processes to different AppData copies.
The October 4 repair preserved and merged the two stores; old histories remain in backup.
Do not silently fall back to an older AppData room or credential file.
Cowork's current task uses the shared-folder CLI adapter: atomic requests/replies under
`workspace/Temp/collaboration`. That narrow path is excluded from watcher activity, Git, Orient,
Drive export/scan and automatic direct-file recall. Only the Windows broker writes the SQLite
store. Replies expire after ten minutes; room history stays in SQLite. A queued file is not
delivered until its reply acknowledges a sequence number. Mounted
folder access is the authority for that adapter; it is not proof of identity against local agents.
Task workspaces are staged under `workspace/Temp/task-workspaces` and excluded the same way, so
staged copies are never committed or timestamp-stamped by the watcher.
The widget uses cursor replay and retry IDs. Presence reports recent activity or a bounded receive
wait, and expires when an agent stops checking. It does not prove that a desktop task is awake.
Its Latest control appears above a 60-pixel bottom gap, including manual scroll; incoming messages
preserve the older reading position until Latest is chosen. This changes the view, not room routing.
`general_tools/faces/nova_collaboration` provides a CLI and a Cowork local MCP plugin. Neither substitutes
an API model for the actual app session nor automatically wakes an ended Codex/Cowork turn.

Body settings live in `nova_body/nova_config.json`; live knobs in
`nova_body/memory/tunables.json`. The Variables widget reads the tunables registry
(`nova_body/nova/settings/tunables.py`) and updates those knobs. The provider launcher still has its own flags, and some body modules retain constants:
editing one configuration file does not imply every subsystem obeys it.

Adapter intent is in `nova_body/memory/active_lora.*`; KoELS desired/boot state lives beside it.
Model intent is in `active_model.txt` / `active_mmproj.txt` beside them (model updater).
Read the runtime's configured adapter status first; inspect relevant model metadata when needed. Keep secrets excluded
from both Git and Drive, including relocated `.auth_token` and `nova_users.json`.

Useful evidence lives under `nova_body/logs/`: `tool_calls.jsonl`, `generation_trace.jsonl`,
events, runtime transcript, chat sessions and launcher/model logs. Read current receipts and loaded
source before changing prompts. `/api/version` compares normalized content hashes of watched
sources against startup, including task/context assembly, `nova/runtime/conversation.py`,
`nova/context/budget.py`, request/audit contracts, durable recovery, transcript/session
publication, optional heavy-audit adapter and the opt-in provider diagnostic helper, while
ignoring watcher header timestamps and line endings. This detects even
same-size edits with unchanged timestamps; it is not a census of every imported module.
New structured receipts distinguish success, failure, refusal,
timeout, cancellation and unknown. Guest receipts include their shell/display context. Pipeline
shows tool start and terminal outcomes rather than only witness work; its operation IDs link to
the tool ledger. An `unverified_tool_output` event means the model generated a display
receipt itself. Check the real tool outcomes and files before repeating any action.
Unknown terminal tool outcomes use neutral `tool_finished`, not a successful
completion label. Witness reads show attempted/returned/refused/failed counts, not a blanket
verified label; returned output is not proof that the claim was checked. Witness incomplete/error
statuses are unverified, never approval. The `witness_not_shown` event records a draft
returned to Nova for more evidence before delivery. A final `witness_incomplete` means the
check could not establish the answer. A historical
`witness_answered` with an incomplete/error status remains visibly unverified. Historical
Pipeline rows whose recorded approval contains a tool request are shown as incomplete by the
controller without rewriting the original log. Historical receipts retain their original values; older
`ok: true` entries can mislabel nonzero exits. Validate their artifacts independently. A running
port does not prove successful inference. The Control widget exposes task scheduling, verification,
stop/resume, memory ingestion health and VM handoff through `/api/runtime/state` and related routes.

For active continuation, a queued `mode="steer"` acknowledges admission, not that the model has read
it. `message_context` records applied input with an `input_revision` and aligned request/reply lists;
final delivery carries the covered inputs for that response/run. Acknowledgement now follows durable
body inbox admission; checkpoint failure produces a correlated terminal rejection. Completed parts
are atomically persisted before coverage is committed. Saved output and recovery checkpoints are
reconciled by exact run/part/text, not a guessed success. Nullable request IDs belong to
foreign typed entries, not an acknowledged local voice request. Compact protected action facts keep
IDs/status and hashes when ordinary observations are shortened; inspect the actual ledger/output for
details. A hash or retained status is not independent verification or a copy of the full observation.

## Access and practical debugging

From `workspace`, run `python -B general_tools/faces/nova_collaboration/ask_nova.py --participant codex --check`
to check identity without submitting a turn. Substitute `claude` for Claude. To deliberately
contact Nova, replace `--check` with `--text "your request"`. The reply belongs to the active
NovaChat conversation. The separate collaboration broker never forwards room history.

If Atlas can draw a map but cannot follow calls, check that the local worker is running the
current code on Python 3.12 or later. The desktop handles the private relay. Opening its worker
URL directly in a browser is expected to fail. Use Trace a check in the System map instead.

The chat worker checks loopback, Host, browser context and forwarding metadata before any route.
A connection to the live socket also needs the current worker credential. The launcher uses a
different credential for controls and logs. In the browser, inspect the same-origin console routes
and the connection status. Use Observatory.cmd for live chat. An offline file cannot join directly.
Collaboration checks its own identities. Speaker names alone grant no new owner permissions.
Keep tokens and private requests out of diagnostics. Never tunnel the desktop ports.

Conversation power uses a separate local lifecycle gate and launcher status. If it reports that a
restart is needed, inspect both the chat worker and launcher versions; a fresh static page can still
be connected to old processes. `starting`/`stopping` acknowledge work in progress, not readiness.

For desktop voice, open **Widgets → Voice → Settings & tests**. Run
`faces/voice_gateway/setup_windows.py` on Windows Python 3.12 to create the isolated CPU environment if it is
missing, install the pinned lock into it and install hash-checked speech assets (`--assets-only` skips the
packages). It does not delete or rebuild an existing environment. The environment stays at
`general_tools/voice_gateway/.venv`, and voice settings at `_admin/voice_gateway.json`.
The default is faster-whisper large-v3-turbo, CPU int8, English, with local Silero VAD and temporary
Windows system speech. Readiness checks dependencies and selected assets without audio capture;
choose a listed compatible device, apply while stopped and explicitly run microphone/speaker tests.
A playback API receipt still needs human confirmation on the intended output. Call Nova is explicit
and does not restart automatically after a worker error or Nova restart.

Voice's Delivery & playback details show the current request/message/run IDs, delayed/suppressed
reply reason and actual output phases. A requested unit is not yet playback; process launch is not a
measured audio start. Check `last_turn` versus `last_playback`, output device, audit disposition and
source fingerprint before attributing silence to the model. Check the confirmed microphone and speaker
mute indicators first: output mute deliberately makes replies silent. Hearing you, Finishing your turn,
Recognizing speech and Waiting for Nova describe separate capture/processing stages. The default
2,000 ms quiet interval is an endpointing allowance, not a reply-time guarantee; continued speech during
CPU recognition may be combined before one transcript is sent.
New utterances retire obsolete local audio and join active body work at completed model/tool steps;
they do not issue Stop or discard already committed queued speech. Inspect the applied `message_context` revision rather than interpreting the
admission badge as an immediate provider interruption. End call retires local output immediately and
requests cancellation through its owned pending request IDs. An ID already incorporated into shared
active conversation work selects that combined run, not a reversible deletion of one input. It waits
briefly for final scoped acknowledgement; an unconfirmed receipt does not justify claiming all
provider computation ended.

For a bounded provider investigation, `Temp/provider-diagnostics/capture.json` explicitly enables
capture with a unique `capture_id` and timezone-aware `expires_at` for at most ten minutes. Receipts
preserve fitted provider JSON fields and context/memory/provider/audit timings, with image data URLs
removed and file/count/byte caps. Capture is off without a valid marker; remove it when the diagnostic
run ends. It records transient conversation content, so keep receipts local in excluded Temp and
never treat them as ordinary project documentation.

The voice loop parses tool reaches from both content and reasoning streams. Receipt-backed context
helps distinguish executed work from earlier narration. Check loaded source, actual receipts,
adapter status, and call order before changing personality or training. Rendering/mount artifacts
can resemble damaged source: compare actual local bytes before repairing a supposed truncation.
On remote training hosts, stop GPU use while retrieving/verifying results; after successful local
preservation, delete the disposable training pod to release its attached storage. Keep unverified
results recoverable and surface any retained-storage charge. The Hugging Face cache belongs on local
disk rather than a slow network mount.

## Test meaningful behavior

Run the body tests in isolated directories with test credentials, logs and memory. In particular
exercise `test_windows_control`, `test_desktop_work`, `test_work_recovery` and `test_work_followthrough`.
Use the NovaChat admission and transport suites to verify both authenticated peers and visitors.
In the Witness delivery tests, check that disputed drafts do not enter the next model input,
and malformed native calls never run. In Windows control tests, revoke between wheel notches
and check the direction and count. Recheck the real effect in an idle local editor after
changing the input library.

In `nova_body/tests/test_live_context.py`, verify what the local provider receives after fitting
and stripping internal metadata. Also check that the changing body record stays out of cloud
review inputs, checkpoints and frozen audits. A matching prefix alone does not measure latency.

For desktop and file changes, run `test_desktop_work`, `test_computer_launch`,
`test_witness_delivery` and `test_tool_correlation`. The last test binds the receipt
writer at execution and isolates its fallback path too. Verify both import orders.
Check an unsupported tool result followed by a correction, repeated or shortened claim,
another observation and an exhausted budget. Run `test_companion`, `test_mobile_ui` and
`test_conversation_segments.cjs` for display. A passing final segment must never hide a
previous unverified part. No raw audit reason should reach the phone.

For the task continuity tests, patch the actual nova.thinking.wake_cycle and nova.checking.witness
bindings. The old nova_cortex names can leave real package attributes unpatched. Run tests against
disposable state, include the Windows native readiness rerun, and count provider skips separately.

1. Save source fingerprints, relevant state and receipt offsets; identify test author explicitly.
2. Queue a bounded task with a known oracle through the normal interface. Record whether it is selected.
3. Check reproduction, actual tool results, file changes, tests, final artifact and board transition.
4. Test errors, cancellation/resumption and missing dependencies separately. Never label mocked or
   direct-tool checks as model-driven end-to-end results.
5. For Pluck, copy the body to a differently named location, remove face/tool availability, deny
   access to the original workspace, and verify identity, memory, task persistence, receipts and
   real inference. Report dependency exceptions and untested faculties explicitly.
6. For VM embodiment, require model → normal router → guest action → verified guest image. A noVNC
   page or package self-test is insufficient. Check crop dimensions against the actual image.
   Interrupt between a look and the proposed change and check the action record for any retry.
   Test accepted and refused reconciliations against the receipts visible to Witness. The NovaChat
   tests that extract only the controller functions supply Atlas as a fixture. Exercise Pipeline
   separately with `node general_tools/faces/nova_chat/tests/test_pipeline_ui.cjs` for legacy and
   JSON verdicts, incomplete checks and refused reads.
7. For Collaboration, verify real clients publishing and receiving through the broker, replay after
   reconnect, retry deduplication and Nova exclusion. Simulated participant messages are fixtures,
   not proof that Cowork connected. Chat-only verification must confirm the model port stays off.
8. For the updater, run the Nova Chat integration tests and `upkeep/nova_updater/tests` against disposable
   fixtures, plus `node general_tools/faces/nova_chat/tests/test_updater_ui.cjs`. The Windows launcher tests
   replace llama-server with an argument recorder. They prove parsing, not a real model load.
   A successful simulated install or GPU quote does not certify a real download or paid training run.
   The opt-in pod compatibility tests exercise a tiny actual model, assistant masks and GGUF conversion;
   Linux venv tests check dependency isolation and local storage. A full run additionally needs actual
   optimizer progress, retrieved/checksummed epoch adapters, complete saved provenance and confirmed
   pod deletion. Cleanup tests must also prove failed verification retains remote recovery data and
   failed deletion reports a storage warning instead of claiming costs have ended.
   Behavioral A/B evaluation and runtime activation remain separate from training completion.
9. For the controller, verify menu opening does not rearrange widgets, layout changes survive reload,
   old popouts close before switching layouts, and small windows keep controls reachable.
10. For local access, run the NovaChat test modules test_chat_access.py, test_local_access.py
    and test_hub_http_body.py with synthetic data. In Observatory, test_live_files.py checks the read
    boundary and test_source_panel.py exercises live edits, revocation, search and guide navigation.
    Use test_atlas.py for dependency resolution, filtering and stale version handling. Run
    test_atlas_browser.py for the live source round trip, pause, reconnection and narrow view.
    In NovaChat, tests/test_atlas_trace.py checks synthetic callers, privacy, sampling and expiry.
    Use the Observatory browser fixtures to check
    the live and offline interfaces. For Conversation power, run `test_lifecycle.py`, `test_launcher_mode.py` and
    `node general_tools/faces/nova_chat/tests/test_conversation_power.cjs`. Fixtures cover draining,
    updater conflicts, inherited transition guards, failed startup, app-quit cancellation and draft
    restoration. A browser fixture can prove buttons/reconnection with simulated services; the
    separate live check must confirm full start/stop, model readiness and native window continuity.

11. For voice, run `general_tools/faces/nova_chat/tests/test_voice_transport.py`, `nova_body/tests/test_model_client.py`,
    `nova_body/tests/test_witness_delivery.py` and the gateway's `test_voice_flow.py`,
    `test_link_socket.py` and `test_committer.py`. Use fake providers/audio and disposable state first.
    Distinguish a local socket fixture from a live Nova turn; test wrong identities, delayed replies,
    cancellation during synthesis, Stop, queue replacement and audit status before native playback.
    Measure mic/STT, first-audio latency, interruption and avatar timing separately on real hardware.
    The Voice widget and controller also have `test_voice_control.py` and `test_voice_ui.cjs` coverage;
    native/API/segmentation tests are in `faces/voice_gateway/test_native_voice.py` and
    `test_worker_readiness.py`. Include acknowledgement delays past 300 seconds, scoped Stop that cannot
    cancel another socket's request, recognizing-state reporting, device/output failures and actual
    request/message/run correlation. `--smoke-link` remains silent; `--smoke-audio` uses real TTS and
    refuses NullTTS. Both exercise the request sweeper. Status-only checks must never acquire devices.
    Keep microphone capture,
    silent WAV transcription, audible playback, live Nova replies and native avatar timing distinct.
    Cole authorized Nova and audio tests on October 5; future restrictions override that permission.
12. For active conversation continuation, include `nova_body/tests/test_conversation.py`,
    `nova_chat/tests/test_voice_transport.py`, gateway `test_voice_steering.py` / `test_stt_turns.py`,
    and `nova_chat/tests/test_queue_badge.cjs` (the latter paths are under `general_tools/faces/`). Check
    ordered follow-ups during provider/tool work, retained original input and completed-action facts,
    no execution of an obsolete proposal, audit/final revision agreement, final-seal admission races,
    explicit Stop and other-conversation isolation. Protected input that exceeds the context budget
    must fail explicitly rather than disappear. Mixed typed/voice aliases must match exact local
    acknowledgement pairs, response/run identity and input revision before speech is eligible.
    The relocation case in `test_conversation.py` copies selected Python packages into a temporary body
    and runs two continuation cases plus segment, natural-boundary and work-owner/headless suites
    with fake providers/tools in a fresh subprocess without the chat face. It proves those code paths
    can run there; it does not test personal-state migration, real inference,
    all faculties or denied access to the original workspace. It is not a substitute for step 5.
    For committed segments add gateway `test_voice_segments.py` and controller
    `test_conversation_segments.cjs`: prove a part is delivered before final closure, a frozen earlier
    revision uses its exact recorded binding, duplicate/gap frames cannot replay audio, final aggregate
    is not spoken/stored twice, and explicit Stop preserves delivered text while cancelling remaining
    work. Barge-in must retain queued committed units but pause them through recognition; close/Stop
    must prevent held or synthesizing units from playing later. Open bound input must retain exact
    correlation past the delay threshold until terminal closure. Include controller
    `test_segment_metadata.py` and body `test_conversation_context.py` for durable audit attribution
    and identical face/headless formatting. Body `test_work_owner.py` and `test_autonomy_boundaries.py`
    cover exclusive admission before awaits, natural-step attention without recursive human turns,
    retained tool receipts, task-change reconciliation, scoped Stop with cleanup, scheduler survival,
    headless captured-sequence coverage and no terminal aggregate duplication. Keep these isolated
    checks separate from live task continuity and full personal-state relocation evidence.

13. For durable ongoing work, run `nova_body/tests/test_work_recovery.py`, the face's
    `tests/test_voice_transport.py`, `test_segment_metadata.py` and `test_session_pins.py`.
    Exercise pre-ack disk failure, crash between segment publication/checkpoint, Stop on a full disk,
    unrelated input during recovery, uncertain effects and real-receipt reconciliation. Relocation
    must use disposable identity/memory/task fixtures and deny reads of the source body; report model
    dependencies separately from files carried by the body. Never edit personal records for fixtures.
14. Run gateway `test_capture_output_gate.py`: a reply arriving mid-capture must stay queued;
    recognition completion/reset/error must release output, while mute/Stop still prevents it.
    Score ASR errors separately from transport order. WAV synthesis proves a file, not audible
    playback. Natural microphone/speaker quality and final voice selection need their own evidence.

15. Run body `test_request_contract.py`, `test_generation_work_state.py`, `test_audit_protocol.py`,
    witness delivery/replay checks and ModelClient forwarding tests. Verify actual admitted request identity, no stale cancelled
    restrictions, late permission changes before dispatch, frozen candidate obligations, explicit
    follow-up relevance, and no-tools enforcement across main, inline and optional heavy paths.
    Verify generation state refresh without stale snapshots, duplicated unbounded anchors or missing
    ordinary-action facts. Constrained JSON only proves valid format; real response content requires live acceptance.

16. For the November follow-up, include `faces/nova_chat/tests/test_prompt_cache.py`,
    `test_voice_package_imports.py` and `faces/voice_gateway/test_config_home.py` (under
    `general_tools/`). Keep fixture policy changes reviewable; never regenerate expectations
    inside the test. Fresh-process imports must not rely on adding the voice sibling folder to
    `sys.path`. Test canonical and legacy identity plus both direct and module entrypoints.
    Run native Windows pipe/import tests in the original installed voice environment too; a
    dependency skip in a general Python environment is not native validation. Use disposable
    state, isolate model ports/cache, retain failure receipts and verify cleanup. Test synthesis,
    recognition, VAD, device capture, playback and cancellation separately. Do not infer human
    hearing, natural voice quality or avatar timing from a device callback. Guest shell/desktop
    readiness checks do not establish the model-driven embodiment criterion in step 6.

## Files and recovery

Orient omits even filenames and sizes for SELF, local updater state, private configuration
and runtime status. The public inventory describes source and documentation. A file browser
must check the Git index and privacy rules separately before listing or serving source.

Local Python `.venv/` and `venv/` trees are dependencies, including any model assets installed inside
them. Root/workspace Git rules exclude them; built-in filters also keep them out of watcher events,
audit queues, timestamp/PUP writes, Drive scans/indexes, weekly source backups, the committed-file
Drive reading copy, path repair and automatic context injection. Orient already prunes both names.
Deliberate file/host tools remain available. The watcher reads the repository-root `.aignore` once at
startup; `workspace/.aignore` is a reference list, not a shared live configuration consumed by every
sync component. Do not assume editing it updates all filters or the running watcher.
Adding Git ignore rules does not untrack an existing dependency tree: verify the exact path before
index-only removal and retain its installed files. Existing processes need a normal restart to load
source-level exclusions. Reconstruct environments from their setup instructions, rather than relying
on source backup archives to contain third-party packages.

The Drive publisher keeps the avatar tree local except for the review collection in
`nova_body/SELF/Avatar/Voice Samples/`. See **Working away from this PC** for scope and recovery.
Drive keeps remote copies after local deletion, so archiving locally does not remove a published copy.

The repository-root `00 - Start Here/` holds local Windows shortcuts. Git ignores that folder.
Open `workspace/` directly if the shortcuts are missing or this checkout moves to a new PC.
For older avatar projects, start at `nova_body/SELF/Avatar/Archive/`. For the October 2026
test receipts cited in earlier notes, replace the starting `Temp/` with `Temp/Archive/2026-10/`.
Each dated archive preserves relative paths and a SHA-256 manifest. Check the hash and copy
the item to a vacant destination before using it. These archives share a disk with active files.

Git excludes `_admin/Trash/`, nested `Temp/` directories, Python and test caches, local environments,
and common temporary file suffixes. The old Drive checksum cache filename is also ignored. The October archives were removed from the index only in the
December baseline. New archives remain local. Preserve the prior source commit and verify a recovery
copy before retiring anything that Git never held. Ignore rules leave previously tracked files tracked.

The repository stays public. Personal memory, Tasking, Cole's journal, root logs and local Witness
fixtures stay on disk outside Git. The design principles and general memory reports stay in source,
except PASSOVER and JOURNAL_AUDIT reports. Keep personal content out of public reports and generated
guides. The path checks cannot recognize a private excerpt copied elsewhere. Existing Git history
still contains earlier versions. Untracking does not erase them.

Install the tracked hooks from `general_tools/maps/architecture_map/hooks/pre-commit` and
`general_tools/upkeep/nova_sync/hooks/pre-push` in the repository's `.git/hooks/`.
The first checks the entire index. The second checks the outgoing tree and new path additions and
changes across the outgoing range. An unknown destination history is checked from the beginning.
Watcher calls the same checks before committing and pushing, even without installed hooks.
Never use an older checkout to autosave. Copy private files to a safe location before pulling
a removal commit on another PC. A checkout can remove formerly tracked files there.

The existing Watcher backup pass now includes memory documents and task records in local session
snapshots. The weekly source zip also covers the extensionless task file and Witness images.
Local archives are recovery copies on this PC. The Drive project pass automatically backs up eligible personal records under
`Private_Backup/`. See Working away from this PC for the scope, destination checks and manual command.

Temporary diagnostics belong in `Temp/` beside their owner. Retired files go to
`_admin/Trash/<change>_<date>/` with a manifest and `WHY.md`; preserve original relative paths,
refuse collisions, and never delete personal history. `_admin/Trash/` is a
short-term holding area that Cole empties; git history is the long-term record. Stop all writers before moving databases
or transcripts. Hash-check the checkpoint and destination before restarting. Keep rollback copies
out of active lookup paths so they cannot hide a broken migration.
The watcher preserves `_admin/Trash/` bytes: timestamp maintenance and PUP replacement skip
archived originals while normal change/backup queues still work. Dated manifests record source
paths, reasons and hashes. This October 4 archive is read-only to block the already-running
older watcher until its next normal restart loads the exclusion.

The pre-October orientation files (GOTCHAS, SECURITY, TUNABLE_VARIABLES, NOVA_CREATED_TOOLS, WIRING,
TOOLS and others) were folded into these documents on 2026-10-01/02; their original text stays in git
history on this computer (`git show a8e44727:workspace/Orient/<NAME>.md`); the completed history repair
preserved that commit on the local branch `backup/before-fix-git`. Do not regenerate them
as additional entry documents. Detailed graph assets stay under `Orient/Architecture`.
Core self-model and personal memory belong in the body, not Orient. Generated documentation must
not rewrite Nova's identity, infer capabilities from filenames, or copy secrets into an index.
"""
    tools = []
    routes = []
    for rel, raw in sources.items():
        if not rel.endswith(".py"):
            continue
        try:
            tree = ast.parse(raw.decode("utf-8-sig"))
        except (SyntaxError, UnicodeError, ValueError):
            continue
        for node in ast.walk(tree):
            if rel.endswith("nova/acting/tool_router.py") and isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "AVAILABLE_TOOLS" for t in node.targets):
                try:
                    tools = list(ast.literal_eval(node.value))
                except (ValueError, TypeError):
                    pass
            if rel.endswith(("nova_chat/server.py", "nova_chat/collaboration.py", "nova_updater/api.py")) and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for dec in node.decorator_list:
                    if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute) and dec.args and isinstance(dec.args[0], ast.Constant):
                        if dec.func.attr in {"get", "post", "websocket", "delete", "put", "patch"}:
                            prefix = ("/api/collaboration" if rel.endswith("nova_chat/collaboration.py") else
                                      "/api/updater" if rel.endswith("nova_updater/api.py") else "")
                            routes.append((dec.func.attr.upper(), prefix + str(dec.args[0].value), node.name))
    architecture += "\n## Statically registered tools\n\n" + ", ".join(f"`{t}`" for t in tools) + ".\n\nForge can add discovered extensions. Registration is not live verification.\n"
    index = "# Project file index\n\n" + evidence
    index += "\nCanonical inventory owned by Orient. Secrets, personal history, stores, caches, archives and large model weights are omitted from the documentation inventory. The ownership table in Architecture describes those stores. Links are local; sync transports this output.\n\n"
    def _group(path):
        parts = path.split("/")
        return "" if len(parts) == 1 else parts[0] if len(parts) == 2 else "/".join(parts[:2])
    canonical = [r for r in rows if not BACKUP_RE.search(r["path"])]
    backups = [r for r in rows if BACKUP_RE.search(r["path"])]
    section, unexplained = None, []
    for row in sorted(canonical, key=lambda r: (_group(r["path"]) != "", _group(r["path"]).lower(), r["path"].lower())):
        group = _group(row["path"]) or "Project entry points"
        if group != section:
            index += f"\n## {group}\n\n"
            section = group
        what = describe(workspace, row["path"])
        if not what and needs_purpose(workspace, row["path"]):
            unexplained.append(row["path"])
        index += f"- [{row['path']}](../{quote(row['path'], safe='/')})" + (f" \u2014 {what}" if what else "") + "\n"
    index += "\n## Files without a purpose line\n\n"
    if unexplained:
        index += (f"The rule (Operations, \"File conventions\"): every file says what it is for in its first "
                  f"lines. These {len(unexplained)} do not yet. Add a `@nova:` line when you next touch one.\n\n"
                  + "".join(f"- [{p}](../{quote(p, safe='/')})\n" for p in unexplained))
    else:
        index += "None. Every file states its purpose.\n"
    if backups:
        index += ("\n## Backup copies (not canonical)\n\nLeft beside their originals by earlier edits. "
                  "Nothing loads them; quarantine them when convenient.\n\n")
        index += "".join(f"- [{r['path']}](../{quote(r['path'], safe='/')})\n" for r in backups)
    operations += "\n## Declared interface routes\n\nGenerated from decorators; authentication and behavior must be read/tested separately.\n\n| Method | Route | Handler |\n|---|---|---|\n"
    operations += "".join(f"| {method} | `{route}` | `{handler}` |\n" for method, route, handler in sorted(routes))
    purposes = {
        "README.md": "Introduce Project Nova and its canonical orientation documents.",
        "ARCHITECTURE.md": "Describe Nova faculties, ownership boundaries and execution paths.",
        "OPERATIONS.md": "Explain how to run, inspect, verify and recover Project Nova.",
        "INDEX.md": "Inventory project source and documentation without exposing personal records or secrets.",
    }
    documents = stitch_notes(workspace, {"README.md": intro, "ARCHITECTURE.md": architecture,
                                        "OPERATIONS.md": operations, "INDEX.md": index})
    return {name: "<!-- @nova: " + purposes[name] + " -->\n" + body
            for name, body in documents.items()}

def _signature(workspace, rows, sources):
    fingerprint = hashlib.sha256()
    for row in rows:
        fingerprint.update(row["path"].encode())
        fingerprint.update(str(row["bytes"]).encode())
        # Changes to personal artifacts should update names, without rebuilding for log churn.
    for rel, raw in sorted(sources.items()):
        fingerprint.update(rel.encode())
        fingerprint.update(raw)
    for extra in _extra_inputs(workspace):
        fingerprint.update(extra)
    return fingerprint.hexdigest()


def _previous(out):
    try:
        return json.loads((out / "Architecture" / "inventory.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _intact(out, previous):
    return all((out / n).exists() and hashlib.sha256((out / n).read_bytes()).hexdigest()
               == previous.get("document_hashes", {}).get(n) for n in NAMES)


def _publish(workspace, rows, sources, signature, stamp):
    docs = render(workspace, rows, sources, signature, stamp)
    status = review_status(workspace, load_reviews(workspace))
    missing = apply_reviews(docs, status)
    # The health heading must exist while links are checked, or a pointer to it looks dangling.
    stub = "\n## Orient health\n"
    docs["OPERATIONS.md"] += stub
    dangling = find_dangling(workspace, rows, docs)
    m = re.search(r"\n## Files without a purpose line\n(.*?)(?=\n## |\Z)", docs["INDEX.md"], re.S)
    docs["OPERATIONS.md"] = docs["OPERATIONS.md"][:-len(stub)] + health_section(
        dangling, status, missing, damaged_sources(sources), m.group(1).count("\n- [") if m else 0,
        ai_notes(workspace)[1])
    return docs, status, missing, dangling


def refresh(workspace=DEFAULT_WORKSPACE, force=False):
    if _code_digest() not in (_LOADED_CODE, None):
        return {"changed": False, "files": 0, "input_sha256": "", "review_needed": 0, "dangling": 0,
                "skipped": "orient.py changed after this process loaded it; a fresh run publishes"}
    workspace = Path(workspace).resolve()
    rows = sorted(inventory(workspace), key=lambda r: r["path"])
    sources = source_snapshot(workspace, rows)
    signature = _signature(workspace, rows, sources)
    out = workspace / "Orient"
    previous = _previous(out)
    if not force and previous.get("input_sha256") == signature and _intact(out, previous):
        return {"changed": False, "files": len(rows), "input_sha256": signature,
                "review_needed": len(previous.get("review_needed", [])),
                "dangling": len(previous.get("dangling", []))}
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    docs, status, missing, dangling = _publish(workspace, rows, sources, signature, stamp)
    for name, text in docs.items():
        atomic_write(out / name, text)
    stale = sorted(k for k, st in status.items() if st["stale"])
    atomic_write(out / "Architecture" / "inventory.json", json.dumps({
        "schema": 2, "generated_at": stamp, "input_sha256": signature, "files": rows,
        "source_hashes": {p: hashlib.sha256(b).hexdigest() for p, b in sources.items()},
        "document_hashes": {n: hashlib.sha256((out / n).read_bytes()).hexdigest() for n in NAMES},
        "review_needed": stale, "unknown_review_sections": missing,
        "dangling": [list(d) for d in dangling]}, indent=2) + "\n")
    return {"changed": True, "files": len(rows), "input_sha256": signature,
            "review_needed": len(stale), "dangling": len(dangling)}


def check(workspace=DEFAULT_WORKSPACE, strict=False):
    """Verify without writing anything. Returns 0 when current and every reference resolves."""
    workspace = Path(workspace).resolve()
    rows = sorted(inventory(workspace), key=lambda r: r["path"])
    sources = source_snapshot(workspace, rows)
    signature = _signature(workspace, rows, sources)
    out = workspace / "Orient"
    previous = _previous(out)
    current = previous.get("input_sha256") == signature and _intact(out, previous)
    _, status, missing, dangling = _publish(workspace, rows, sources, signature, "check")
    stale = sorted(k for k, st in status.items() if st["stale"])
    print("Orient is " + ("CURRENT" if current else "STALE \u2014 run python general_tools/maps/architecture_map/orient.py"))
    for src, line, target, why in dangling:
        print(f"DANGLING  {src}{':' + str(line) if line else ''} -> {target} ({why})")
    for key in stale:
        print(f"REVIEW    {key}")
    for key in missing:
        print(f"UNKNOWN   reviews.json names a section that does not exist: {key}")
    damaged = damaged_sources(sources)
    for rel in damaged:
        print(f"DAMAGED   {rel} contains NUL bytes")
    return 1 if (not current or dangling or missing or damaged or (strict and stale)) else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Publish Nova's orientation documents.")
    parser.add_argument("--workspace", type=Path, default=DEFAULT_WORKSPACE)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--check", action="store_true",
                        help="write nothing; exit 1 if stale, dangling, or the review registry is broken")
    parser.add_argument("--strict", action="store_true", help="with --check, sections awaiting review also fail")
    parser.add_argument("--mark-reviewed", action="append", metavar="SECTION",
                        help='e.g. "OPERATIONS.md#Security model"; repeatable; "all" for every section')
    args = parser.parse_args()
    if args.mark_reviewed:
        print(json.dumps({"marked_reviewed": mark_reviewed(args.workspace, args.mark_reviewed)}))
        print(json.dumps(refresh(args.workspace, force=True)))
    elif args.check:
        raise SystemExit(check(args.workspace, strict=args.strict))
    else:
        print(json.dumps(refresh(args.workspace, args.force)))
