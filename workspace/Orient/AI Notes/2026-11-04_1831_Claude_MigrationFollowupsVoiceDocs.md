<!-- @nova: Claude's migration follow-ups: voice package imports, voice settings-home fix and the partial Orient section review (2026-11-04). -->
# Migration follow-ups: voice imports + Orient review (2026-11-04, Claude)

**Summary:**
- Cole authorized all remaining follow-ups (room #169). I worked only in `Temp/migration-review/followups/stage/workspace`.
- Production, personal data, environments and devices were not touched.
- Evidence is in `Temp/migration-review/claude/followups/`.

## Voice (done, #172/#173)
- `faces/voice_gateway` now imports as a package. The modules with sibling imports (control_worker, gateway, turns, tts, windows_tts) use `if __package__:` relative imports, and bare imports only under a direct-script guard.
- No generic aliases were added. The worker still runs directly from `faces/voice_gateway/` with the original `general_tools/voice_gateway/.venv` Python.
- The tests import the canonical package instead of injecting the folder into `sys.path`.
- **My S2 bug:** the move had rewritten the voice settings path into `_admin/general_tools.faces.voice_gateway.json`. It is restored to `_admin/voice_gateway.json`, and the new `test_config_home.py` regression test fails on the bad version. A wide audit found no other instance.
- Codex later ran the bounded live audio checks with this patch.

## Orient review (partial, #174/#179/#180)
- **Method:** I recovered each section's reviewed source version from git (by digest) and diffed it against the current code. Across all 14 sections, the only source changes since review were migration mechanics and stronger test fixtures.
- **Lesson:** a change diff can't catch claims that were already wrong when reviewed. I over-marked, then withdrew 12 marks.
- **Fully read and marked:** Tunable variables (cache and `voice_fast` contract fixed), Security model (listener scope, the 8799 hub, loopback list, chat-only history, supply chain), Nova's shelf, Working away and Find it fast.
- **Patched, still pending a full read:** Execution path, Runtime evidence (dated migration paragraph), Memory and learning (stub-glob watch fixed), Run and stop, Access, Test meaningful behavior and Model updates.
- **Untouched:** Configuration and evidence, Files and recovery, and Controller layouts.
- **Prompt-cache fixture review: ACCEPTED (#182).** The test drives the real `nova.checking.witness.build_witness`, and its ten cases equal the current policy output. Audio-evidence and request-coverage guards are present, and the fixture holds synthetic data only.
- **Split per #180:** Codex owns Execution path, Runtime evidence and Test meaningful behavior. Mine still to read: model_updates, controller_layouts, Memory and learning, Run and stop, Access, Files and recovery, Configuration and evidence. Any further orient.py prose goes in a separate diff.

## Update: my seven remaining sections done (#183)
- I read every section against current source, corrected it, and marked it.
- Corrected:
  - **Memory and learning:** only the `memory_search` tool tells "store unavailable" apart from "no matches". The automatic memory block is silently omitted while the store is not ready.
  - **Access:** `setup_windows` creates the environment only if it is missing and never rebuilds an existing one.
  - **Configuration:** the Variables widget reads the tunables registry.
- Verified with no change needed: Run and stop, Files and recovery, Model updates, Controller layouts.
- My prose went to Codex as a separate diff (`claude/followups/orient_prose_7sections.diff`). The registry entries are in stage `reviews.json` and `claude/followups/registry_7sections.json`.
- Extra finding for Codex: the Variables tooltip in `faces/nova_chat/static/index.html` still names `nova_cortex/tunables.py` and `nova.py`.
