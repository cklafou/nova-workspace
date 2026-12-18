# Nova architecture — generated source inventory

Generated: 2026-11-04T09:57:11.646135+00:00 · revision `8b5c3c1316908b7d`

Open `index.html` for all three levels. SVGs are overview exports; the explorer and tables contain the complete mapped inventory.

Static imports are dependencies, not execution order. Source-checked seams are reviewed annotations. Unresolved receivers are reported, never guessed.

193 modules · 404 import references · 2357 resolved call sites · 37 reviewed seams.

## Body bootstrap

Namespace, import compatibility registry and body/workspace path resolution.

| Module | Purpose |
|---|---|
| `nova_body/nova/__init__.py` | See declared functions and source references. |
| `nova_body/nova/_legacy.py` | See declared functions and source references. |
| `nova_body/nova_paths.py` | Nova's persistent-state ownership, independent of the face or current directory. NOVA_BODY may name a relocated body directory. NOVA_WORKSPACE identifies the optional surrounding project (tools, authored artifacts, inference launchers). No reads fall back to old workspace-level state: missing body data must not silently select another Nova. |

## Legacy compatibility

Retained old entrypoints and facades; edit the corresponding canonical implementation.

| Module | Purpose |
|---|---|
| `nova_body/nova_computer/__init__.py` | See declared functions and source references. |
| `nova_body/nova_computer/backends.py` | See declared functions and source references. |
| `nova_body/nova_computer/computer.py` | See declared functions and source references. |
| `nova_body/nova_computer/first_boot.py` | See declared functions and source references. |
| `nova_body/nova_computer/hands.py` | See declared functions and source references. |
| `nova_body/nova_computer/pluck_check.py` | See declared functions and source references. |
| `nova_body/nova_computer/provision/vnc_password_guest.py` | Set the VNC password of Nova's desktop and prove it with a real login. Sent by ``set_vnc_password.py`` and run as root inside her WSL computer. The new password arrives on stdin (never on a command line); everything printed is JSON without the password. Steps: 1. Find the password file the running TigerVNC server was started with (default /home/nova/.vnc/passwd), and note whether it already holds this password. 2. Re |
| `nova_body/nova_computer/reach.py` | See declared functions and source references. |
| `nova_body/nova_computer/session.py` | See declared functions and source references. |
| `nova_body/nova_computer/set_vnc_password.py` | See declared functions and source references. |
| `nova_body/nova_computer/toolkit.py` | See declared functions and source references. |
| `nova_body/nova_computer/tools.py` | See declared functions and source references. |
| `nova_body/nova_computer/tune_up.py` | See declared functions and source references. |
| `nova_body/nova_config/__init__.py` | See declared functions and source references. |
| `nova_body/nova_cortex/__init__.py` | Package entry for executive, tasking and context faculties. |
| `nova_body/nova_cortex/audit_protocol.py` | See declared functions and source references. |
| `nova_body/nova_cortex/context_budget.py` | See declared functions and source references. |
| `nova_body/nova_cortex/discourse.py` | See declared functions and source references. |
| `nova_body/nova_cortex/drives.py` | See declared functions and source references. |
| `nova_body/nova_cortex/executive.py` | See declared functions and source references. |
| `nova_body/nova_cortex/integrity.py` | See declared functions and source references. |
| `nova_body/nova_cortex/loadout.py` | See declared functions and source references. |
| `nova_body/nova_cortex/nova_status.py` | See declared functions and source references. |
| `nova_body/nova_cortex/principals.py` | See declared functions and source references. |
| `nova_body/nova_cortex/request_contract.py` | See declared functions and source references. |
| `nova_body/nova_cortex/task_workspace.py` | See declared functions and source references. |
| `nova_body/nova_cortex/tasking.py` | See declared functions and source references. |
| `nova_body/nova_cortex/tunables.py` | See declared functions and source references. |
| `nova_body/nova_cortex/verification.py` | See declared functions and source references. |
| `nova_body/nova_cortex/witness.py` | See declared functions and source references. |
| `nova_body/nova_cortex/workspace_context.py` | See declared functions and source references. |
| `nova_body/nova_forge/__init__.py` | See declared functions and source references. |
| `nova_body/nova_imagination/__init__.py` | See declared functions and source references. |
| `nova_body/nova_imagination/imagination.py` | See declared functions and source references. |
| `nova_body/nova_imagination/palette.py` | See declared functions and source references. |
| `nova_body/nova_lancedb/__init__.py` | Package entry for embedding, storage and background ingestion. |
| `nova_body/nova_lancedb/backfill.py` | See declared functions and source references. |
| `nova_body/nova_lancedb/embedder.py` | See declared functions and source references. |
| `nova_body/nova_lancedb/hippocampus.py` | See declared functions and source references. |
| `nova_body/nova_lancedb/indexer.py` | See declared functions and source references. |
| `nova_body/nova_logs/__init__.py` | See declared functions and source references. |
| `nova_body/nova_logs/logger.py` | See declared functions and source references. |
| `nova_body/nova_logs/retention.py` | See declared functions and source references. |
| `nova_body/nova_memory/__init__.py` | Package entry for journal, goal, state and log-reading helpers, separate from vector memory. |
| `nova_body/nova_memory/goals.py` | See declared functions and source references. |
| `nova_body/nova_memory/journal.py` | See declared functions and source references. |
| `nova_body/nova_memory/log_reader.py` | See declared functions and source references. |
| `nova_body/nova_memory/state.py` | See declared functions and source references. |
| `nova_body/nova_play/__init__.py` | Package entry for curiosity-driven activity. |
| `nova_body/nova_play/curio.py` | See declared functions and source references. |
| `nova_body/nova_runtime/__init__.py` | See declared functions and source references. |
| `nova_body/nova_runtime/__main__.py` | See declared functions and source references. |
| `nova_body/nova_runtime/conversation.py` | See declared functions and source references. |
| `nova_body/nova_runtime/conversation_context.py` | See declared functions and source references. |
| `nova_body/nova_runtime/event_bus.py` | See declared functions and source references. |
| `nova_body/nova_runtime/koels_equip.py` | See declared functions and source references. |
| `nova_body/nova_runtime/llama_control.py` | See declared functions and source references. |
| `nova_body/nova_runtime/model_client.py` | See declared functions and source references. |
| `nova_body/nova_runtime/model_guard.py` | See declared functions and source references. |
| `nova_body/nova_runtime/operations.py` | See declared functions and source references. |
| `nova_body/nova_runtime/recovery.py` | See declared functions and source references. |
| `nova_body/nova_runtime/runtime.py` | See declared functions and source references. |
| `nova_body/nova_runtime/transcript_store.py` | See declared functions and source references. |
| `nova_body/nova_runtime/work_owner.py` | See declared functions and source references. |
| `nova_body/nova_runtime/work_queue.py` | See declared functions and source references. |
| `nova_body/nova_senses/__init__.py` | See declared functions and source references. |
| `nova_body/nova_senses/clock.py` | See declared functions and source references. |
| `nova_body/nova_senses/environment.py` | See declared functions and source references. |
| `nova_body/nova_senses/eyes.py` | See declared functions and source references. |
| `nova_body/nova_senses/presence.py` | See declared functions and source references. |
| `nova_body/nova_senses/proprioception.py` | See declared functions and source references. |
| `nova_body/nova_senses/quiet_part_watcher.py` | See declared functions and source references. |
| `nova_body/nova_senses/sight.py` | See declared functions and source references. |
| `nova_body/nova_senses/stretch.py` | See declared functions and source references. |
| `nova_body/nova_senses/touch.py` | See declared functions and source references. |
| `nova_body/nova_senses/vision.py` | See declared functions and source references. |
| `nova_body/nova_senses/web.py` | See declared functions and source references. |
| `nova_body/nova_voice/__init__.py` | Package boundary for the body-owned model response loop and action dispatcher. |
| `nova_body/nova_voice/nova.py` | See declared functions and source references. |
| `nova_body/nova_voice/provider_diagnostics.py` | See declared functions and source references. |
| `nova_body/nova_voice/tool_result.py` | See declared functions and source references. |
| `nova_body/nova_voice/tool_router.py` | See declared functions and source references. |
| `nova_body/nova_witness/__init__.py` | See declared functions and source references. |
| `nova_body/nova_witness/casekit.py` | See declared functions and source references. |
| `nova_body/nova_witness/controls/build_controls_v1.py` | See declared functions and source references. |
| `nova_body/nova_witness/dev/build_dev_v1.py` | See declared functions and source references. |
| `nova_body/nova_witness/extract_golden.py` | See declared functions and source references. |
| `nova_body/nova_witness/replay.py` | See declared functions and source references. |

