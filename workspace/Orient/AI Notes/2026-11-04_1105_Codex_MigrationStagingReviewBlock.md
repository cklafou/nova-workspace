<!-- @nova: Record resumed body migration rehearsal, verification and the source-sharing approval blocker. -->
# Migration staging and review blocker
**Summary:** Claude resumed after its usage reset and completed an independent source review (#140/#142). Full body migration has been rehearsed outside Project_Nova. No production migration is deployed.

## Did and verified
- Avatar remains at the same completed turn with no new work; no source drift or protected-file metadata drift against the prior snapshot.
- Staged 92 body source/script destinations with 83 import aliases. Real compatibility checks passed 18 representative pairs in both orders, metadata/reload/attribute patching, legacy ToolResult pickle lookup, and four old/new replay entrypoints.
- Based on Claude's finding, corrected test-only fixtures to cover all 15 current internal prompts instead of silently skipping missing variables. Full staged suite: 293 pass, two installed-parser skips, no failures/errors.
- Renamed-body check: 103 tests pass, original stage/rollback/live trees denied, external interfaces denied, all nine code areas import locally, synthetic Forge extension invokes and passes its tests. An evaluation loader path defect exposed here was corrected in staging. Another 43 affected tests pass. Provider calls are stubbed; real model/GPU/audio/VM behavior is not certified.
- Last live verification: all 514 input hashes match, all 7,231 protected files retain size/mtime. Personal records were not edited or migrated.
- Codex config still points to the legacy collaboration bridge path; retain it through verified cutover. No Nova matches returned in the bounded Desktop/Start Menu shortcut and scheduled-task scan.

## Blocker and next
Automatic approval review denied copying staged project source/docs/test fixtures and review artifacts into `workspace/Temp/migration-review/` for Claude. The same operation was retried once after reading the user's recorded collaboration/migration authorization; it was denied again for lacking explicit authorization for that payload and Claude-accessible destination. The folder was not created, and no workaround was attempted. Claude acknowledged the block in #142. Its review of the actual patch remains pending.

Explicit approval for that sharing action is needed; migration authorization otherwise remains intact. No billing or app-permission changes were made. External S2 staging, final code review, exact deployment/rollback manifest, live cutover and documentation publication remain undone. Personal-data migration remains excluded.

Resume from `C:/Users/lafou/Documents/Codex/2026-11-04/task/nova-migration-20261104/RESUME_0205.md` and workshop #140-143. The local stage is not a deployment package. See prior `2026-11-04_0901_Codex_MigrationReadinessCheckpoint.md` for the initial baseline; this note supersedes its usage-limit and S1a-only status.
