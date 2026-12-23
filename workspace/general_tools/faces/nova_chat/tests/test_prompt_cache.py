# @nova: Verify cache-friendly prompt ordering retains the exact clock, evidence, audit policy and strict verdict handling.
_NOVA_WORKSPACE_ROOT = next((_p for _p in __import__("pathlib").Path(__file__).resolve().parents if (_p / "nova_body" / "nova_paths.py").is_file()), __import__("pathlib").Path(__file__).resolve().parents[4])
# Last updated: 2026-10-06 03:19:20
import ast
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

WORKSPACE = _NOVA_WORKSPACE_ROOT
BODY = WORKSPACE / "nova_body"
sys.path.insert(0, str(BODY))
from nova.checking import witness
from nova.context.messages import LIVE_SPLIT, live_block

# The original hashes matched commit 237d794297 (2026-10-05), before the
# audio-evidence and request-coverage policy updates. Keep those policies intact.
# Review this readable fixture when policy intentionally changes; never regenerate
# expected bytes inside a test. The adjacent README records provenance and scope.
POLICY_FIXTURE = Path(__file__).parent / "fixtures" / "witness_prompt_policy.json"



def without_budget(value):
    if isinstance(value, str):
        return re.sub(r"READ BUDGET: [^\n]*\n", "", value)
    if isinstance(value, list):
        return [without_budget(item) for item in value]
    if isinstance(value, dict):
        return {key: without_budget(item) for key, item in value.items()}
    return value


def audit(remaining, visual=False):
    checks = [("read_file", {"path": "fixture.txt"}, "fixture read result")] * (0 if remaining is None else 3-remaining)
    with patch.object(witness, "wire_record", return_value="fixture wire"),\
         patch.object(witness, "human_record", return_value="fixture human"),\
         patch.object(witness, "session_tool_record", return_value="fixture session"),\
         patch.object(witness, "_audit_limit", side_effect=lambda key, fallback: fallback):
        return witness.build_witness("fixture draft", [("read_file", {}, "fixture receipt")],
            thinking="fixture reasoning", prior_concern="fixture concern", checks=checks,
            reads_remaining=remaining, has_image=visual,
            visual_evidence=([{"label": "fixture image", "url": "data:image/png;base64,AA=="}] if visual else []))


class PromptCacheTests(unittest.TestCase):
    def transcript(self, clock, prefix="STABLE INSTRUCTIONS", context="WORKSPACE FIXTURE"):
        # Execute the real method without importing a transcript store or making any files.
        tree = ast.parse((WORKSPACE / 'general_tools/faces/nova_chat/transcript.py').read_text(encoding="utf-8"))
        cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "Transcript")
        method = next(node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == "to_messages")
        ns = {"_re_speaker": re.compile(r"^$a")}
        exec(compile(ast.Module(body=[method], type_ignores=[]), "transcript fixture", "exec"), ns)
        fixture = SimpleNamespace(_now_block=lambda: clock, messages=[
            {"author": "Cole", "content": "Current fixture request"},
            {"author": "Nova", "content": "Prior fixture reply"}])
        return ns["to_messages"](fixture, "Nova", prefix, context)

    def test_clock_keeps_exact_text_priority_and_current_request(self):
        clock = "[RIGHT NOW: fixture time; fixture gap.]\n\n"
        messages = self.transcript(clock)
        self.assertEqual(messages[0], {"role": "system", "content":
            "STABLE INSTRUCTIONS\n\n--- WORKSPACE CONTEXT ---\nWORKSPACE FIXTURE\n--- END CONTEXT ---\n"
            + LIVE_SPLIT + "\n" + live_block(clock.strip())})
        self.assertEqual(messages[0]["content"].count(clock.strip()), 1)
        self.assertEqual(messages[1], {"role": "user", "content": "Cole → you: Current fixture request"})
        self.assertEqual(messages[2], {"role": "assistant", "content": "Prior fixture reply"})

    def test_clock_change_does_not_invalidate_stable_instruction_prefix(self):
        prefix = "UNCHANGING POLICY\n" * 1500
        a = self.transcript("[clock A]\n\n", prefix)[0]["content"]
        b = self.transcript("[clock B]\n\n", prefix)[0]["content"]
        stable = prefix.strip() + "\n\n--- WORKSPACE CONTEXT ---\nWORKSPACE FIXTURE\n--- END CONTEXT ---"
        self.assertTrue(a.startswith(stable))
        self.assertTrue(b.startswith(stable))
        self.assertNotEqual(a, b)
        self.assertEqual(self.transcript("clock", "", "")[0]["content"], "clock")

    def test_every_nonbudget_prompt_byte_matches_reviewed_policy(self):
        expected = json.loads(POLICY_FIXTURE.read_text(encoding="utf-8"))
        self.assertEqual(set(expected), {f"{r}:{v}" for r in (None, 3, 2, 1, 0) for v in (False, True)})
        for remaining in (None, 3, 2, 1, 0):
            for visual in (False, True):
                with self.subTest(remaining=remaining, visual=visual):
                    self.assertEqual(without_budget(audit(remaining, visual)), expected[f"{remaining}:{visual}"])

    def test_audio_evidence_and_request_coverage_remain_binding(self):
        for remaining in (3, 0):
            content = audit(remaining)[1]["content"]
            self.assertIn("device completion does not show a listener heard it", content)
            self.assertIn("CURRENT APPLIED INCOMING REQUESTS", content)
            self.assertIn("optional editorial choices do not excuse omission" if remaining == 0
                          else "An explicit requested answer, condition, or follow-up is NOT optional", content)
            self.assertNotIn("LAST AND BINDING", content)

    def test_exact_read_counter_and_evidence_survive_each_round_once(self):
        prefixes = []
        for remaining in (3, 2, 1, 0):
            content = audit(remaining)[1]["content"]
            counter = f"READ BUDGET: {remaining} further read(s) are available. "
            counter += ("No further tool calls will run. Give PASS, CONCERN or INCOMPLETE now.\n"
                        if remaining == 0 else "Use them only to settle a relevant fact.\n")
            self.assertEqual(content.count("READ BUDGET:"), 1)
            self.assertEqual(content.count(counter), 1)
            for evidence in ("fixture draft", "fixture receipt", "fixture session", "fixture human", "fixture wire", "fixture concern"):
                self.assertIn(evidence, content)
                self.assertLess(content.index(evidence), content.index(counter))
            if remaining < 3:
                self.assertLess(content.index(counter), content.index("fixture read result"))
            if remaining > 0:
                prefixes.append(content[:content.index(counter)])
        self.assertEqual(prefixes, [prefixes[0]] * 3)
        self.assertGreater(len(prefixes[0]), 1500)
        self.assertNotIn("READ BUDGET:", audit(None)[1]["content"])

    def test_final_no_read_protocol_and_strict_parser_unchanged(self):
        final = audit(0)
        self.assertIn("FINAL AUDIT: no tool calls are available.", final[0]["content"])
        self.assertNotIn(witness._VERIFY_BLOCK, final[1]["content"])
        self.assertNotIn("A single read-only tool call", final[1]["content"])
        self.assertEqual(witness.parse_witness_verdict("PASS").status, "PASS")
        for text in ("PASS because this seems okay", "PASS\nExtra prose", "{}", ""):
            self.assertEqual(witness.parse_witness_verdict(text).status, "INCOMPLETE")
        self.assertEqual(witness.parse_witness_verdict("PASS", exhausted=True).status, "INCOMPLETE")
        self.assertEqual(witness.parse_witness_verdict("PASS", error="fixture error").status, "ERROR")


if __name__ == "__main__":
    unittest.main()