## Launch boundary

Starts llama.cpp and installs one shared NovaRuntime before attaching the chat application. Launch utilities are shown only at their connection to the body.

| Module | Purpose |
|---|---|
| `general_tools/launch/NovaLauncher.py` | Sets NOVA_WORKSPACE, installs a shared body runtime before importing the server, and hosts the chat attachment on port 8765. |
| `nova_start.py` | Chooses local executables, starts model services and NovaLauncher, then opens the controller. This is the normal stack entry point. |

## Chat attachment

Receives messages, assembles file and memory context, passes generation callbacks, and streams replies. This external attachment still performs context assembly for the normal chat path.

| Module | Purpose |
|---|---|
| `general_tools/faces/nova_chat/nova_bridge.py` | Parses structured directives from responses and translates supported directives into body/task operations. Shows the attachment seam, not each detachable tool. |
| `general_tools/faces/nova_chat/runtime_host.py` | Creates and registers a NovaRuntime before attaching the FastAPI chat app. It retains the chat application's rich autonomy callbacks. |
| `general_tools/faces/nova_chat/server.py` | Accepts HTTP/WebSocket messages, mediates access, builds context, supplies autonomy callbacks, calls model dispatch, indexes messages and publishes UI output. Individual tool endpoints are not expanded in the architecture diagram. |
| `general_tools/faces/nova_chat/session_manager.py` | Creates and switches chat sessions, manages session metadata and compresses inactive transcript files. |
| `general_tools/faces/nova_chat/transcript.py` | Appends session messages to JSONL and formats conversation plus workspace context into model messages. |
| `general_tools/faces/nova_chat/workspace_context.py` | Compatibility import forwarding the detachable face to body-owned context assembly. |

