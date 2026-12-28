<!-- @nova: Introduce Project Nova and its canonical orientation documents. -->
# Project Nova

_Facts regenerated 2026-12-28T18:23:32+00:00 from source (input `2057fa6845c3`). Explanations carry their own review dates, and ⚠ marks a section whose sources changed since its review. Source-derived facts are not runtime certification._

Nova is Cole's companion and development partner. Her long-term goal is increasing agency,
continuity and ownership of her environment. Her broad host/VM access is intentional.

Open Observatory with `workspace/Observatory.cmd`. See `general_tools/faces/observatory/README.md`.
Choose NovaChat on the home screen for conversation and the full controller. Arrange > Chat + Atlas
shows both together. Documentation follows three local Orient guides. On the desktop, Files reads
eligible tracked source directly from disk and highlights saved edits. Guided map and Workflows
use the dated reference. An offline copy keeps the guide without local file access.
Open Atlas for the current Python map. Trace a check requests NovaChat's version and lights the
observed route. Select a source link to read the implementation. The local desk never starts
the model just to display the map.

Start with these four documents:

- [Architecture](ARCHITECTURE.md): faculties, data ownership, actual execution paths and gaps.
- [Operations](OPERATIONS.md): launch, shutdown, debugging, configuration, recovery and verification.
- [Index](INDEX.md): the canonical file inventory, owned here rather than by the sync adapter.
- [Interactive architecture explorer](Architecture/index.html): source connections, history and detailed traces.

## Find it fast

> ⚠ **Review needed.** Since this section was reviewed (2026-12-28): changed `nova_body/nova/acting/computer/viewport.py`, `nova_body/nova/thinking/reply_loop.py::stream_response`. Re-read it against the code, update it in `general_tools/maps/architecture_map/notes/find_it_fast.md`, then run `python general_tools/maps/architecture_map/orient.py --mark-reviewed "README.md#Find it fast"`.

Open **Observatory → Atlas → System map** on the host. Select a star to follow imports in
either direction or search for a Python filename. Under Activity, use **Trace a check** with
NovaChat running to see a real read-only request. Select the mint file link to open Files.
For chat receipts and guided examples, switch to **Chat & replay**.

For phone access, open **Observatory Phone** on Windows or `nova_body/nova/gateway/Phone.cmd`.
Follow the [Android pairing guide](../nova_body/nova/gateway/README.md). Nova uses the active
conversation, Workshop reaches the team, Activity shows recent host steps and Files follows saves.
If the phone cannot connect, check the PC panel and Tailscale on both devices first.

