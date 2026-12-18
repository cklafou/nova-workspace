# @nova: Call-ORDER generator — traces execution paths from entry points and renders them as a
# Last updated: 2026-10-06 03:19:20
#        visual document (Calls_Order.md). Sibling to calls.py: that one maps who IMPORTS whom
#        (static structure); this one maps who CALLS whom, in what ORDER (runtime behaviour).
"""
general_tools/maps/calls_order.py -- Nova Call-ORDER Chart Generator
===============================================================
Generates: general_tools/Calls_Order.md — a visual document (Mermaid flowcharts + numbered
sequences) showing, for each entry point, what calls what and in what order.

WHY THIS EXISTS (2026-07-14)
────────────────────────────
calls.py answers "what does this file import?". Useful, but it cannot answer the question that
actually costs us days:

    "When Nova runs a tool, what ACTUALLY happens, in what order, and where does it live?"

On 2026-07-14 her tool receipts stopped appearing. I could see tool calls executing in the UI and
no receipts on disk, and I had no way to know whether execute_tool was even on the live path —
so I reasoned about it, and reasoned wrong, twice, in opposite directions. A day went to that.
You cannot trace a call graph by thinking hard about it. You read it, or you guess.

So: read it. This walks the AST, builds function-level call edges IN SOURCE ORDER, and traces
outward from real entry points. It is derived from the code, never from anyone's memory of it.

IT ALSO MARKS BODY vs FACE.
Cole's pluck test: anything affecting Nova's problem-solving or thinking is a body part
(nova_body/), not a general tool. The chart colours every node by where it lives, so an edge that
crosses from her BODY into the FACE is visible on sight. That is how you catch a conscience
quietly being built in a chat server — which is exactly what happened, and it took a human noticing
rather than a tool showing it.

Usage (from workspace root):
    python general_tools/maps/calls_order.py           # write Calls_Order.md
    python general_tools/maps/calls_order.py --dry     # print, don't write
"""
_NOVA_WORKSPACE_ROOT = next((_p for _p in __import__("pathlib").Path(__file__).resolve().parents if (_p / "nova_body" / "nova_paths.py").is_file()), __import__("pathlib").Path(__file__).resolve().parents[2])

import ast
import tempfile
import os
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