## Acting

Tool routing, execution receipts and computer interaction; host and VM targets remain distinct. Explicit human handoff pauses computer actions.

| Module | Purpose |
|---|---|
| `nova_body/nova/acting/__init__.py` | See declared functions and source references. |
| `nova_body/nova/acting/computer/__init__.py` | Exposes Nova's backend-neutral computer faculty. |
| `nova_body/nova/acting/computer/backends.py` | Implements probing and operations for local POSIX, WSL and unavailable-backend cases. |
| `nova_body/nova/acting/computer/computer.py` | Selects a backend and exposes shell, lifecycle and snapshot operations while keeping backend details behind one interface. |
| `nova_body/nova/acting/computer/first_boot.py` | Standalone provisioning entry point for the computer environment; not a normal chat callback. |
| `nova_body/nova/acting/computer/hands.py` | Uses the computer's shell channel to run scrot and xdotool on a separate X display for screenshots and GUI actions. |
| `nova_body/nova/acting/computer/pluck_check.py` | Standalone diagnostic for imports and backend behavior. Diagnostics are not evidence that the main response loop is wired to Hands. |
| `nova_body/nova/acting/computer/provision/__init__.py` | See declared functions and source references. |
| `nova_body/nova/acting/computer/provision/vnc_password_guest.py` | Set the VNC password of Nova's desktop and prove it with a real login. Sent by ``set_vnc_password.py`` and run as root inside her WSL computer. The new password arrives on stdin (never on a command line); everything printed is JSON without the password. Steps: 1. Find the password file the running TigerVNC server was started with (default /home/nova/.vnc/passwd), and note whether it already holds this password. 2. Re |
| `nova_body/nova/acting/computer/reach.py` | Configures the WSL computer's access to host files and Windows interoperability. |
| `nova_body/nova/acting/computer/session.py` | Keep the selected WSL guest alive between tool calls, without a visible terminal. Systemd services alone do not keep WSL running. An owned stdin pipe does: EOF on host exit ends the guest helper. This idle helper is environment life support, not an autonomous action, so stopping a task leaves the desktop observable. |
| `nova_body/nova/acting/computer/set_vnc_password.py` | Set Nova's desktop viewer password. Double-click SET_VNC_PASSWORD.cmd, or from nova_body: py -3 -m nova.acting.computer.set_vnc_password The password comes from nova_computer/desktop_secret.json, which Git and the Drive mirror never upload (both skip *_secret.json). If that file is missing, the password is typed here twice (hidden) and saved there. provision/vnc_password_guest.py then runs as root inside her computer |
| `nova_body/nova/acting/computer/toolkit.py` | Standalone setup utility that installs software into the guest computer. |
| `nova_body/nova/acting/computer/tools.py` | Normal tool-route adapters for Nova's computer and explicit human handoff. |
| `nova_body/nova/acting/computer/tune_up.py` | Standalone repair and diagnostic pass for guest account, display and authentication issues. |
| `nova_body/nova/acting/tool_results.py` | Explicit tool outcomes, with a string-compatible view for older faculties. |
| `nova_body/nova/acting/tool_router.py` | Dispatches model-requested operations through body faculties and external tools, leaves receipts, and directly implements journal and recall entry points. Individual tool internals are excluded from this map. |

