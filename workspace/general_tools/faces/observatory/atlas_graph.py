# Last updated: 2026-12-29 05:36:46
# @nova: Resolve the current Python import map from the read-only Files boundary and relay filtered worker events.
"""Atlas uses static source for possible connections and a separate feed for calls actually seen."""
import ast
from collections import deque
from hashlib import sha256
from http.client import HTTPConnection, HTTPException
import json
from pathlib import PurePosixPath
import re
import threading
import time
from urllib.parse import urlencode

FACES = "workspace/general_tools/faces/"
DESK = FACES + "observatory/desktop.py"
CHAT = FACES + "nova_chat/server.py"
HUB = FACES + "nova_console/hub.py"
CLOUD = "workspace/general_tools/cloud_call.py"
FILE_STORE = FACES + "observatory/live_files.py"
SHIM = re.compile(r"@nova:\s*(?:Compatibility entry|Compatibility shim|Forward .*?canonical)", re.I)
ROOTS = ("workspace/", "workspace/nova_body/", "workspace/general_tools/")


def group(path):
    p = path.removeprefix("workspace/")
    if "/tests/" in p or p.split("/")[-1].startswith("test_"):
        return "tests"
    if p.startswith("nova_body/nova/"):
        part = p.split("/")[2]
        return {"thinking": "think", "checking": "witness", "memory": "memory", "context": "memory",
                "acting": "tools", "creating": "tools", "gateway": "gateway", "senses": "senses"}.get(part, "runtime")
    if "/nova_chat/" in p or "/nova_collaboration/" in p:
        return "chat"
    if "/observatory/" in p or "/maps/" in p:
        return "desk"
    if "/voice_gateway/" in p:
        return "voice"
    if "/nova_console/" in p or "/launch/" in p or p in ("nova_start.py", "general_tools/faces/local_session.py"):
        return "launch"
    if "/upkeep/" in p:
        return "upkeep"
    if "witness" in p:
        return "witness"
    if path == CLOUD:
        return "think"
    if "computer/" in p:
        return "tools"
    return "runtime" if p.startswith("nova_body/") else "upkeep"


def parse_module(path, text):
    """Store references, line numbers and definition names only. Never import the inspected module."""
    result = {"refs": [], "defs": {}, "links": [], "shim": bool(SHIM.search(text[:520]))}
    raw = text.replace("\r\n", "\n").encode()
    raw = b"".join(line for i, line in enumerate(raw.splitlines(keepends=True))
                   if i >= 8 or not re.fullmatch(rb"# Last updated:[^\n]*(?:\n)?", line))
    result["hash"] = sha256(raw).hexdigest()
    try:
        tree = ast.parse(text, filename=path)
    except (SyntaxError, ValueError, RecursionError):
        result["invalid"] = True
        return result
    for item in ast.walk(tree):
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            result["defs"].setdefault(item.name, item.lineno)
        elif isinstance(item, ast.Import):
            for alias in item.names:
                result["refs"].append((0, alias.name, "", item.lineno))
        elif isinstance(item, ast.ImportFrom):
            for alias in item.names:
                result["refs"].append((item.level, item.module or "", alias.name, item.lineno))
        elif isinstance(item, ast.Constant) and item.value == "cloud_call.py" and path.endswith("/nova/thinking/reply_loop.py"):
            result["links"].append((CLOUD, item.lineno, "path"))
        elif isinstance(item, ast.Call) and path == DESK and isinstance(item.func, ast.Attribute) and item.func.attr == "request":
            if len(item.args) >= 2 and isinstance(item.args[1], ast.Constant):
                route = item.args[1].value
                if route in ("/api/version", "/api/users", "/api/nova/start", "/api/nova/status"):
                    target = HUB if route == "/api/nova/status" else CHAT
                    result["links"].append((target, item.lineno, "http"))
    return result


def connections(modules):
    """Resolve direct imports including nested and relative uses. Keep imports distinct from execution."""
    links = {}
    for path, info in modules.items():
        def link(target, line, kind):
            if target and target != path and target in modules:
                key = (path, target, kind)
                if key not in links or line < links[key]["line"]:
                    links[key] = {"from": path, "to": target, "line": line, "kind": kind}
        parent = path.rsplit("/", 1)[0] + "/"
        for level, name, member, line in info["refs"]:
            roots = (*ROOTS, parent)
            if level:
                parts = parent.rstrip("/").split("/")
                if level > len(parts):
                    continue
                roots = ("/".join(parts[:len(parts)-level+1]) + "/",)
            candidates = [name]
            if member and member != "*":
                candidates.insert(0, ".".join(filter(None, (name, member))))
            target = next((root + part.replace(".", "/") + suffix
                           for part in candidates if part for root in roots
                           for suffix in (".py", "/__init__.py")
                           if root + part.replace(".", "/") + suffix in modules), None)
            link(target, line, "import")
        for target, line, kind in info["links"]:
            link(target, line, kind)
    return list(links.values())