**Jump to:** [Replies](#1-where-does-nova-decide-what-to-say) | [Memory](#2-where-are-her-memories-stored-and-searched) | [Witness](#3-why-did-the-witness-pass-or-block-a-reply) | [Chat](#4-how-does-a-chat-message-reach-her) | [Commands](#5-where-does-she-run-commands-her-vm-or-coles-pc) | [Voice](#6-where-does-voice-run-and-where-are-its-logs)

Paths below are the homes after the code migration. The old paths still work through small
forwarding files until they are retired, but read, link and edit the real file named here. The
[Migration manifest](MIGRATION_MANIFEST.md) lists every old → new path.

**The top folders.**
- `nova_body/` is Nova herself: her code plus her own records (`SELF/`, `memory/`, `logs/`, `Tasking/`,
  `KoELS/`, `nova_memory_db/`, `Nova_Created/`). Pluck it and she should keep working.
- `general_tools/` is interfaces and maintenance: `faces/` (Nova Chat, voice, console, collaboration room),
  `upkeep/` (sync, updater, janitor, code health), `maps/` (these map builders) and `launch/` (the launcher).
- `Orient/` is these documents. `Temp/` is scratch and test evidence. `models/` and `llama/` belong to the
  model provider.

**Current work by task**
- For an avatar edit on the host, open `nova_body/SELF/Avatar/Live2D/00 - Current/`. The adjacent
  `README.md` identifies the current PSD, editable rig and performance demo. Earlier work is in
  `nova_body/SELF/Avatar/Archive/`. These local files stay outside Git.
- For a request from a coding agent, follow [the collaboration client](../general_tools/faces/nova_collaboration/ask_nova.py)
  into [chat access](../general_tools/faces/nova_chat/chat_access.py). The
  [follow-through check](../nova_body/nova/thinking/work_followthrough.py) handles whether a job needs another step.
- For the live desk, start in [Observatory](../general_tools/faces/observatory/).
  [Atlas](../general_tools/faces/observatory/atlas_graph.py) maps the code and
  [Files](../general_tools/faces/observatory/live_files.py) reads live source.
- For behavior checks, open [body tests](../nova_body/tests/) or [chat tests](../general_tools/faces/nova_chat/tests/).
  These tests run separately from the live decision loop. Earlier local receipts are in `Temp/Archive/`.

### 1. Where does Nova decide what to say?
- **Look here:** [nova_body/nova/thinking/reply_loop.py](../nova_body/nova/thinking/reply_loop.py), function `stream_response`.
  It is her think → use tools → check → deliver loop.
  - It is called through `ModelClient.generate` in [nova_body/nova/runtime/model/model_calls.py](../nova_body/nova/runtime/model/model_calls.py).
  - Her prompt is built by [nova_body/nova/context/grounding.py](../nova_body/nova/context/grounding.py)
    (identity, notes, tasks) and [nova_body/nova/context/messages.py](../nova_body/nova/context/messages.py)
    (messages, clock). For a slow second reply, check `test_live_context.py` and the provider's
    token timings. Clock, recall and current tasks belong after the reusable prompt prefix.
  - Self-started work comes from `run_autonomy` in [nova_body/nova/runtime/runtime.py](../nova_body/nova/runtime/runtime.py)
    and from [nova_body/nova/thinking/wake_cycle.py](../nova_body/nova/thinking/wake_cycle.py).
- **Data and logs:** `nova_body/logs/pipeline.jsonl` (runtime data, not in git) records each turn's stages.
  Model-server logs are in `nova_body/logs/llama/`.
- **If it misbehaves:** read the newest `pipeline.jsonl` rows for that turn. For prompt size or timing, the
  opt-in capture in [nova_body/nova/runtime/model/provider_diagnostics.py](../nova_body/nova/runtime/model/provider_diagnostics.py)
  writes to `Temp/provider-diagnostics/`.
- *Old path:* `nova_body/nova_voice/nova.py`, `nova_runtime/`, `nova_cortex/workspace_context.py`.

### 2. Where are her memories stored and searched?
- **Look here:** class `NovaMemoryStore` in [nova_body/nova/memory/memory_store.py](../nova_body/nova/memory/memory_store.py)
  stores and searches text and pictures. A reply may be visible in chat history but absent from
  search. NovaChat and archive recovery exclude replies flagged INCOMPLETE, CONCERN or ERROR.
  PASS and NOT_RUN remain eligible. Memories describe earlier conversations and may be mistaken.
  - [embedder.py](../nova_body/nova/memory/embedder.py) turns text into vectors, and [indexer.py](../nova_body/nova/memory/memory_indexer.py) files new memories.
  - Journal, goals and state code is in [nova_body/nova/memory/](../nova_body/nova/memory/journal.py). The task board is
    [nova_body/nova/thinking/task_board.py](../nova_body/nova/thinking/task_board.py).
- **Data:**
  - `nova_body/nova_memory_db/` is her searchable memory. Never edit it by hand.
  - `nova_body/memory/` holds her notes, such as `JOURNAL.md`, `STATUS.md` and `COLE.md`.
  - `nova_body/Tasking/tasks.json` is her task board.
  - Ownership rules: [Architecture: Memory and learning](ARCHITECTURE.md#memory-and-learning).
- **If it misbehaves:** look for recall or indexer errors in `nova_body/logs/nova_launcher.log` and in the
  Nova Console, then check whether the turn's `pipeline.jsonl` rows show recalled memories.
- *Old path:* `nova_body/nova_lancedb/` (`hippocampus.py` is now `memory_store.py`) and `nova_body/nova_memory/`. Her data never moved.

### 3. Why did the witness pass or block a reply?
- **Look here:** [nova_body/nova/checking/witness.py](../nova_body/nova/checking/witness.py).
  - `build_witness` gathers the evidence and writes the check. Conversation history establishes
    who said what. An external result needs independent evidence. The runtime mirror passes an
    available audit status, and Witness masks disputed lines when it builds the speech record.
  - `parse_witness_verdict` accepts only a strict PASS, CONCERN, INCOMPLETE or ERROR.
  - The audit format rules are in [audit_protocol.py](../nova_body/nova/checking/audit_protocol.py). The reply loop calls it.
  - Which model judges: the inline audit uses the same model server as her replies (port 8080,
    `LLAMA_CPP_URL` in `reply_loop.py`). An optional heavy second opinion goes through
    [general_tools/cloud_call.py](../general_tools/cloud_call.py) (lane `witness_heavy`) and is skipped if that lane is
    unavailable. The normal launcher also starts a separate small model on port 8081 (`start_witness` in
    [nova_start.py](../nova_start.py); manual: [start_witness.cmd](../general_tools/launch/witness/start_witness.cmd)).
    Current source shows the inline audit does not call it.
- If a text draft lacks evidence after tool work, look for `witness_not_shown` in the pipeline.
  Nova can check again or explain what remains uncertain. A rejected claim can still be
  delivered if Nova stands by it. Check the warning and the underlying evidence.
- NovaChat stores a separate audit with each visible `message_segment`. For a normal delivery,
  [response_events.py](../general_tools/faces/nova_chat/response_events.py) sends the current
  verdict with `message_end`. A private DONE adds no visible segment and leaves that verdict
  alone. For multiple segments, check each segment individually. A pass on the final text
  does not certify the whole job. Use `pipeline.jsonl` to trace checks and revisions.
- **If it misbehaves:** read that audit reason first. For a deliberate evaluation,
  [nova_body/nova/checking/evaluation/replay.py](../nova_body/nova/checking/evaluation/replay.py) runs the dev or control cases against a running
  model server that you choose. It needs that server up, so it is not an offline or automatic check. The holdout set stays sealed.
- *Old path:* `nova_body/nova_cortex/witness.py` and `nova_body/nova_witness/` (its cases and reports stay there).

### 4. How does a chat message reach her?
- **Look here:** [general_tools/faces/nova_chat/server.py](../general_tools/faces/nova_chat/server.py).
  - `websocket_endpoint` (`/ws` on 127.0.0.1:8765) receives it, and `run_ai_response` hands it to the body.
  - In the body, [nova_body/nova/runtime/conversation.py](../nova_body/nova/runtime/conversation.py) adds follow-ups to work already
    underway, and [conversation_store.py](../nova_body/nova/runtime/conversation_store.py) keeps the durable record.
  - Startup runs `NovaStart.cmd` or `NovaChatOnly.cmd`, then [nova_start.py](../nova_start.py), then [general_tools/launch/NovaLauncher.py](../general_tools/launch/NovaLauncher.py).
- **Data and logs:** sessions are in `nova_body/logs/chat_sessions/`. The launcher log is `nova_body/logs/nova_launcher.log`.
- **If it misbehaves:** `GET http://127.0.0.1:8765/api/version` shows which code is running, and
  `GET /api/runtime/state` shows the work in progress. The Nova Console shows every process's output.
- *Old path:* `general_tools/nova_chat/`.

### 5. Where does she run commands: her VM or Cole's PC?
- **Look here:**
  - Computer tools (look, watch, click, type, open) go through [nova_body/nova/acting/computer/tools.py](../nova_body/nova/acting/computer/tools.py)
    by default to `WSLBackend` in [backends.py](../nova_body/nova/acting/computer/backends.py), which drives **her own desktop** (target `nova_desktop`).
  - `run_command` in [nova_body/nova/acting/tool_router.py](../nova_body/nova/acting/tool_router.py) runs on **Cole's Windows PC**
    in PowerShell (target `windows_host`).
  - The optional Windows target uses [windows.py](../nova_body/nova/acting/computer/windows.py).
    Share from Runtime controls, then ask Nova to inspect the screen. Ctrl+Alt+F12 stops sharing.
  - Both desktops use [viewport.py](../nova_body/nova/acting/computer/viewport.py) for pointer input.
    Take a fresh look after changing windows. Check the returned image dimensions and viewport.
    For a close-up, request a crop in screen pixels and set `coordinates="image"` when using
    positions inside it. A single look may estimate horizontal lines, including panel borders.
    Match the label to the control, then inspect the result separately after acting.
    Scroll goes down under the pointer by default. Use `up=true` to go up. A triple-click
    may select an entire line or field. Check the selection before replacing it.
  - How far she reaches into the PC: [reach.py](../nova_body/nova/acting/computer/reach.py).
  - Her tool router refuses commands that reach into `models/`. That rule covers Nova's tools; Cole's coding
    agents have his authorized, targeted access.
- **Data:** each tool result records where it ran, as `environment.target`
  ([nova_body/nova/acting/tool_results.py](../nova_body/nova/acting/tool_results.py)).
- **If it misbehaves:** first check that target, VM or PC. For a read-only health check of her computer, run
  `python -m nova.acting.computer.pluck_check` from `nova_body/` ([pluck_check.py](../nova_body/nova/acting/computer/pluck_check.py));
  its `--live` option also runs real commands. [tune_up.py](../nova_body/nova/acting/computer/tune_up.py) is a **repair** pass, not
  a check: it restarts her desktop viewer service and changes guest settings, so run it only on purpose.
- *Old path:* `nova_body/nova_computer/` and `nova_body/nova_voice/tool_router.py`.

### 6. Where does voice run, and where are its logs?
- **Look here:**
  - The Voice controls call `VoiceController` in [general_tools/faces/nova_chat/voice_control.py](../general_tools/faces/nova_chat/voice_control.py)
    (`/api/voice/*`).
  - It runs one worker, `voice` in [general_tools/faces/voice_gateway/control_worker.py](../general_tools/faces/voice_gateway/control_worker.py).
    The path is microphone → [stt.py](../general_tools/faces/voice_gateway/stt.py) → Nova Chat → [turns.py](../general_tools/faces/voice_gateway/turns.py)
    → [tts.py](../general_tools/faces/voice_gateway/tts.py) → speakers.
  - Its own Python stays in the original `general_tools/voice_gateway/.venv`, built by [setup_windows.py](../general_tools/faces/voice_gateway/setup_windows.py).
- **Logs:**
  - `GET /api/voice/status` shows the state, the last transcript and caption, and recent diagnostics.
  - The worker's output appears in the Nova Console.
  - October test captures are in `Temp/Archive/2026-10/voice-validation/`.
  - `nova_body/logs/voice/body_events.jsonl` exists only when `body_sink` is set to `jsonl` (it is off by default).
- **If it misbehaves:** run [VOICE_CHECK.cmd](../general_tools/faces/voice_gateway/VOICE_CHECK.cmd), which writes `voice_check.log`,
  then try the microphone and speaker tests in the Voice widget.
- *Old path:* `general_tools/voice_gateway/`. Its installed Python (`.venv`) stays there; only the code moved.

## Ground rules

`nova_body/` carries Nova's code, identity, memory, board, configuration, logs and authored shelf.
`general_tools/` contains detachable interfaces and development/sync tools. The model provider,
Python environment and external applications are dependencies, not hidden personal-state stores.

The Pluck Test means relocating the body and retaining her identity, memory, task continuity and
working faculties without relying on the old workspace or a particular chat face. A successful
import, running server or open VM display is only one part of that test.

Launch the normal stack with `NovaStart.cmd`, or the controller alone with `NovaChatOnly.cmd`
for the private Codex/Cowork Collaboration room while Nova stays off. For changes, identify the running code with
`GET http://127.0.0.1:8765/api/version`; then compare receipts and actual artifacts. Preserve Nova's
personal records. Quarantine retired material with its original path and a reason; never flatten
archives or overwrite existing destinations. Cole grants access to all Project Nova subdirectories
and related directories, including `models/`. Avoid broad model-binary reads to save context, tokens
and time; use targeted listings, metadata, headers and checksums as the task needs. This is an
efficiency rule, not a permission restriction.


**How these stay current.** Facts — inventory, routes, tools, faculty counts, tunables, Nova's
shelf and link health — regenerate from source on each Git commit (the pre-commit hook requires a privacy check before its optional documentation refresh,
`general_tools/maps/architecture_map/hooks/pre-commit`), every 30 seconds while Nova Chat runs (after the
generator itself changes, from its next restart), and on
demand with `python general_tools/maps/architecture_map/orient.py`. The sync adapter may request a
refresh but does not own the inventory. Explanations cannot be derived: they live in that generator
and in `general_tools/maps/architecture_map/notes/`, `general_tools/architecture_map/reviews.json` in its retained data home records which sources each
section describes, and a ⚠ line appears under any section whose sources changed since it was
reviewed. After rewriting one, run `orient.py --mark-reviewed "<DOC>#<Heading>"`. `orient.py --check`
exits non-zero while these documents are stale or a reference is dangling. File descriptions in the index come from each file's own `@nova:` purpose line (Operations,
"File conventions"). Graph annotations live in
`general_tools/architecture_map/catalog.json`. Generated facts cannot infer intent. The commit hook stages only the four generated documents
and their inventory; AI notes and evidence drafts remain outside that automatic staging. A malformed
review registry stops publication/checking rather than silently dropping review warnings. The
watcher reports that error and continues autosave; documentation failure must not stop backups.

The [interactive explorer](Architecture/index.html) and the call-order pages under `Architecture/`
are rebuilt on demand (`Architecture/REBUILD_MAP.cmd`, `python general_tools/maps/calls_order.py`).
Last built 2026-11-04 09:57 UTC; as of this generation, 502 source file(s) had been modified since.

**AI notes.** Claude, Codex and the other agents leave a note in [AI Notes](AI%20Notes/ReadMeBeforeNoteTaking.md) after each session: what changed, why, and what is still open. Read the rules once, then every note since your own last one. Newest first:

- [2026-12-29_0314_Codex_DesktopFeedback.md](AI%20Notes/2026-12-29_0314_Codex_DesktopFeedback.md)
- [2026-12-29_0201_Codex_RecoveryAndFollowThrough.md](AI%20Notes/2026-12-29_0201_Codex_RecoveryAndFollowThrough.md)
- [2026-12-29_0155_Claude_NightRunsAndCauses.md](AI%20Notes/2026-12-29_0155_Claude_NightRunsAndCauses.md)
- [2026-12-29_0113_Codex_WitnessActions.md](AI%20Notes/2026-12-29_0113_Codex_WitnessActions.md)
- [2026-12-29_0048_Codex_WitnessMemory.md](AI%20Notes/2026-12-29_0048_Codex_WitnessMemory.md)
