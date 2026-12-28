# Last updated: 2026-12-29 07:37:17
# @nova: Verify Atlas static import edges and its filtered, version-aware live relay with disposable sources.
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_live_files as fixtures
from general_tools.faces.observatory.atlas_graph import Atlas, CHAT, DESK, CLOUD, parse_module, connections


class MapTests(unittest.TestCase):
    def test_imports_and_known_bridges(self):
        base="workspace/nova_body/nova/thinking/"
        sources={base+"reply_loop.py":"""def nested():
    from . import inner
    import nova.thinking.inner
    from general_tools.faces.nova_chat import server
    load("cloud_call.py")
""",base+"inner.py":"", CHAT:"", CLOUD:"",DESK:"conn.request('GET','/api/version')"}
        edges=connections({k:parse_module(k,v) for k,v in sources.items()})
        self.assertEqual({(e["to"],e["line"],e["kind"]) for e in edges},
                         {(base+"inner.py",2,"import"), (CHAT,4,"import"), (CLOUD,5,"path"), (CHAT,1,"http")})
        self.assertEqual(len(edges),4)
        self.assertTrue(parse_module(CHAT,"def in_progress(")["invalid"])

    def setUp(self):
        self.files=fixtures.LiveFilesTests()
        self.files.setUp()
        self.addCleanup(self.files.doCleanups)
        self.files.put(CHAT,"def api_version(): pass")
        self.files.put(DESK,"import general_tools.faces.nova_chat.server")
        self.files.git("add","--",CHAT,DESK)
        self.source=Mock(return_value={"state":"online"})
        self.atlas=Atlas(self.files.files,self.source)

    def test_topology_and_revocation(self):
        with self.assertRaises(RuntimeError):
            self.atlas.events(0,"",-1)
        self.source.assert_not_called()
        g=self.atlas.topology()
        self.assertEqual(self.atlas.topology(g["rev"]),{"same":True})
        names={n["path"] for n in g["nodes"]}
        self.assertFalse(names.intersection(fixtures.TRACKED_BUT_HIDDEN))
        self.assertTrue(any(e["to"]==CHAT for e in g["edges"]))
        self.files.git("rm","--cached","--",CHAT)
        self.assertNotIn(CHAT,str(self.atlas.topology(g["rev"])))

    def test_drop_private_and_version_mismatch(self):
        graph=self.atlas.topology()
        digest=next(n["hash"] for n in graph["nodes"] if n["path"]==CHAT)
        self.atlas.events(0,"",-1)
        self.atlas.observed("probe")
        secret=fixtures.TRACKED_BUT_HIDDEN[0]
        row={"kind":"call","to":CHAT,"from":secret,"caller":"private","at":20,"symbol":"test","args":"private"}
        self.source.return_value={"state":"online","boot":{CHAT:digest},"events":[row,dict(row,to=secret)]}
        data=self.atlas.events(0,"",0)
        self.assertEqual(len(data["events"]),2)
        self.assertTrue(data["events"][0]["match"])
        self.assertEqual(data["events"][1]["line"],1)
        self.assertNotIn("private",str(data))
        self.assertEqual(data["dropped"],1)
        self.files.put(CHAT,"# edited\n\ndef api_version(): pass")
        self.atlas.topology()
        self.assertFalse(self.atlas.events(0,"",-1)["events"][0]["match"])


if __name__=="__main__":
    unittest.main()
