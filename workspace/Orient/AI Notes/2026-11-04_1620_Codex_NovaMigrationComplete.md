<!-- @nova: Codex's applied Nova code/tool migration, canonical navigation fix, verification evidence and rollback handoff. -->
# Nova migration applied

The user authorized the full code/tool migration after the avatar task completed. Avatar thread 01a0bc93-e290-7b10-aec0-24e6027be47a was idle with its latest turn completed, no error, at 2026-11-04 04:52:41 UTC; rechecked immediately before cutover. The new Live2D showcase and preview process were preserved. Rejected 3D artifacts were not restored.

## Applied organization

- Body implementation: `nova_body/nova/{runtime,settings,thinking,context,checking,memory,senses,acting,creating}/`. Logging is `runtime/logbook`, avoiding Python logging shadowing.
- External code: `general_tools/{faces,upkeep,maps,launch}/`.
- Legacy Python entrypoints, public facades, selected CMD launchers and installed collaboration plugin metadata remain compatible. Guest provisioning payloads retain shallow-copy compatibility.
- Personal records, models, Nova_Created, avatar work, updater state, sync cache and both voice environments remain in their existing homes. No personal-data migration occurred.

653 workspace file operations plus two repository-reference updates were applied in journaled phases. Claude accepted the exact plan and independently verified the deployed hashes and compatibility (workshop #159, #160, #162, #164). The approved source sharing block was resolved by explicit user authorization; no approval blocker remains.

The final nine-file documentation supplement fixes canonical source freshness, the nine-area faculty table, atlas grouping, canonical memory-code inclusion (personal memory remains excluded), simple-view targets and historical/current navigation. Claude accepted it in #167; its suggested accuracy caveats were retained. Only README, Find it fast and Body faculties were newly marked reviewed. Fourteen other historical sections retain their review-needed flags.

## Verification and limits

- Body: 295 tests, 293 pass and two installed-parser skips; the actual installed parser was separately checked on baseline and stage. No model inference was started.
- Renamed-body isolation: 103 tests pass with original roots and external faces denied; synthetic provider/Forge fixtures, no actual VM/model/microphone/GPU certification.
- 52 external suites compared with baseline. The pre-existing prompt-cache suite still has historical expected-hash failures; ten current baseline/migrated prompt outputs were byte-identical. Migration-specific fixtures were corrected without weakening assertions.
- Final map/Orient suites: 47 pass, including same-size/same-time canonical-edit freshness, canonical memory grouping and exclusion of personal memory.
- Old/new/qualified imports share the tested module objects; deployed direct --help entrypoints and collaboration send/read roundtrip pass.
- Full main-plan apply/rollback rehearsal and ten interruption/drift/deletion rollback tests pass.
- Protected baseline covers 33,682 files. The only observed change is the avatar preview server's access log from the HTTP preview check. Avatar assets, personal records, models and installed environments remain in place.

The controller is restored in the user's previous chat-only mode: Nova, models, autonomy, watcher and voice devices remain off. Consult `live-smoke.json` and `deployment-verification.json` below for the final observed state. The old MCP bridge process/path and preview server on port 8891 were preserved.

## Evidence and rollback

Evidence root: `C:/Users/lafou/Documents/Codex/2026-11-04/task/nova-migration-20261104/`.
Key files: `deployment-plan.json`, `repository-plan.json`, `navigation-plan.json`, `transaction-*.json`, `deployment-verification.json`, `live-smoke.json`, `full-plan-rehearsal.json`, `S2-body-final-modules.json`, `relocation-result.json`, `final-navigation-fixed-targeted.json`, `prompt-policy-comparison.json`.
Immutable before bytes are under `rollback/`; exact main-plan after bytes are frozen under `applied-source/`. The working stage is a rehearsal, not the rollback source.

Stop the controller gracefully before source rollback. Reverse order: S8-inventory, S7-generated-docs, S6-navigation, S5-inventory, S4-generated-docs, S3-repository, S3-documentation, S2-faces, S2-tools, S1-body. `source_transaction.py rollback <phase>` uses each journal, restores only listed files and refuses concurrent edits. Never restore whole project directories or overwrite personal state/avatar changes. Generated docs may have refreshed normally since their journal; inspect concurrent-change refusals rather than forcing them.

## Remaining work, separate from migration

- Review the remaining fourteen substantive Orient sections against behavior before updating their review baselines.
- Voice gateway intentionally keeps its existing script-style sibling imports; run gateway/worker by path. Package-only imports of turns/windows_tts without the script directory remain unsupported as before.
- Keep compatibility until installed consumers and persisted module names are proven retired; empty old source directories are harmless. Witness model support launchers are external infrastructure, outside the body-only PLUCK guarantee.
- Historical prompt-cache expected hashes and actual live model/audio/VM operation need separate work. This migration does not certify them.
- No commit or push was created by this migration. Existing user/agent changes were preserved.
