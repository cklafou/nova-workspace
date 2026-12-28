# Last updated: 2026-12-28 21:34:27
# @nova: Regression: voice settings keep their original _admin/voice_gateway.json home after the package move.
"""The S2 import rewrite once turned the settings file name into a dotted module path. Guard both the
loader constant and every voice source string against that class of mistake."""
import io
import re
import sys
import tokenize
import unittest
from pathlib import Path
sys.path.insert(0, str(next(_p for _p in Path(__file__).resolve().parents if (_p / "nova_body" / "nova_paths.py").is_file())))  # workspace: test the voice package, not loose files
from general_tools.faces.voice_gateway import config

HERE = Path(__file__).resolve().parent


class ConfigHomeTests(unittest.TestCase):
    def test_settings_file_keeps_its_original_name_and_folder(self):
        self.assertEqual(config._CFG_PATH.name, "voice_gateway.json")
        self.assertEqual(config._CFG_PATH.parent.name, "_admin")
        self.assertEqual(config._CFG_PATH.parent.parent, config.WS_ROOT)

    def test_no_resource_string_was_rewritten_into_a_module_path(self):
        dotted = re.compile(r"general_tools\.faces\.voice_gateway\.\w+\.(json|log|txt|wav|onnx|md)\b|"
                            r"general_tools\.faces\.voice_gateway\.(json|log|txt|wav|onnx|md)\b")
        for source in sorted(HERE.rglob("*.py")):
            if ".venv" in source.parts:
                continue
            text = source.read_text(encoding="utf-8-sig")
            for token in tokenize.generate_tokens(io.StringIO(text).readline):
                if token.type == tokenize.STRING:
                    self.assertIsNone(dotted.search(token.string), f"{source.name}:{token.start[0]} {token.string}")


if __name__ == "__main__":
    unittest.main()
