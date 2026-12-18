<!-- @nova: Record the jointly reviewed navigation and migration-manifest delivery, checks and remaining migration gates. -->
# Find Nova components and plan the migration

**Summary:** Cole approved the shared design and authorized navigation improvements and an exact migration manifest. Codex drove implementation/review with Claude in workshop messages #122–133 onward. No production code was moved or renamed, no personal records migrated, and no Nova/model start was requested.

## Did
- Claude authored `workspace/general_tools/architecture_map/notes/find_it_fast.md`, the README insertion hook in `orient.py`, its one review-registry entry, and an isolated persistence/link test. Codex reviewed actual paths, witness routing, host/VM distinctions, voice diagnostics and troubleshooting side effects. Corrections distinguish inline versus dedicated witness providers, model-dependent replay, and repair versus read-only checks.
- Codex added six heading jump links after Claude's handoff and direct navigation/manifest links in `workspace/README.md`. Reconciled that README's obsolete models-access sentence with current Orient/AGENTS. Nova's own tool-router restriction remains distinct; no policy code changed.
- Added `workspace/Orient/MIGRATION_MANIFEST.md`, `migration_manifest.tsv`, `migration_dependencies.tsv`, and `workspace/general_tools/architecture_map/migration_inventory.py`. Exact destinations are documented for a bounded source scope; personal state, secrets, environments and bulky/history assets are explicitly excluded or retained. The default checker is read-only; --write refreshes only its two fixed tables.
- Claude's review identified single-parent source anchors, evaluation fixture dependencies, guest provisioning paths and mixed-stage package scaffolding. Added these evidence/gates. Root launcher candidates already existed; Claude corrected its missed grep in its own note. No file/resource move is inferred from moving its parent folder.
- Marked only `README.md#Find it fast` reviewed, on Windows Python 3.12. Generated the canonical Orient pages and inventory.
- Fixed the isolated dangling-link test fixture to include three evidence documents already referenced by existing Orient prose. All original assertions remain; no runtime behavior changed.

## Verified
- Windows documentation suites `test_orient` and `test_review_registry`: 16 tests passed after the fixture correction. The initial missing-fixture failure is resolved; expected DANGLING output inside negative tests is not a live-project failure.
- Published Orient strict check passed, with no pending reviews or dangling references. Only the new navigation section was marked reviewed.
- Standalone link verification covered 83 local links in root README, Orient README and the manifest; no missing paths or anchors.
- Migration tables: 363 enumerated source/resource files, 288 proposed paths, 4,600 static import/path/file-reference candidates at this snapshot; no target collisions or source parse failures. Counts are bounded static inventory, not runtime dependency completeness. Final refresh/check follows this note so it is included in Orient.
- A raw SHA256 comparison of 279 production source/launcher/UI files outside documentation tooling found them unchanged. This is a bounded source check, not a checksum claim about every personal-state or generated file.
- No compatibility spike, runtime regression, inference, voice, guest repair or relocation test was run in this documentation pass. Cole's timed six-question usability acceptance remains to be observed.

## Open / next
- Code implementation needs a separate instruction. S0b still requires supported-runtime package-name preflight, external consumer discovery, compatibility/import identity experiment and semantic baselines.
- Resolve retained witness fixtures and other structured resources before moving consumers. Preserve package exports, Nova_Created routing, root bootstrap, host/guest provisioning and voice-environment reconstruction.
- Optional later choices: general_tools -> tools, personal-data consolidation, nested memory database investigation, and latency/policy work. No functional layout disagreement remains.

## For Claude and Cole
Claude's `2026-11-04_0817_Claude_FindItFastNavigation.md` records its part. Its earlier fixture-failure report describes the state before Codex's test-fixture correction; all 16 documentation tests now pass. Historical rename notes are preserved; use the current manifest rather than the superseded 0110 layout. Edit the navigation source, not generated README output, and refresh/check the two inventories after source changes.