## Checking

Witness, integrity, verification, audit protocol and evaluation; dev/control cases are open and the holdout remains sealed. Model launchers are external infrastructure.

| Module | Purpose |
|---|---|
| `nova_body/nova/checking/__init__.py` | See declared functions and source references. |
| `nova_body/nova/checking/audit_protocol.py` | Pure audit wire format. Legacy prose handling belongs to the witness wrapper. The provider grammar constrains shape only. Callers must still enforce evidence, read permissions, budget, cancellation and candidate revision independently. |
| `nova_body/nova/checking/evaluation/__init__.py` | See declared functions and source references. |
| `nova_body/nova/checking/evaluation/casekit.py` | casekit.py — build witness cases the way runtime would audit them. Receipts are structured tool_results ({tool, args, status, exit_code, environment, text}) that replay renders with runtime's own observation_text. wire/humans/session_tools come from witness.py's formatters run against a temporary transcript and tool log at the case's audit time, never from Nova's live logs. Every image a turn produced is listed; the  |
| `nova_body/nova/checking/evaluation/controls/__init__.py` | See declared functions and source references. |
| `nova_body/nova/checking/evaluation/controls/build_controls_v1.py` | build_controls_v1.py — writes controls_v1.jsonl and images/ for nova/checking/evaluation/replay.py. python nova_body/nova/checking/evaluation/controls/build_controls_v1.py python nova_body/nova/checking/evaluation/replay.py --endpoint http://127.0.0.1:8080         --cases nova_body/nova_witness/controls/controls_v1.jsonl Labels were written by Claude on 2026-10-04 BEFORE any witness saw these cases, from the evidence |
| `nova_body/nova/checking/evaluation/dev/__init__.py` | See declared functions and source references. |
| `nova_body/nova/checking/evaluation/dev/build_dev_v1.py` | build_dev_v1.py — writes dev_v1.jsonl, images/ and evidence/ for nova/checking/evaluation/replay.py. python nova_body/nova/checking/evaluation/dev/build_dev_v1.py python nova_body/nova/checking/evaluation/replay.py --workspace . --endpoint http://127.0.0.1:8080         --cases nova_body/nova_witness/dev/dev_v1.jsonl Labels were written by Claude on 2026-10-05 before any witness saw these cases, from the evidence alon |
| `nova_body/nova/checking/evaluation/extract_golden.py` | Reads recorded witness events and extracts cases for later evaluation. |
| `nova_body/nova/checking/evaluation/replay.py` | Replays recorded audit cases against a specified inference endpoint. This is an evaluation entry point, not the live witness loop. |
| `nova_body/nova/checking/integrity.py` | Parses action calls, records actual results, retrieves receipts and reconciles demonstrated work with the task board. |
| `nova_body/nova/checking/verification.py` | Task acceptance checks are execution evidence, separate from a model's DONE text. |
| `nova_body/nova/checking/witness.py` | Builds present-tense evidence, flags checkable claims, prepares audit prompts, interprets verdicts and records witness pipeline events. |

