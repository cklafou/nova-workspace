# Last updated: 2026-12-29 06:36:58
# @nova: Check Atlas caller identity, observer isolation, event lifetime and local-only access with synthetic calls.
import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from starlette.requests import Request

sys.path.append(str(Path(__file__).resolve().parents[4]))
from general_tools.faces.nova_chat import atlas_trace as trace


def leaf(value=None):
    return value


def parent(value):
    return leaf(value)


def generated():
    return any(leaf(x) for x in [1])


class _TeeStream:
    def write(self):
        pass


def write():
    pass


async def scheduled():
    return leaf()


@unittest.skipUnless(hasattr(sys, "monitoring"), "Python 3.12 monitoring required")
class TraceTest(unittest.TestCase):
    def setUp(self):
        self.sources = [leaf, parent, generated, scheduled]
        self.window = trace.CallWindow(lambda: ((c, f.__name__) for f in self.sources for c in trace._codes(f.__code__)))
        self.addCleanup(self.window.close)
        poll = self.window.poll()
        self.assertEqual(poll["state"], "online")
        self.epoch = poll["epoch"]

    def read(self, after=0):
        return self.window.poll(after, self.epoch)

    def test_immediate_parent_and_privacy(self):
        self.assertEqual(parent("private argument"), "private argument")
        generated()
        t = threading.Thread(target=leaf)
        t.start()
        t.join()
        asyncio.run(scheduled())
        events = self.read()["events"]
        self.assertNotIn("private argument", json.dumps(events))
        self.assertEqual([e["from"] for e in events if e["symbol"]=="leaf"],
                         ["parent", "generated", "", "scheduled"])
        self.assertEqual([e["from"] for e in events if e["symbol"]=="scheduled"], [""])
        self.assertEqual(events[1]["callerLine"], parent.__code__.co_firstlineno + 1)
        self.assertFalse(self.window.poll()["events"])

    def test_limits_reset_and_expiration(self):
        for _ in range(50):
            leaf(12)
        r = self.read()
        self.assertEqual(len(r["events"]), 12)
        self.assertEqual(r["limited"], 38)
        self.assertEqual(self.read(r["cursor"])["limited"], 0)
        self.window.close()
        self.window.ttl = .1
        again = self.window.poll(0, self.epoch)
        self.assertNotEqual(again["epoch"], self.epoch)
        leaf()
        time.sleep(.35)
        self.assertIsNone(self.window.tool)
        self.assertFalse(self.window.events)

    def test_callback_failure_has_no_effect(self):
        with patch.object(trace.time, "time", side_effect=ValueError):
            self.assertEqual(parent(42), 42)

    def test_log_transport_skipped_but_regular_writes_remain(self):
        self.assertEqual(list(trace._codes(_TeeStream.write.__code__)), [])
        self.assertEqual(list(trace._codes(write.__code__)), [write.__code__])

    def test_logger_created_after_application_import(self):
        # Importing the real ASGI app installs stream wrappers. Keep them in a child
        # with disposable state and no application startup, sockets or lifespan.
        script = """
import logging, sys
from general_tools.faces.nova_chat import server, atlas_trace
assert isinstance(sys.stderr, server._TeeStream)
logger = logging.getLogger("atlas-fixture")
logger.addHandler(logging.StreamHandler())
window = atlas_trace.CallWindow()
try:
    first = window.poll()
    assert first["state"] == "online" and first["functions"] > 0
    logger.warning("synthetic request")
    rows = window.poll(first["cursor"], first["epoch"])["events"]
    assert not any(row["symbol"].startswith("_TeeStream.") for row in rows)
finally:
    window.close()
"""
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(__file__).resolve().parents[4]
            env = dict(os.environ, NOVA_CHAT_ONLY="1", NOVA_NO_WATCHER="1",
                       LOCALAPPDATA=tmp, NOVA_BODY=str(Path(tmp)/"nova_body"), NOVA_WORKSPACE=tmp)
            result = subprocess.run([sys.executable, "-B", "-c", script],cwd=workspace,
                                    capture_output=True,timeout=25,env=env)
            self.assertEqual(result.returncode,0,result.stderr[-400:])

    def test_late_function_and_background(self):
        def newer():
            return leaf()
        self.sources.append(newer)
        self.read()
        token = trace.background.set(True)
        try:
            newer()
        finally:
            trace.background.reset(token)
        row = self.read()["events"][-1]
        self.assertEqual(row["from"], "newer")
        self.assertTrue(row["background"])

    def test_local_only(self):
        def query(*headers, host="127.0.0.1", query=b""):
            request = Request(dict(type="http",client=(host,1111),headers=list(headers),query_string=query))
            with patch.object(trace,"calls",self.window):
                return trace.snapshot(request,{},True)
        key = (b"x-nova-atlas",b"1")
        for headers in [[],[key,key],[key,(b"origin",b"null")],[key,(b"sec-fetch-site",b"same-origin")]]:
            self.assertEqual(query(*headers).status_code,403)
        self.assertEqual(query(key,host="192.0.2.1").status_code,403)
        self.assertEqual(query(key,query=b"after=-1").status_code,400)
        self.assertEqual(query(key).status_code,200)


if __name__=="__main__":
    unittest.main()
