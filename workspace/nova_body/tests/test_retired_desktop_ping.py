# @nova: Keep retired desktop-message aliases unavailable without spawning processes or touching Nova records.
# Last updated: 2026-12-28 23:35:28
import sys
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nova.acting import tool_router
from nova.creating import forge


class RetiredDesktopPing(unittest.TestCase):
    def test_aliases_fail_honestly_without_spawning_or_writing_records(self):
        # Isolate the real Forge import. A live catalog can run user-tool self-tests.
        with patch.object(forge, "call", return_value=(False, "")) as lookup, \
             patch.object(forge, "catalog_line", return_value=""), \
             patch.object(tool_router, "_log_tool_receipt") as receipt, \
             patch.object(tool_router, "run_process") as supervised, \
             patch.object(subprocess, "run") as run, \
             patch.object(subprocess, "Popen") as spawn:
            for alias in ("ping_claude", "ask_claude", "call_claude", "reach_claude"):
                result = tool_router.execute_tool(alias, {"message":"fixture only", "urgent":True})
                self.assertFalse(result.ok)
                self.assertIn("no tool called", str(result))
                self.assertIn(alias, str(result))
            supervised.assert_not_called();run.assert_not_called();spawn.assert_not_called()
            self.assertEqual(receipt.call_count, 4)
            self.assertEqual(lookup.call_count, 4)

    def test_current_tool_catalog_and_prompt_do_not_advertise_retired_tool(self):
        self.assertNotIn("ping_claude", tool_router.AVAILABLE_TOOLS)
        self.assertFalse(hasattr(tool_router, "ping_claude"))
        with patch.object(tool_router, "_forged_section", return_value=""):
            self.assertNotIn("ping_claude", tool_router.list_tools())
        source = (Path(__file__).resolve().parents[1] / "nova/thinking/reply_loop.py").read_text(encoding="utf-8")
        self.assertNotIn("ping_claude", source)


if __name__ == "__main__":
    unittest.main()
