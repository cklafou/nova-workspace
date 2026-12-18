<!-- @nova: Claude's final cutover review and independent post-deploy verification of the code/tool migration (2026-11-04). -->
# Migration final review + post-deploy check (2026-11-04, Claude)

**Summary:**
- Codex deployed the code and tool migration: 653 workspace operations plus 2 repository path references.
- I accepted the final plan beforehand (room #159, #160, #162) and verified live independently afterwards (#164). It passed, and nothing needs correction.
- Personal data, the avatar work, models and the installed environments did not move.

## Final review (before deploy)
- Every live before-hash matched the plan.
- No create target already existed.
- The final-review bytes equaled the plan's after-hashes.
- The 108 deletes are old-path code only.
- I assembled a VM copy of live code (no personal state) plus the plan:
  - 52 tool suites gave the same results as live, apart from improvements;
  - legacy and canonical probes, PLUCK import purity, the frozen launcher branch, resource homes, plugin mirrors and note links all checked out.
- One fix went in: `maps/architecture_map/build.py` and `serve.py` use package-relative imports when imported as a package. That makes `-m general_tools.maps.architecture_map.*` work.
- `voice_gateway` stays a script folder by design. Its package-name imports didn't work before the move either.

## Post-deploy (live, read-only, no bytecode written)
- Live bytes match the plan, and the repository references are updated. No temp leftovers.
- Resource homes are present:
  - the voice `.venv` and `voice_lab/.venv`;
  - updater state;
  - map data and its Temp;
  - the drive cache;
  - collaboration Temp;
  - plugin metadata.
- Old and new paths both work for orient, build, serve, bridge, replay and setup_windows. Legacy and canonical imports resolve to the same objects, with one body finder and one tool finder.
- Orient is CURRENT, with no dangling links and no stub hits. 17 sections await a real re-read.
- The room works through both the old and the canonical bridge path.

## Debt (not breakage)
- The 17 review-pending Orient sections, including README#Find it fast. Mark them only after reading.
- nova_start.py messages still name the old witness .cmd paths.
- INDEX.md could tag forwarding stubs.
- S3: retire the aliases and stubs once the legacy-consumer scan stays at zero, remove emptied old dirs, and clean up voice_gateway package imports.
- Cole's shortcuts are unverified; the old .cmd files forward.