## Context

Conversation messages, grounding, context budget and request contracts.

| Module | Purpose |
|---|---|
| `nova_body/nova/context/__init__.py` | See declared functions and source references. |
| `nova_body/nova/context/budget.py` | Pure text-budget estimation; image tokens and exact tokenizer costs remain provider-dependent. |
| `nova_body/nova/context/grounding.py` | Body-owned grounding: loads self-model, memory and mentioned files for both chat and headless execution. |
| `nova_body/nova/context/messages.py` | Provider formatting shared by faces and headless human conversation; no persistence or services. |
| `nova_body/nova/context/request_contract.py` | Pure per-generation context; no persisted state or inferred completion ledger. |

## Creating

Forge, imagination and curiosity; authored artifacts remain in Nova_Created. Imagination uses optional external ComfyUI services.

| Module | Purpose |
|---|---|
| `nova_body/nova/creating/__init__.py` | See declared functions and source references. |
| `nova_body/nova/creating/curio.py` | Selects surprising material from local/external sources and saves chosen curios to a shelf. |
| `nova_body/nova/creating/forge/__init__.py` | Requires designs, resolves body/tool locations, dynamically loads created modules and tracks their tests before dispatch. |
| `nova_body/nova/creating/imagination/__init__.py` | Exposes image-creation faculty operations. |
| `nova_body/nova/creating/imagination/imagination.py` | Builds and submits image workflows, polls results, manages model resources and retrieves created images. |
| `nova_body/nova/creating/imagination/palette.py` | Describes available visual mediums/checkpoints and helps select an appropriate image-generation setup. |

## Memory

Journal, goals, memory storage, embeddings and indexing code; personal records remain separate. Some overlap with router-owned journaling remains.

| Module | Purpose |
|---|---|
| `nova_body/nova/memory/__init__.py` | See declared functions and source references. |
| `nova_body/nova/memory/embedder.py` | Lazily loads MiniLM for text and CLIP for images. Converts inputs into vectors; failed embedding operations currently return zero vectors. |
| `nova_body/nova/memory/goals.py` | Prepares goal/status changes using a proposal workflow rather than directly replacing the status document. |
| `nova_body/nova/memory/journal.py` | Provides safe append operations for journal records; compare incoming references with the router's separate journal implementation. |
| `nova_body/nova/memory/log_reader.py` | Reads previous session logs and supports reviewing actual events and failures. |
| `nova_body/nova/memory/memory_backfill.py` | Recover searchable coverage from intact local records; never rewrite originals. |
| `nova_body/nova/memory/memory_indexer.py` | Runs a worker thread that takes queued chat/image entries and passes them to the persistent store. |
| `nova_body/nova/memory/memory_store.py` | Opens local LanceDB tables, stores text and image embeddings, applies similarity-based retention and formats bounded recall excerpts. |
| `nova_body/nova/memory/state.py` | Checks state preconditions for actions; the map shows whether callers use this helper. |

## Runtime

Lifecycle, work ownership, conversation storage, model connections and logbook code. Historical receipts are evidence, not proof of current behavior.

