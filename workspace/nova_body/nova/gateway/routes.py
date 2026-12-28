# Last updated: 2026-12-29 03:28:44
# @nova: Project approved body capabilities into a small versioned manifest and dispatch exact read-only actions.
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from http.client import HTTPConnection, HTTPException
from pathlib import Path

BODY = Path(__file__).resolve().parents[2]
CLOCK = "nova/senses/clock.py"
VERSION = 1


def orient_status(body: Path) -> str:
    """Check only this adapter and clock against optional Orient metadata. Never execute inventory entries."""
    inventory = body.parent / "Orient" / "Architecture" / "inventory.json"
    try:
        with inventory.open("rb") as file:
            raw = file.read(2_000_001)
        if len(raw) > 2_000_000:
            return "unavailable"
        doc = json.loads(raw)
        if not isinstance(doc, dict) or doc.get("schema") != 2 or not isinstance(doc.get("source_hashes"), dict):
            return "unavailable"
        for rel in (CLOCK, "nova/gateway/routes.py"):
            with (body / rel).open("rb") as file:
                source = file.read(1_000_001)
            expected = doc["source_hashes"].get("nova_body/" + rel)
            if len(source) > 1_000_000 or expected != hashlib.sha256(source).hexdigest():
                return "changed"
        return "matched"
    except (OSError, ValueError, RecursionError):
        return "unavailable"


def chat_status() -> dict:
    """Read only the mode of the optional local controller. No redirects, proxy, history or socket."""
    conn = HTTPConnection("127.0.0.1", 8765, timeout=3.0)
    try:
        conn.request("GET", "/api/version", headers={"Accept": "application/json"})
        response = conn.getresponse()
        if response.status == 200:
            raw = response.read(262145)
            if len(raw) <= 262144:
                obj = json.loads(raw)
                if (isinstance(obj, dict) and type(obj.get("chat_only")) is bool
                        and isinstance(obj.get("loaded_at_boot"), dict)
                        and obj.get("nova_enabled") is (not obj["chat_only"])):
                    return {"state": "controller" if obj["chat_only"] else "enabled"}
    except ConnectionRefusedError:
        return {"state": "offline"}
    except (OSError, HTTPException, ValueError, RecursionError):
        pass
    finally:
        conn.close()
    return {"state": "unknown"}


def body_time() -> dict:
    from nova.senses.clock import now_iso
    # Return a small typed value, never a path, environment dump or raw module output.
    value = datetime.fromisoformat(now_iso())
    return {"local": value.isoformat(timespec="seconds")}


class Gateway:
    """No dynamic imports, arbitrary paths, speaker selection, or forwarding from requests."""
    def __init__(self, body=BODY, clock=body_time, status=chat_status):
        self.body = body
        self.clock = clock
        self.status = status

    def _routes(self):
        routes = {"chat.status": self.status}
        if (self.body / CLOCK).is_file():
            routes["body.clock"] = self.clock
        return routes

    def snapshot(self):
        routes = self._routes()
        data = {"version": VERSION, "orient": orient_status(self.body), "actions": sorted(routes)}
        data["revision"] = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:20]
        return data

    def read(self, name: str, revision: str):
        manifest = self.snapshot()
        if name not in manifest["actions"]:
            return 404, {"error": "missing"}
        if revision != manifest["revision"]:
            return 409, {"error": "refresh"}
        action = self._routes().get(name)
        if action is None:
            return 404, {"error": "missing"}
        try:
            return 200, action()
        except (ImportError, FileNotFoundError):
            return 404, {"error": "missing"}
        except Exception:
            return 503, {"error": "unavailable"}