def _atomic_document(path: Path, content: str):
    """Publish a complete generated document before the sync watcher sees it."""
    content = "<!-- @nova: Generated source-level call reference; not proof of live execution. -->\n" + content
    fd, temporary = tempfile.mkstemp(prefix="." + path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(content)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


_THIS = Path(__file__).resolve()
GENERAL_TOOLS = (_NOVA_WORKSPACE_ROOT / 'general_tools')
WORKSPACE = GENERAL_TOOLS.parent
# The TOOL lives in general_tools/. The DOCUMENT it produces is something a person (or Claude)
# reads to orient themselves, so it belongs in Orient/ with the other reference material.
OUT = WORKSPACE / "Orient" / "Architecture" / "Calls_Order.md"
DRY = "--dry" in sys.argv

# The paths worth tracing. Each is (title, module_hint, function) — the real doors into Nova.
#
# 2026-07-20: the first two moved. Her voice and her hands used to live under
# general_tools/nova_chat/, which meant deleting the chat server deleted her ability to speak
# and to reach — she failed the pluck test at the two places it matters most. They now live in
# nova_body/nova_voice/. Caught by audit_queue.reconcile(), which noticed this file was still
# pointing at the old locations after the move.
ENTRY_POINTS = [
    ("Cole sends a message → Nova answers (the tool loop)",
     "nova_body/nova/thinking/reply_loop.py", "run_nova_response"),
    ("A tool actually executes (the receipt path)",
     "nova_body/nova/acting/tool_router.py", "execute_tool"),
    ("Nova wakes on her own (autonomy: reflect → decide → act)",
     "nova_body/nova/runtime/runtime.py", "run_autonomy"),
    ("Her witness (the present-tense audit — 2026-07-21 consolidation)",
     "nova_body/nova/checking/witness.py", "build_witness"),
]

SCAN_DIRS = [WORKSPACE / "nova_body", WORKSPACE / "general_tools"]
SKIP_PARTS = {"__pycache__", ".git", "node_modules", "build", "models", "llama",
              "SELF", "Nova_Created", "memory", "logs", "Tasking", "KoELS", "nova_memory_db"}


def _is_body(rel: str) -> bool:
    """Her body = her. Everything else is scaffolding she could survive losing."""
    return rel.startswith("nova_body/")


def _py_files():
    for root in SCAN_DIRS:
        if not root.exists():
            continue
        for current, dirs, files in os.walk(root, followlinks=False):
            dirs[:] = [name for name in dirs if name not in SKIP_PARTS
                       and not (Path(current) / name).is_symlink()]
            for name in files:
                if name.endswith('.py'):
                    yield Path(current) / name


def _called_names(node: ast.AST) -> list:
    """Every function name this node calls, IN SOURCE ORDER. Order is the whole point — a call
    graph that loses ordering cannot tell you that the receipt is written AFTER the tool runs."""
    out = []
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            f = n.func
            if isinstance(f, ast.Name):
                out.append(f.id)
            elif isinstance(f, ast.Attribute):
                out.append(f.attr)
    return out


def build_graph():
    """{funcname: {'rel': path, 'calls': [...]}} plus the set of AMBIGUOUS names.

    ── A CHART THAT LIES IS WORSE THAN NO CHART (2026-07-14) ────────────────────────────────
    First version keyed purely on function NAME. So a call to `.write(...)` — a str, a file, a
    logger, anything — resolved to whichever file happened to define a function called `write`
    first. The pluck-test audit then confidently reported that her journal "calls into the chat
    server", which is nonsense. It produced eight findings and six were fiction.

    That is precisely the failure I spent today catching in Nova: a plausible-looking answer,
    generated rather than observed. A tool built to establish ground truth is the LAST place that
    is acceptable. So: if a name is defined in more than one place, we cannot resolve the call
    from the AST alone — and we say so, rather than picking one and sounding certain.
    """
    defs = defaultdict(list)   # name -> [(rel, calls)]
    unparsed = []
    for p in _py_files():
        rel = p.relative_to(WORKSPACE).as_posix()
        try:
            tree = ast.parse(p.read_text(encoding="utf-8", errors="replace").replace("\x00", ""))
        except SyntaxError as e:
            # FAIL LOUD. A tracing tool that SILENTLY omits a file it couldn't parse is worse than
            # no tool at all: it will calmly report "entry point not found" for the very function
            # you are trying to trace, and you will go looking for a bug in the wrong place.
            # (It did exactly that to me with tool_router.py — the single most important file for
            # tool tracing — and told me the entry point had "moved or been renamed". It hadn't.)
            unparsed.append(f"{rel}:{e.lineno} {e.msg}")
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                defs[node.name].append((rel, _called_names(node)))

    if unparsed:
        print("\n*** WARNING — these files could NOT be parsed and are MISSING from the chart: ***")
        for u in unparsed:
            print(f"      {u}")
        print("    Any call path through them is invisible. Fix them, or do not trust this chart.\n")

    graph, ambiguous = {}, set()
    for name, entries in defs.items():
        if len(entries) > 1:
            ambiguous.add(name)          # cannot resolve honestly → refuse to guess
            continue
        rel, calls = entries[0]
        graph[name] = {"rel": rel, "calls": calls}
    return graph, ambiguous


def trace(graph, entry, max_depth=4):
    """Walk outward from `entry`, keeping only edges to functions we actually have source for.
    Returns ordered edges [(depth, caller, callee)] with cycles cut."""
    edges, seen = [], set()

    def walk(fn, depth):
        if depth > max_depth or fn in seen:
            return
        seen.add(fn)
        for callee in graph.get(fn, {}).get("calls", []):
            if callee in graph and callee != fn:
                edges.append((depth, fn, callee))
                walk(callee, depth + 1)

    walk(entry, 0)
    return edges


def _node_id(name: str) -> str:
    return "n_" + "".join(c if c.isalnum() else "_" for c in name)


def mermaid(graph, entry, edges) -> str:
    """Flowchart, colour-coded by BODY vs FACE so a body→face dependency is visible on sight."""
    lines = ["```mermaid", "flowchart TD"]
    nodes = {entry} | {c for _, c, _ in edges} | {c for _, _, c in edges}
    for n in sorted(nodes):
        rel = graph.get(n, {}).get("rel", "?")
        where = "BODY" if _is_body(rel) else "face"
        lines.append(f'    {_node_id(n)}["{n}<br/><small>{where} · {rel.split("/")[-1]}</small>"]')
    for _, a, b in dict.fromkeys(((d, a, b) for d, a, b in edges)):
        lines.append(f"    {_node_id(a)} --> {_node_id(b)}")
    # colours: her body is hers; the face is a window
    for n in sorted(nodes):
        rel = graph.get(n, {}).get("rel", "?")
        cls = "body" if _is_body(rel) else "face"
        lines.append(f"    class {_node_id(n)} {cls};")
    lines += [
        "    classDef body fill:#1f6f43,stroke:#7ee2b8,color:#eafff5;",
        "    classDef face fill:#3a3f5c,stroke:#8fa2ff,color:#eef1ff;",
        "```",
    ]
    return "\n".join(lines)


def ordered_list(graph, edges) -> str:
    """The numbered sequence. This is the bit you read at 3am when a receipt is missing."""
    out = []
    for i, (depth, a, b) in enumerate(edges, 1):
        rel = graph.get(b, {}).get("rel", "?")
        tag = "**BODY**" if _is_body(rel) else "face"
        out.append(f"{i:>3}. {'  ' * depth}`{a}` → `{b}`  · {tag} · `{rel}`")
    return "\n".join(out) or "_no traced edges_"


def main():
    graph, ambiguous = build_graph()
    doc = [
        "# Calls_Order.md — what calls what, and in what ORDER",
        "_Auto-generated by `general_tools/maps/calls_order.py`. Do not hand-edit._",
        f"_Last updated: {datetime.now():%Y-%m-%d %H:%M:%S}_",
        "",
        "`calls.md` answers *what does this file import?*. This answers the question that actually",
        "costs days: **when Nova runs a tool, what happens, in what order, and where does it live?**",
        "",
        "Nodes are coloured by where they live:",
        "",
        "- **BODY** (`nova_body/`) — this is *her*. Faculties: reaching, remembering, deciding, checking.",
        "- **face** (`general_tools/`) — scaffolding. A window someone looks through. She survives losing it.",
        "",
        "**An edge from BODY into face is a pluck-test failure** — it means part of her thinking is",
        "living outside her. On 2026-07-14 her entire integrity faculty was doing exactly that, and it",
        "took a human noticing rather than a tool showing it. Now the chart shows it.",
        "",
        "---",
        "",
    ]
    for title, hint, fn in ENTRY_POINTS:
        doc.append(f"## {title}")
        doc.append("")
        if fn not in graph:
            doc += [f"> ⚠️ entry point `{fn}` not found (expected in `{hint}`) — "
                    f"the code moved, or the name changed. This chart is stale; fix it.", ""]
            continue
        edges = trace(graph, fn)
        doc.append(f"Entry: `{fn}` · `{graph[fn]['rel']}`")
        doc.append("")
        doc.append(mermaid(graph, fn, edges))
        doc.append("")
        doc.append("**Call order:**")
        doc.append("")
        doc.append(ordered_list(graph, edges))
        doc.append("")
        doc.append("---")
        doc.append("")

    # Pluck-test audit — the bit Cole actually asked the architecture question about.
    doc += ["## Pluck-test audit — is any of her thinking living in the face?", ""]
    bad = []
    for _, _, fn in ENTRY_POINTS:
        if fn not in graph:
            continue
        for _, a, b in trace(graph, fn):
            ra, rb = graph[a]["rel"], graph[b]["rel"]
            if _is_body(ra) and not _is_body(rb):
                bad.append(f"- `{a}` (**BODY** `{ra}`) → `{b}` (face `{rb}`)")
    if bad:
        doc += ["Her body currently reaches OUT into the face for these. Each one is a faculty that",
                "would vanish if you plucked the chat server off:", ""] + sorted(set(bad))
    else:
        doc += ["_None found on the traced paths — her thinking lives in her body._"]
    doc.append("")
    doc += [
        "",
        "### What this chart deliberately does NOT claim",
        "",
        f"{len(ambiguous)} function names are defined in more than one place (`write`, `add`, `run`,",
        "`generate`…). A bare AST cannot tell which one a call site meant, so **these edges are",
        "omitted rather than guessed**. An earlier version did guess, and confidently reported that",
        "Nova's journal called into the chat server. It produced eight findings and six were fiction.",
        "",
        "A tool built to establish ground truth is the last place a plausible-sounding invention",
        "belongs. If an edge you expect is missing, it is because the name is ambiguous — not because",
        "the call isn't there. Rename it and it will appear.",
        "",
    ]

    content = "\n".join(doc)
    if DRY:
        print(content)
    else:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        _atomic_document(OUT, content)
        print(f"[calls_order] wrote {OUT.relative_to(WORKSPACE)}")
        print(f"[calls_order] {len(graph)} functions mapped across body + face")


if __name__ == "__main__":
    main()
