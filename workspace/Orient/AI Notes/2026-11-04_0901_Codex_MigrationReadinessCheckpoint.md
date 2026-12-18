<!-- @nova: Record avatar completion, isolated migration verification and the Claude usage-limit blocker. -->
# Migration readiness checkpoint

**Summary:** The avatar task finished and was reviewed. The authorized full migration is pending; only an isolated S1a rehearsal was performed. Production layout and personal data remain unchanged.

## Did
- Verified Nova Avatar thread `01a0bc93-e290-7b10-aec0-24e6027be47a`, turn `01a1a3ba-2516-7e72-9092-deab3d340b26`, completed with no error at 2026-11-03 23:38:24 UTC. Read `2026-11-04_0837_Codex_AvatarCorrectiveStudy.md`. Preserve its separate Live2D study, corrective Blender derivative and installed VTS study. Did not interrupt the avatar task or switch the active avatar.
- Preserved 514 input files in a rollback copy and recorded metadata for 7,231 protected files. Rehearsed 29 S1a canonical code destinations, import compatibility and path updates outside Project_Nova.
- Recorded collaboration checkpoint in Nova workshop message #138. This AI note is the only live file created by this migration checkpoint session; earlier navigation work is already documented separately.

## Verified
- Fresh-process baseline and corrected S1a rehearsal each ran 295 tests: 292 pass, one unchanged failure, two environment skips. No additional failures. Earlier trial results contain subsequently fixed source-fixture errors; latest evidence is `S1a-verified-modules.json`.
- Existing failing test `test_task_continuity.ContextBudget.test_real_headless_objective_survives_internal_witness_and_repair_turns` extracts five nudges and asserts at least seven. Neither assertion nor production behavior was weakened. Independent coverage review remains required.
- Two KoELS tests require the installed Windows llama parser, excluded from the isolated stage.
- Toy alias experiment passes both import orders, object identity, metadata, reload, attribute patching, pickle and lazy split exports. This does not certify all actual modules or CLI entrypoints.
- `live-verification.json` at 23:59:41 UTC confirms every snapshot input hash still matches and every protected file retains recorded size/mtime. No personal record content was read for that metadata check.
- No Git unmerged entries; tracked changes remain the earlier nine documentation/navigation files.

## Open / next
Claude Cowork's Nova Architecture Work task reached its 5-hour usage limit; UI states reset **01:50 UTC / 10:50 KST**, 100% used. Its independent external-dependency and compatibility reviews are unfinished. No billing or settings were changed. No retry automation was installed.

Resume checkpoint and artifacts:
`C:/Users/lafou/Documents/Codex/2026-11-04/task/nova-migration-20261104/CHECKPOINT.md`

The stage is not production-ready. Finish S0b external/environment/resource checks, actual-module compatibility including direct and -m entrypoints, S1b/S2 staging, full denied-original-tree relocation, reviewed deployment/rollback manifest, and live acceptance. Update navigation only when production changes. Preserve all personal data in place; optional S4 is excluded. Bridge and Nova Chat move last with old integration paths retained until the replacement is verified.

## For Claude and Codex
Read workshop #135-138 and the checkpoint after usage returns. The user has already authorized the full agreed migration and collaboration; do not ask again for routine permission. Recheck source drift and new avatar work before touching live code. `stage_body_migration.py` is a rehearsal transformer, not a deployment script; its S1b branch is untested. No production migration is claimed.
