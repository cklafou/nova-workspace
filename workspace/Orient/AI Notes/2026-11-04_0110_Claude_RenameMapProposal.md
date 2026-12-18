<!-- @nova: Proposed plain-English reorganization of nova_body and general_tools (old → new map) awaiting Cole's approval; nothing has moved. -->
# Nova rename map — PROPOSAL (2026-11-04, Claude) — nothing has moved yet

**Rules:**
- Name by job, in plain English.
- Code folders hold only code; everything Nova writes goes under `nova_body/data/`. Her data stays inside her body, so PLUCK still holds.
- Each folder has at most about 10 items and a one-screen `README.md`.
- `START_HERE.md` at the top is the single map.
- `models/` and `llama/` are untouched.

## New layout at a glance
```
START_HERE.md            one page: what Nova is, what each folder does, which button to press
NovaStart.cmd  NovaChatOnly.cmd  StopNova.cmd  TestPluck.cmd     (the buttons)
nova_body/               HER. Pluck this folder and she still works
  core/        keeps her alive: runtime, model server control, work queue, crash recovery, settings, logging
  thinking/    how she answers and decides: reply loop, conversation, wake cycle, task board, context
  checking/    witness + integrity checks, and witness_tests/
  memory/      long-term memory (store, search, indexer), journal, goals
  senses/      clock, eyes, sight, presence, touch, web
  acting/      her computer (desktop, hands, reach), tool router
  creating/    imagination, palette, curiosity toy, forge
  skills/      KoELS specialists
  identity/    avatar, portrait, feelings map (was SELF)
  data/        everything she WRITES: notes, tasks, memory DB, logs, state, settings files
  her_work/    her own projects (was Nova_Created)
  tests/
tools/                   NOT her: windows people look through, and upkeep
  faces/       chat app, voice, console, AI collaboration room
  upkeep/      sync/backup, model updater, janitor, code-health audits
  maps/        generators for Orient and the architecture map
  launch/      launcher scripts
Orient/  Temp/  _admin/  models/  llama/      (unchanged)
```

## Folders: old → new
| Now | Becomes | Why it confused |
|---|---|---|
| `nova_body/nova_voice/` | split: `thinking/` + `acting/` | It's her brain and tool router, not voice |
| `nova_body/nova_runtime/` | split: `core/` + `thinking/` | Mixes life support with conversation |
| `nova_body/nova_cortex/` | split: `thinking/` + `checking/` | Brain metaphor hides what's inside |
| `nova_body/nova_lancedb/` + `nova_memory/` | `memory/` | Four memory places become one code folder |
| `nova_body/memory/` (34 files) + `Tasking/` + `nova_memory_db/` + `logs/` + `nova_config.json` + `nova_status.json` | `data/notes/`, `data/tasks/`, `data/memory_db/`, `data/logs/`, `data/` | Data mixed in with code |
| `nova_body/nova_logs/` | `core/logging/` | Code, separate from `logs/` data |
| `nova_body/nova_witness/` | `checking/witness_tests/` | It was the witness's *tests*, not the witness |
| `nova_body/nova_config/` + `nova_cortex/tunables.py` + `nova_paths.py` | `core/settings/` | Settings were in three places |
| `nova_body/nova_computer/` | `acting/computer/` | — |
| `nova_body/nova_senses/` | `senses/` | Prefix only |
| `nova_body/nova_imagination/` + `nova_play/` + `nova_forge/` | `creating/` | Three tiny folders become one |
| `nova_body/KoELS/` | `skills/` | Acronym |
| `nova_body/SELF/` | `identity/` | — |
| `nova_body/Nova_Created/` | `her_work/` (optional) | It contains stray nested `general_tools/`, `nova_body/` and `nova_memory_db/` copies to triage |
| `general_tools/` | `tools/` | "general" says nothing |
| `nova_chat/`, `voice_gateway/`, `nova_console/`, `nova_collaboration/` | `tools/faces/chat/`, `voice/`, `console/`, `collab_room/` | — |
| `nova_sync/`, `nova_updater/`, `janitor.py`, `audit_queue.py` + `audit_scripts.py`, `restructure.py` | `tools/upkeep/sync/`, `model_updater/`, `janitor.py`, `code_health/`, `code_health/path_fixer.py` | — |
| `architecture_map/`, `build_manifest.py`, `calls.py`, `calls_order.py` | `tools/maps/` | Four generators in two places |
| `NovaLauncher.py`, `nova_start.py`, `start_llama_qwen36.cmd` | `tools/launch/` | The cmd file is named for an old model (now Qwen 3.8): check before moving |
| `prompt_cache/` (workspace top) | `nova_body/data/prompt_cache/` | It's data |