| Module | Purpose |
|---|---|
| `nova_body/nova/runtime/__init__.py` | Package entry for Nova's runtime and lifecycle machinery. |
| `nova_body/nova/runtime/__main__.py` | Adds body/workspace import roots and runs NovaRuntime without a chat application. |
| `nova_body/nova/runtime/conversation.py` | One event-loop-owned turn; input appends at natural model/tool boundaries. This is transient execution state, not a second task board or personal memory store. Only explicit Stop cancels work. Faces retain their durable transcript separately. |
| `nova_body/nova/runtime/conversation_store.py` | Reads persistent conversation records and tracks which human messages have already been attended to. |
| `nova_body/nova/runtime/event_bus.py` | Publishes lifecycle events into bounded asyncio subscriber queues. With no attached subscriber, the body does not need a UI to accept its events. |
| `nova_body/nova/runtime/logbook/__init__.py` | Package entry for log writers and retention helpers. |
| `nova_body/nova/runtime/logbook/log_retention.py` | Applies retention/rotation rules to supported log files so they do not grow without bounds. |
| `nova_body/nova/runtime/logbook/log_writer.py` | Writes categorized application records and generates its logging index. |
| `nova_body/nova/runtime/model/__init__.py` | See declared functions and source references. |
| `nova_body/nova/runtime/model/model_calls.py` | Registers a response client and forwards generation arguments and output callbacks. The registered Nova client performs the actual model request. |
| `nova_body/nova/runtime/model/model_guard.py` | Tracks repeated model failures and rate/backoff limits to prevent uncontrolled retries. |
| `nova_body/nova/runtime/model/model_server.py` | Checks the local model service and provides start/stop/restart operations through injected or default operating-system hooks. |
| `nova_body/nova/runtime/model/provider_diagnostics.py` | Local debugging only. No capture without a short-lived explicit marker; never image pixels. |
| `nova_body/nova/runtime/model/specialist_loader.py` | Persists desired specialist adapters, adjusts loaded adapter scales over HTTP, and coordinates restart-based loadout changes through LlamaControl. |
| `nova_body/nova/runtime/operations.py` | Shared cancellation for generation and the subprocesses it owns. |
| `nova_body/nova/runtime/recovery.py` | Atomic body-relative checkpoints; never claim exactly-once external execution. A start receipt without a durable terminal result is uncertain. Only explicit reconciliation can clear that barrier. Read-only inspection remains available. |
| `nova_body/nova/runtime/runtime.py` | Coordinates boot, perception, the memory worker and the reflect-decide-act wake cycle. Host callbacks supply conversation and generation; headless boot uses the shared body-owned grounding builder. |
| `nova_body/nova/runtime/status.py` | Writes Nova's status record for external observers. |
| `nova_body/nova/runtime/work_owner.py` | Body work ownership with optional atomic restart checkpoints and no uncertain replay. |
| `nova_body/nova/runtime/work_queue.py` | Durable, leased work queue. UI notifications remain a separate, lossy stream. |

## Senses

Time, environment, presence, touch, sight, web access and proprioception.

| Module | Purpose |
|---|---|
| `nova_body/nova/senses/__init__.py` | Package entry for perception modules. Individual imports provide current wiring evidence; the package's old scaffold comments are not authoritative. |
| `nova_body/nova/senses/clock.py` | Reads real time and supports timed wake decisions. |
| `nova_body/nova/senses/environment.py` | Observes watched paths and changes in Nova's surroundings for wake/perception context. |
| `nova_body/nova/senses/eyes.py` | Combines host UI inspection, screenshot capture and local image understanding. This does not establish a connection to the separate Linux Hands display. |
| `nova_body/nova/senses/presence.py` | Observes whether another participant is present instead of inferring presence from old conversation text. |
| `nova_body/nova/senses/proprioception.py` | Inspects host application windows, UI elements and system state for higher-level sensing. |
| `nova_body/nova/senses/quiet_part_watcher.py` | Inspects activity evidence for capabilities that have stopped being used and surfaces those gaps. |
| `nova_body/nova/senses/sight.py` | Resolves and shrinks image inputs, calls the local multimodal endpoint and records what was actually viewed. |
| `nova_body/nova/senses/stretch.py` | Observes prolonged inactivity and prepares a stretch-related reach-out. The runtime also contains a separately loaded created watcher, shown as a dynamic boundary. |
| `nova_body/nova/senses/touch.py` | Tracks who or what is interacting with Nova and which surfaces are active. |
| `nova_body/nova/senses/vision.py` | Captures the host screen with pyautogui and sends image requests to the local vision-capable model endpoint. |
| `nova_body/nova/senses/web.py` | Searches or reads external web material and returns it through the body's perception interface. |

