# Last updated: 2026-12-29 01:35:45
# @nova: Exercise voice package identity in fresh interpreters without sibling-folder path injection.
from pathlib import Path
import os
import subprocess
import sys
import unittest

WS=next(p for p in Path(__file__).resolve().parents if (p/'nova_body/nova_paths.py').is_file())

class VoicePackageImports(unittest.TestCase):
    def child(self, code):
        result=subprocess.run([sys.executable,'-c',code],cwd=WS,
            env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'),capture_output=True,text=True,timeout=20)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_package_imports_do_not_claim_generic_module_names(self):
        self.child('''import importlib, sys
modules = ('body','committer','config','control_worker','gateway','nova_link','speech','stt','tts','turns','windows_tts')
before = {name:sys.modules.get(name) for name in modules}
for name in modules: importlib.import_module('general_tools.faces.voice_gateway.'+name)
assert all(sys.modules.get(name) is before[name] for name in modules)
from general_tools.faces.voice_gateway import turns, committer, windows_tts, tts
assert turns.commit_block is committer.commit_block
assert windows_tts._PlaybackControl is tts._PlaybackControl
''')

    def test_legacy_and_canonical_share_state_in_both_orders(self):
        for first,second in [('general_tools.voice_gateway','general_tools.faces.voice_gateway'),
                             ('general_tools.faces.voice_gateway','general_tools.voice_gateway')]:
            with self.subTest(first=first):
                self.child(f'''import importlib
for name in ('config','turns','tts','windows_tts','control_worker'):
    a=importlib.import_module({first!r}+'.'+name)
    b=importlib.import_module({second!r}+'.'+name)
    assert a is b, name
''')

    def test_direct_and_module_help_entrypoints(self):
        for module in ('gateway','control_worker','setup_windows'):
            for base in ('general_tools/voice_gateway','general_tools/faces/voice_gateway'):
                for argv in ([str(WS/base/(module+'.py'))],['-m',base.replace('/','.')+'.'+module]):
                    with self.subTest(argv=argv):
                        result=subprocess.run([sys.executable,*argv,'--help'],cwd=WS,
                            env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'),capture_output=True,text=True,timeout=20)
                        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                        self.assertIn('usage:',result.stdout.lower())

if __name__=='__main__':unittest.main()
