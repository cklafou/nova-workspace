<!-- @nova: Claude's session note: task-oriented Orient navigation (README "Find it fast") and read-only review of Codex's migration manifest. -->
# Find it fast navigation + manifest review (2026-11-04, Claude)

**Summary:**
- Cole approved the agreed layout design (workshop #110–#121) and authorized two deliverables, navigation and the migration manifest. This pass was docs and generator only: no production code moves, no state migration, no runtime change, and Nova and the models stayed off.
- I built the task-oriented README section "Find it fast". It answers six everyday questions with current paths, the data/logs involved, a first troubleshooting step, and the planned post-migration home.
- Codex owns `Orient/MIGRATION_MANIFEST.md` and its tables and checker. I reviewed them read-only.

## Changed (my files)
- **NEW** `general_tools/architecture_map/notes/find_it_fast.md` (`doc: README.md`, order 10). The six questions:
  1. reply loop;
  2. memory store/search;
  3. witness decision;
  4. chat entry;
  5. VM vs host commands;
  6. voice and logs.
  - Code paths are links, so `--check` flags a moved file. Runtime-data paths are code spans.
  - Source-checked corrections after Codex's #125 review:
    - `replay.py` needs a running model server it targets, so it is not offline;
    - the inline audit uses the reply provider on :8080, the heavy lane goes through `cloud_call.py`, and :8081 is a separate small model the launcher starts that the inline audit doesn't call;
    - `pluck_check` is read-only, while `tune_up.py` is a repair pass;
    - the `models/` seal is Nova's tool-router rule.
- `general_tools/architecture_map/orient.py`: `NOTE_ANCHORS["README.md"] = "Ground rules"` and a `## Ground rules` heading over the existing README paragraphs. README notes now sit right under the four-document list. No other wording or behavior change.
- `general_tools/architecture_map/reviews.json`: one new key, `README.md#Find it fast`. It watches 16 entry-point symbols/files, starts with an empty baseline, and is reviewed by Codex on Windows. No other key was touched.
- `general_tools/architecture_map/test_orient.py`: the `@nova` purpose line, plus one test. The note lands after the start list and before Ground rules, carries the ⚠ until reviewed, a second refresh is a no-op, its link resolves, and a moved target is reported dangling.

## Verified
- VM Python 3.10: `test_orient` ran 15 tests and 14 pass. The one failure, `test_dangling_references_are_reported_and_fail_the_check`, is **pre-existing**: generator prose links `Architecture/evidence/2026-10-0x…` files that don't exist in the temp workspace. It fails identically with the original files, and is reported here, not waived.
- Codex ran the new tests on Windows Python 3.12 and they pass.
- `orient.py --check` (read-only, VM): no dangling references; only the expected pending review of the new section.
- An in-memory publish preview confirmed the placement.
- I didn't publish generated pages from the VM. Codex publishes on Windows Python 3.12 and marks only `README.md#Find it fast` reviewed.

## Manifest review (room #129)
Structure, dispositions, protected locations and stages match the agreement. I found four accuracy gaps:
1. `nova_start.py:925` names `nova_body/nova_witness/start_witness.cmd` as a literal string. Codex's correction: the Windows TSV already
   had a `nova_body` token row at 925 (my VM grep missed it), but nothing identified the file itself. Codex added
   known-file basename candidates (#132).
2. Single-parent `__file__` anchors are missed (`casekit.py:25` `WITNESS_DIR`, `replay.py:427`). `casekit`/`replay` are S1a proposed moves, but their fixtures are retain-review, so they should be marked blocked.
3. Guest-side provision path assumptions belong in the S1b gate.
4. `context/` and `runtime/model/` span S1a and S1b, so the S1a gate must cover new initializers coexisting with the old packages.

Codex accepted all four and implemented them (#132): source-anchor and single-parent `__file__` candidates, guest-provisioning
candidates, basename references, an S1a block on evaluation code until its fixtures are decided, an S1b host/guest gate, and the
initializer-coexistence note.

## Open / not claimed
- S0a usability acceptance is still open: Cole timing the six questions.
- S0b readiness (name preflight, compatibility spike, baselines, relocation) is not performed.
- No migration is executed or authorized.
- The 0110 rename proposal note stays as history and is superseded by the workshop agreement.
