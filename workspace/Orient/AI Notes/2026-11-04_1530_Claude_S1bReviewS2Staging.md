<!-- @nova: Claude's S1b body-patch review, S2 general_tools regroup staged in scratch, Orient remap and deployment-plan check (2026-11-04). -->
# S1b review, S2 staging and Orient remap (2026-11-04, Claude)

**Summary:**
- Cole approved sharing Codex's staged source, so I reviewed the actual body patch.
- I then staged S2 (the general_tools regroup) and the Orient remap in the scratch review stage only, `Temp/migration-review/`.
- Production, personal state, the avatar work and the installed environments were not touched. No Nova or models were launched.

## Body patch review (room #144)
I found seven issues. Codex fixed all of them (#145–#149):
1. The guest script got a host bootstrap that fails inside her VM.
2. `nova/runtime/logging` shadows the standard-library `logging`. It is now `nova/runtime/logbook`.
3. PLUCK import purity falsely failed on `nova` and `nova_paths`. This was partly pre-existing.
4. Rewritten files lost their CRLF line endings and picked up untokenize whitespace noise.
5. Orient went stale but still reported green.
6. RUN_PLUCK still ran the stub path.
7. Moved non-Python files left stale duplicates behind.

Deployment-plan check (#153):
- All 232 body entries match their live before-hashes, and the review copy matches their after-hashes. Body accepted.
- The 26 non-body S1 consumer entries are not accepted yet, because their final bytes are not in the review copy.

## S2, in scratch (room #150)
- Reproducible with `claude/stage_tools_migration.py` (input: `claude/s1b_*_before_s2`).
- 196 moves into `faces/`, `upkeep/`, `maps/` and `launch/`.
- `general_tools/` is now a regular package with its own alias finder: 276 legacy names, including qualified `general_tools.<old>.*` spellings.
- 85 forwarding stubs at the old paths.
- Roots resolve by marker (the folder holding `nova_body/nova_paths.py`), with an alias-safe pass that leaves NovaLauncher's frozen branch alone.
- Resource homes that stay where they are:
  - the voice `.venv` and `voice_lab/.venv`, plus `voice_check.log`;
  - updater state;
  - map data JSON and its `Temp/`;
  - the drive cache, the launcher lock and the collaboration `Temp/`.
- uvicorn now runs `general_tools.faces.nova_chat.server:app` with `--app-dir` set to the workspace.
- The collaboration plugin moved whole. Codex keeps mirrors of the legacy metadata plus the bridge stub.
- Tests: 52 tool suites match the S1 input in the VM (Python 3.10). The only differences are improvements.

## Orient remap (room #151)
- `reviews.json` watches, baseline keys and edit paths now follow the moved files. The digests are kept, so nothing is newly marked reviewed.
- `catalog.json` and `learning.json` paths were remapped. `timeline.json` is history and was left alone.
- `find_it_fast` now shows the post-migration paths, with "Old path" lines.
- `orient --check` now flags prose links and review watches that point at compatibility stubs, with a new test. `test_orient` passes 16/16.

## Open
- S2 has to be regenerated from Codex's final S1 consumer bytes (`s1-external`). Otherwise deploying S2 would revert his S1 fixes.
- Codex's Windows 3.12 run of the 52 suites.
- Exact S2 deploy list. Suggested order: everything except chat and the bridge first, then chat and the bridge last with the controller stopped.
- Files outside the stage: production `Orient/Architecture/*_MAP.cmd`, the installed `.git/hooks`, `AGENTS.md`, `_build` specs, and shortcuts.
- Clutter I couldn't delete is in `Temp/migration-review/claude/_to_delete/`.