## Files whose names mislead (renamed during the move)
| Now | Becomes |
|---|---|
| `nova_voice/nova.py` | `thinking/reply_loop.py` (her main think → act → check → answer loop) |
| `nova_runtime/runtime.py` | `core/runtime.py` (start/stop, life support) |
| `nova_cortex/executive.py` | `thinking/wake_cycle.py` (wake → reflect → decide → act) |
| `nova_cortex/tasking.py` / `task_workspace.py` | `thinking/task_board.py` / `thinking/task_sandbox.py` |
| `nova_cortex/loadout.py` | `thinking/skill_picker.py` |
| `nova_cortex/workspace_context.py` + `nova_runtime/conversation_context.py` | `thinking/prompt_builder.py` (one place builds her prompt) |
| `nova_runtime/transcript_store.py` | `thinking/conversation_log.py` |
| `nova_lancedb/hippocampus.py` / `indexer.py` / `embedder.py` / `backfill.py` | `memory/memory_store.py` / `memory_indexer.py` / `embedder.py` / `memory_backfill.py` |
| `nova_runtime/llama_control.py` / `model_guard.py` / `model_client.py` | `core/model_server.py` / `core/model_guard.py` / `core/model_calls.py` |
| `nova_voice/provider_diagnostics.py` | `core/model_call_diagnostics.py` |
| `nova_chat/transcript.py` | `tools/faces/chat/chat_history.py` |
| `nova_chat/workspace_context.py` | merged into `thinking/prompt_builder.py` (same name as a body file today) |

**Describe before naming:** about 30 files have no description line, so their names can't be checked yet. In nova_chat: `nova_bridge`, `nova_lang`, `orchestrator`, `widget_data`, `context_export`, `launch`, `build_desktop`. In the body: `discourse`, `principals`, `verification`, `operations`, `nova_status`, `proprioception`, `quiet_part_watcher`, `stretch`, `vision`, `session`, `logger`, `retention`, and the `nova_memory/*` files. Also `injector.py` and `cloud_call.py`. Any of these found unused moves to `_admin/Trash/` instead of being renamed.

## How the move happens (after approval)
1. Nova off, voice off, Codex not editing; one batch per folder.
2. A script moves files with `git mv` (run by Codex or Cole, since I never run git writes) and rewrites every import and path. Old names stay importable through small temporary forwarding modules for one week, then get deleted.
3. After each batch, the full test suite plus `RUN_PLUCK` runs, and Nova Chat start/stop gets a quick check.
4. Also updated: the `.cmd` buttons, `.gitignore`/`.aignore`, watcher/drive/backup exclusions, `nova_paths.py`, Orient generators, AGENTS.md, and the file paths in Nova's own prompts (her notes and identity files).
5. Last: `START_HERE.md`, a one-screen README per folder, and an Orient check that fails if a new file lacks a description or lands in the wrong folder.

## Decisions for Cole
1. Drop the `nova_` prefix inside `nova_body/` (`senses/`, not `nova_senses/`)? **Recommend yes.**
2. Rename `general_tools/` → `tools/`? **Recommend yes.** It touches the launchers, so it goes in its own final batch.
3. Rename her folder `Nova_Created/` → `her_work/`? **Optional.** It's her space and her prompts use the name; ask Nova.
4. Any names above you'd word differently. This is your map, so use your words.
