<!-- @nova: Explain Nova's canonical organization, retained compatibility and data locations, and the evidence required for migration and rollback. -->
# Nova organization and migration

Start with [Find it fast](README.md#find-it-fast) for tasks, [Architecture](ARCHITECTURE.md) for behavior, and [Index](INDEX.md) for individual files. The November 4 Codex/Claude workshop agreed this layout. Historical AI notes remain unchanged; they describe earlier proposals, not the current map.

## Code by responsibility

| Location relative to workspace | What belongs here |
|---|---|
| `nova_body/nova/runtime/` | Lifecycle, work ownership, conversation storage and model connections. Logging code is `runtime/logbook/` so it cannot shadow Python's `logging`. |
| `nova_body/nova/settings/` | Configuration loader and tunables. |
| `nova_body/nova/thinking/` | Reply loop, wake cycle, task board and task staging. |
| `nova_body/nova/context/` | Conversation messages, grounding, budget and request contracts. |
| `nova_body/nova/checking/` | Witness, integrity, verification, audit protocol and evaluation. |
| `nova_body/nova/memory/` | Memory code and lazy retrieval exports. |
| `nova_body/nova/senses/` | Input and perception code. |
| `nova_body/nova/acting/` | Tools, tool results and computer interaction. |
| `nova_body/nova/creating/` | Forge, imagination and curiosity. |
| `general_tools/faces/` | Chat, console, collaboration bridge and voice gateway code. |
| `general_tools/upkeep/` | Sync, updater, janitor and code-health utilities. |
| `general_tools/maps/` | Orient, architecture maps and source inventory tools. |
| `general_tools/launch/` | Launcher code and manual witness model support scripts. |

The physical body directory can be relocated using `NOVA_BODY`; `nova.*` is its stable Python namespace. A body-only relocation check exercises this separation. It does not certify an actual VM, microphone, model, GPU or all third-party integrations.

## What stays where it was

Personal data has not been included in the code migration: memory, tasks, journals, SELF/avatar, models, generated tools, recordings, logs and other owned state stay in place. The Live2D showcase and VTube Studio work are preserved; rejected 3D artifacts are not restored.

Installed voice environments stay at `general_tools/voice_gateway/.venv/` and `general_tools/voice_gateway/voice_lab/.venv/`. Updater state, sync cache, collaboration spool, launcher lock and architecture catalog/review/learning JSON retain their existing data homes. Orient's JSON paths are remapped while original review digests are retained, so changed sections still request review.

Old Python paths are compatibility entries, not places to develop a second implementation. Supported legacy imports resolve to the same canonical module, including mutable globals and retained serialized module names. Old direct scripts and supported `python -m` commands forward to canonical code. The November follow-up supports both package-relative gateway imports and direct worker scripts. Keep both original Windows environments and the audition paths used by the voice lab. Old witness CMD entrypoints forward to `general_tools/launch/witness/`. Those model-support launchers are external infrastructure and are not part of the body-only PLUCK guarantee. Guest provisioning payloads remain compatible with shallow guest copies. The installed collaboration plugin retains its old metadata/commands and bridge entrypoint until a separate installed-plugin cutover is verified.

## December compatibility review

The current import report is in [Calls_Master_Index.md](Architecture/Calls_Master_Index.md).
It scans canonical modules. Older October body package reports and the standalone June Drive
checksum cache went to the local December 19 archive. The publisher compares fresh remote
listings against content. Keep both Python alias registries, the public entry scripts,
guest provisioning files, plugin payloads and witness fixtures. A missing static import
cannot rule out a persisted module name, installed command or external caller.
The inventory includes the migration scanner and its legacy entry point.

## Exact inventories and checks

- [File inventory](migration_manifest.tsv) lists current canonical files, compatibility entries, retained resources and any remaining proposals.
- [Dependency candidates](migration_dependencies.tsv) lists static imports and path couplings with source line numbers. These are review candidates, not a complete runtime graph.
- [Inventory generator](../general_tools/maps/architecture_map/migration_inventory.py) checks documentation by default. `--write` atomically refreshes the two TSVs without importing Nova.

`canonical` identifies an implementation to edit; `compatibility` forwards to it; `compatibility-mirror` is a retained matching payload; `retain` stays in place; `retain-review` requires an ownership/resource decision before any later move. Namespace-only package facades point to a directory. Structured JSON/YAML contents are metadata-only in the inventory. Normalized hashes ignore line endings and sync timestamps; deployment uses separate raw SHA-256 hashes.

## Deployment and rollback record

The exact machine-local plan, immutable source backups, per-phase journals and test evidence are under `C:/Users/lafou/Documents/Codex/2026-11-04/task/nova-migration-20261104/`. Consult the latest Codex migration completion note in [AI Notes](AI%20Notes/) for the actual deployment outcome; this document alone is not proof that a phase ran.

The cutover order is body, external tools, then chat/console/collaboration, with the controller stopped. Every file is checked against its expected input hash before changing it; new code is installed before compatibility entrypoints and source removals. Runtime resumes in its previous chat-only mode. Personal data is never restored from source backups.

Rollback uses the corresponding phase journal in reverse phase order. It restores only listed source inputs, removes only newly created matching files and refuses to overwrite concurrent edits. Do not run a wholesale directory restore or overwrite avatar changes. Retire compatibility only after installed entrypoints, extensions, command-line consumers and persisted module names have been inventoried and tested.

Staged checks cover body regressions, external-tool fixtures, old/new module identity and command entrypoints, renamed-body isolation, resource-home assertions, guest payload preservation and interrupted-install rollback. Existing historical prompt-cache hash failures must remain visible alongside the baseline; equal baseline/current prompt output is evidence of unchanged prompt behavior, not proof those old expected hashes are correct.