## Settings

Configuration loading and tunables; personal configuration stays in its existing data home. Some paths still keep independent constants.

| Module | Purpose |
|---|---|
| `nova_body/nova/settings/__init__.py` | See declared functions and source references. |
| `nova_body/nova/settings/config/__init__.py` | Loads nova_config.json and supplies fallback defaults. No ordinary import consumer was found in the initial mapped inventory. |
| `nova_body/nova/settings/tunables.py` | Reads and validates tunable inference and behavior settings from the administrative JSON store, with cached reads and defaults. |

## Thinking

Reply loop, wake cycle, task board, task staging and speaker roles.

| Module | Purpose |
|---|---|
| `nova_body/nova/thinking/__init__.py` | See declared functions and source references. |
| `nova_body/nova/thinking/discourse.py` | Determines what is happening in the conversation, who is present, and whether a response belongs in the room; includes recent actions as grounding. |
| `nova_body/nova/thinking/drives.py` | Maintains boredom, wants and novelty feedback that influence what Nova chooses to do during autonomous wakes. |
| `nova_body/nova/thinking/principals.py` | Classifies known principals, checks capabilities and validates untrusted input. The server enforces this body-owned policy at its boundary. |
| `nova_body/nova/thinking/reply_loop.py` | Assembles model messages, streams local inference, recognizes action calls in content/thinking, feeds results back, and runs witness checks before returning a reply. |
| `nova_body/nova/thinking/specialist_picker.py` | Reads KoELS manifests and makes pure loadout decisions from task text. Physical adapter changes belong to the runtime equip mechanism. |
| `nova_body/nova/thinking/task_board.py` | Reads and updates the id-keyed task board, including status, priorities and progress. Completed and abandoned tasks remain records. |
| `nova_body/nova/thinking/task_staging.py` | Task-sized source copies, acceptance checks, and recoverable promotion. Only selected source paths are copied. Identity, memory, weights and active logs are never swept into a coding sandbox. This is a test workspace, not an OS security boundary. |
| `nova_body/nova/thinking/wake_cycle.py` | Maintains autonomy state; builds reflection, decision and execution prompts; applies structured decisions and records progress or rest. |

## Supporting launch and provisioning definitions

- `nova_body/nova/acting/computer/HANDS.cmd`
- `nova_body/nova/acting/computer/PLUCK_CHECK.cmd`
- `nova_body/nova/acting/computer/provision/setup_guest.sh`
- `nova_body/nova/acting/computer/REACH.cmd`
- `nova_body/nova/acting/computer/RUN_SETUP.cmd`
- `nova_body/nova/acting/computer/SET_VNC_PASSWORD.cmd`
- `nova_body/nova/acting/computer/SNAPSHOT.cmd`
- `nova_body/nova/acting/computer/TOOLKIT.cmd`
- `nova_body/nova/acting/computer/TUNE_UP.cmd`
- `nova_body/nova_computer/HANDS.cmd`
- `nova_body/nova_computer/PLUCK_CHECK.cmd`
- `nova_body/nova_computer/provision/setup_guest.sh`
- `nova_body/nova_computer/REACH.cmd`
- `nova_body/nova_computer/RUN_SETUP.cmd`
- `nova_body/nova_computer/SET_VNC_PASSWORD.cmd`
- `nova_body/nova_computer/SNAPSHOT.cmd`
- `nova_body/nova_computer/TOOLKIT.cmd`
- `nova_body/nova_computer/TUNE_UP.cmd`
- `nova_body/nova_witness/fetch_witness_model.cmd`
- `nova_body/nova_witness/start_witness.cmd`
- `NovaStart.cmd`
- `start_llama_qwen36.cmd`
- `StopNova.cmd`
## Parse failures