def worker_events(after, epoch):
    """Read the fixed local worker directly. No redirects, environment proxies or user-supplied destinations."""
    conn = HTTPConnection("127.0.0.1", 8765, timeout=1.8)
    try:
        conn.request("GET", "/api/local/atlas?" + urlencode({"after": after, "epoch": epoch}),
                     headers={"X-Nova-Atlas": "1"})
        reply = conn.getresponse()
        if reply.status != 200:
            return {"state": "unavailable"}
        return json.loads(reply.read(550000))
    except (OSError, ValueError, HTTPException):
        return {"state": "offline"}
    finally:
        conn.close()


class Atlas:
    def __init__(self, files, source=None):
        self.files, self.source = files, source
        self.lock = threading.Lock()
        self.modules = {}
        self.graph = None
        self.jobs = deque(maxlen=75)
        self.job_lock = threading.Lock()
        self.seq = 0
        self.until = 0

    def topology(self, rev=""):
        with self.lock:
            fresh = {}
            for path in sorted(self.files._tracked()):
                if not path.endswith(".py"):
                    continue
                found = self.files._regular(path)
                if not found:
                    continue
                stamp = self.files._stamp(found[1])
                known = self.modules.get(path)
                if known and known[0] == stamp:
                    fresh[path] = known
                    continue
                text = self.files._text(*found)
                if text is None:
                    continue
                fresh[path] = (stamp, parse_module(path, text))
            if fresh != self.modules or self.graph is None:
                modules = {k: v[1] for k,v in fresh.items()}
                rows = [{"path": k, "group": group(k), "hash": v["hash"], "shim": v["shim"],
                         "invalid": bool(v.get("invalid"))} for k,v in modules.items()]
                graph = {"nodes": rows, "edges": connections(modules)}
                graph["rev"] = sha256(json.dumps(graph).encode()).hexdigest()[:24]
                self.modules, self.graph = fresh, graph
            return {"same": True} if self.graph["rev"] == rev else self.graph

    def observed(self, action, status=200):
        """Only successful dispatches of explicit local actions. Never record URLs, keys or queries."""
        sites = {"source": (FILE_STORE, "read"), "files": (FILE_STORE, "listing"),
                 "probe": (CHAT, "api_version"), "docs": (DESK, "do_GET")}
        if action not in sites:
            return
        path, name = sites[action]
        with self.job_lock:
            if time.monotonic() >= self.until:
                return
            self.seq += 1
            self.jobs.append({"seq": self.seq, "from": DESK if action != "docs" else "",
                              "to": path, "symbol": name, "kind": "http" if action == "probe" else "desk",
                              "status": status, "at": int(time.time()*1000), "background": action != "probe"})

    def events(self, after, epoch, since):
        if self.graph is None:
            raise RuntimeError("Load the map before following calls")
        data = self.source(after, epoch) if self.source else {"state": "offline"}
        modules = self.modules  # topology replaces this index in one assignment
        if not isinstance(data, dict) or not isinstance(data.get("state"), str):
            raise ValueError("Invalid worker reply")
        with self.job_lock:
            if time.monotonic() >= self.until:
                self.jobs.clear()
                since = -1
            self.until = time.monotonic() + 7
            desk_events = [dict(row) for row in self.jobs if row["seq"] > since] if since >= 0 else []
            cursor = self.seq
        missed = max(0, cursor - since - len(desk_events)) if since >= 0 else 0
        boot = data.get("boot", {})
        rows = []
        for row in [*data.get("events", []), *desk_events]:
            target, origin = row["to"], row["from"]
            if target not in modules:
                missed += 1
                continue
            item = {k:row[k] for k in ("at","kind","symbol","line","caller","callerLine","status","background") if k in row}
            item.update({"from": origin if origin in modules else "", "to": target})
            if not item["from"]:
                item.pop("caller", None)
                item.pop("callerLine", None)
            if row["kind"] == "call":
                for key, flag in [("to","match"),("from","callerMatch")]:
                    p = item[key]
                    item[flag] = (boot[p] == modules[p][1]["hash"]) if p in modules and p in boot else None
            else:
                item["line"] = modules[target][1]["defs"].get(row["symbol"], 0)
            rows.append(item)
        return {**{k:data[k] for k in ("state","cursor","epoch","limited","chatOnly","functions") if k in data},
                "dropped": data.get("dropped", 0) + missed,
                "desk": cursor, "events": sorted(rows, key=lambda r:r["at"])}