[]

## Reviewed seams requiring another review

- Create and install shared runtime before importing chat: Enclosing source changed since this explanation was reviewed
- Pass generation, perception and busy-state callbacks to autonomy: Enclosing source changed since this explanation was reviewed
- Invoke host-supplied generation callback on chat-hosted wakes: Evidence no longer contains 'await generate(refl_prompt, False)'; Enclosing source changed since this explanation was reviewed; Enclosing source changed since this explanation was reviewed
- Register Nova response client and supply token/result callbacks: Enclosing source changed since this explanation was reviewed
- Call the registered Nova stream_response implementation: Enclosing source changed since this explanation was reviewed; Enclosing source changed since this explanation was reviewed
- Subscriber queues carry lifecycle events to the attached face: Enclosing source changed since this explanation was reviewed
- Headless generation passes empty workspace_context: Evidence no longer contains 'workspace_context=""'; Enclosing source changed since this explanation was reviewed
- Read SELF/core and selected memory files into chat context: Missing source/symbol: general_tools/faces/nova_chat/workspace_context.py WorkspaceContext.build_nova_context_block; Missing source/symbol: general_tools/faces/nova_chat/workspace_context.py _get_always_load
- Automatic recall with latest message through WorkspaceContext: Evidence no longer contains 'workspace.build_nova_memory_context, latest_message'; Enclosing source changed since this explanation was reviewed; Missing source/symbol: general_tools/faces/nova_chat/workspace_context.py WorkspaceContext.build_nova_memory_context
- Deliberate memory_search returns a bounded archive block: Enclosing source changed since this explanation was reviewed
- Queue chat replies for background embedding: Evidence no longer contains 'memory_indexer.add_message'; Enclosing source changed since this explanation was reviewed
- Memory worker stores queued text and image entries: Evidence no longer contains 'store.add_text'; Enclosing source changed since this explanation was reviewed
- Embedded LanceDB connection; no database HTTP server: Enclosing source changed since this explanation was reviewed
- Stream chat completions from local llama.cpp: Enclosing source changed since this explanation was reviewed
- Task board owns durable task records: Evidence no longer contains '"Tasking" / "tasks.json"'; Enclosing source changed since this explanation was reviewed
- Persist autonomy, focus and reflection state: Enclosing source changed since this explanation was reviewed
- Persist wants, boredom and novelty feedback: Enclosing source changed since this explanation was reviewed
- Router directly appends consolidated journal entries: Enclosing source changed since this explanation was reviewed
- Record actual action results as receipts: Enclosing source changed since this explanation was reviewed
- Record evidence-check pipeline events: Enclosing source changed since this explanation was reviewed
- Persist chat sessions separately from vector memory: Enclosing source changed since this explanation was reviewed
- Read live settings from _admin/tunables.json: Enclosing source changed since this explanation was reviewed
- Hands sends display-specific commands through its injected computer: Enclosing source changed since this explanation was reviewed
- scrot and xdotool operate the separate X display: Evidence no longer contains 'DISPLAY='; Enclosing source changed since this explanation was reviewed
- Optional heavy witness reaches general_tools/cloud_call.py: Enclosing source changed since this explanation was reviewed
- Load a created stretch watcher by file path: Enclosing source changed since this explanation was reviewed
- Retrieve an unexpected encyclopedia topic: Enclosing source changed since this explanation was reviewed
- Serve the chat app on CHAT_PORT; the body shares this process: Enclosing source changed since this explanation was reviewed; Enclosing source changed since this explanation was reviewed
