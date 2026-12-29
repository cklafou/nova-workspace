<!-- @nova: Inventory project source and documentation without exposing personal records or secrets. -->
# Project file index

_Facts regenerated 2026-12-29T01:39:30+00:00 from source (input `6e378850b2b2`). Explanations carry their own review dates, and ⚠ marks a section whose sources changed since its review. Source-derived facts are not runtime certification._

Canonical inventory owned by Orient. Secrets, personal history, stores, caches, archives and large model weights are omitted from the documentation inventory. The ownership table in Architecture describes those stores. Links are local; sync transports this output.


## Project entry points

- [nova_start.py](../nova_start.py) — Launch the full Nova stack or an explicit chat-only controller without starting her body.
- [NovaChatOnly.cmd](../NovaChatOnly.cmd) — Open Nova Chat for collaboration without starting Nova's model or autonomous body.
- [NovaStart.cmd](../NovaStart.cmd) — Launcher — runs nova_start.py to bring up the whole Nova stack (double-click entry point).
- [Observatory.cmd](../Observatory.cmd) — Open the local Observatory control desk without starting Nova.
- [README.md](../README.md) — Point readers to Nova purpose, current task navigation and canonical Orient documentation.
- [RUN_PLUCK.cmd](../RUN_PLUCK.cmd) — Pluck test — boots my runtime headless (no chat server) to prove my faculties
- [start_llama_qwen36.cmd](../start_llama_qwen36.cmd) — Starts Nova's model server (llama.cpp): Qwen 3.6 27B by default, or the model the model updater picked in nova_body\memory.
- [StopNova.cmd](../StopNova.cmd) — Shutdown — stops the whole Nova stack cleanly.

## general_tools

- [general_tools/__init__.py](../general_tools/__init__.py) — general_tools code namespace (faces, upkeep, maps, launch); installs legacy tool-name aliases only.
- [general_tools/_legacy.py](../general_tools/_legacy.py) — Legacy general_tools module names resolved to their canonical general_tools.faces/upkeep/maps/launch homes.
- [general_tools/audit_queue.py](../general_tools/audit_queue.py) — Compatibility entry for general_tools.upkeep.code_health.audit_queue; implementation lives at…
- [general_tools/audit_scripts.py](../general_tools/audit_scripts.py) — Compatibility entry for general_tools.upkeep.code_health.audit_scripts; implementation lives at…
- [general_tools/build_manifest.py](../general_tools/build_manifest.py) — Compatibility entry for general_tools.maps.build_manifest; implementation lives at general_tools/maps/build_manifest.py.
- [general_tools/calls.py](../general_tools/calls.py) — Compatibility entry for general_tools.maps.calls; implementation lives at general_tools/maps/calls.py.
- [general_tools/calls_order.py](../general_tools/calls_order.py) — Compatibility entry for general_tools.maps.calls_order; implementation lives at general_tools/maps/calls_order.py.
- [general_tools/cloud_call.py](../general_tools/cloud_call.py) — CLOUD LANES transport (lane 1: witness-heavy). A stateless organ-for-hire caller —
- [general_tools/injector.py](../general_tools/injector.py) — NCL context injector & module dispatcher — executes parsed NCL calls, building context and routing to module handlers.
- [general_tools/janitor.py](../general_tools/janitor.py) — Compatibility entry for general_tools.upkeep.janitor; implementation lives at general_tools/upkeep/janitor.py.
- [general_tools/NovaLauncher.py](../general_tools/NovaLauncher.py) — Compatibility entry for general_tools.launch.NovaLauncher; implementation lives at general_tools/launch/NovaLauncher.py.
- [general_tools/restructure.py](../general_tools/restructure.py) — Compatibility entry for general_tools.upkeep.code_health.restructure; implementation lives at…

## general_tools/architecture_map

- [general_tools/architecture_map/__init__.py](../general_tools/architecture_map/__init__.py) — Compatibility entry for general_tools.maps.architecture_map; implementation lives at general_tools/maps/architecture_map/__init__.py.
- [general_tools/architecture_map/atlas_history.py](../general_tools/architecture_map/atlas_history.py) — Compatibility entry for general_tools.maps.architecture_map.atlas_history; implementation lives at…
- [general_tools/architecture_map/build.py](../general_tools/architecture_map/build.py) — Compatibility entry for general_tools.maps.architecture_map.build; implementation lives at general_tools/maps/architecture_map/build.py.
- [general_tools/architecture_map/catalog.json](../general_tools/architecture_map/catalog.json)
- [general_tools/architecture_map/learning.json](../general_tools/architecture_map/learning.json)
- [general_tools/architecture_map/migration_inventory.py](../general_tools/architecture_map/migration_inventory.py) — Compatibility entry for general_tools.maps.architecture_map.migration_inventory; implementation lives at…
- [general_tools/architecture_map/orient.py](../general_tools/architecture_map/orient.py) — Compatibility entry for general_tools.maps.architecture_map.orient; implementation lives at general_tools/maps/architecture_map/orient.py.
- [general_tools/architecture_map/reviews.json](../general_tools/architecture_map/reviews.json)
- [general_tools/architecture_map/serve.py](../general_tools/architecture_map/serve.py) — Compatibility entry for general_tools.maps.architecture_map.serve; implementation lives at general_tools/maps/architecture_map/serve.py.
- [general_tools/architecture_map/timeline.json](../general_tools/architecture_map/timeline.json)

## general_tools/faces

- [general_tools/faces/__init__.py](../general_tools/faces/__init__.py) — general_tools.faces namespace; nothing loads until a tool is requested.
- [general_tools/faces/local_session.py](../general_tools/faces/local_session.py) — Share one per-launch credential between Nova's own local programs, out of reach of web pages.
- [general_tools/faces/nova_chat/atlas_trace.py](../general_tools/faces/nova_chat/atlas_trace.py) — Observe selected in-process Nova function entries for the local Atlas without capturing call data.
- [general_tools/faces/nova_chat/build_desktop.py](../general_tools/faces/nova_chat/build_desktop.py) — Build the controller executable without bundling Nova's body, state or models.
- [general_tools/faces/nova_chat/chat_access.py](../general_tools/faces/nova_chat/chat_access.py) — Require the local controller origin for browser calls and a per-worker credential before WebSocket admission.
- [general_tools/faces/nova_chat/collaboration.py](../general_tools/faces/nova_chat/collaboration.py) — Local collaboration broker isolated from Nova conversation, memory and autonomy ingestion.
- [general_tools/faces/nova_chat/console_proxy.py](../general_tools/faces/nova_chat/console_proxy.py) — Give the Nova Chat page its console logs without handing the launcher's credential to a browser.
- [general_tools/faces/nova_chat/context_export.py](../general_tools/faces/nova_chat/context_export.py) — nova_chat/context_export.py -- Chat Context Exporter
- [general_tools/faces/nova_chat/CONTROLLER.md](../general_tools/faces/nova_chat/CONTROLLER.md) — Documents the Nova desktop controller and its verified behavior.
- [general_tools/faces/nova_chat/desktop.py](../general_tools/faces/nova_chat/desktop.py) — Host Nova Chat in persistent native windows with a stable renderer profile and saved window geometry.
- [general_tools/faces/nova_chat/launch.py](../general_tools/faces/nova_chat/launch.py) — Nova Group Chat - Launcher
- [general_tools/faces/nova_chat/lifecycle.py](../general_tools/faces/nova_chat/lifecycle.py) — Coordinate Nova on/off with its owning launcher and hold updater work during transitions.
- [general_tools/faces/nova_chat/nova_bridge.py](../general_tools/faces/nova_chat/nova_bridge.py) — Nova module at general_tools/nova_chat/nova_bridge.py.
- [general_tools/faces/nova_chat/nova_lang.py](../general_tools/faces/nova_chat/nova_lang.py) — nova_chat/nova_lang.py -- Nova Command Language (NCL) Parser
- [general_tools/faces/nova_chat/orchestrator.py](../general_tools/faces/nova_chat/orchestrator.py) — Select Nova responders and route supported command modules for the controller conversation.
- [general_tools/faces/nova_chat/response_events.py](../general_tools/faces/nova_chat/response_events.py) — Bind response events to their request, run and delivery outcome without inferring audit approval.
- [general_tools/faces/nova_chat/runtime_host.py](../general_tools/faces/nova_chat/runtime_host.py) — Runtime-primary boot (Step 6d). Nova's RUNTIME is the owned core; the chat server is
- [general_tools/faces/nova_chat/server.py](../general_tools/faces/nova_chat/server.py) — Nova Chat controller and runtime host, with an isolated model-off collaboration launch mode.
- [general_tools/faces/nova_chat/server_runner.py](../general_tools/faces/nova_chat/server_runner.py) — Starts the Nova Chat server by itself (uvicorn on 127.0.0.1:8765) with nova_body and general_tools importable.
- [general_tools/faces/nova_chat/session_manager.py](../general_tools/faces/nova_chat/session_manager.py) — Manage body-stored chat sessions and metadata without confusing concurrent conversation owners.
- [general_tools/faces/nova_chat/static/collaboration.css](../general_tools/faces/nova_chat/static/collaboration.css) — Style the separate development collaboration widget and its connection, participant and message states.
- [general_tools/faces/nova_chat/static/collaboration.js](../general_tools/faces/nova_chat/static/collaboration.js) — Display the isolated workshop feed for Cole, Codex and Cowork without sending messages to Nova.
- [general_tools/faces/nova_chat/static/control.css](../general_tools/faces/nova_chat/static/control.css) — Style runtime widgets and the accessible Conversation start/stop control.
- [general_tools/faces/nova_chat/static/control.js](../general_tools/faces/nova_chat/static/control.js) — Show runtime state and control active work, desktop sharing and recovery.
- [general_tools/faces/nova_chat/static/conversation-power.js](../general_tools/faces/nova_chat/static/conversation-power.js) — Provide compact Conversation power controls through the owning launcher while preserving composer drafts and manual layouts.
- [general_tools/faces/nova_chat/static/index.html](../general_tools/faces/nova_chat/static/index.html) — Serve Nova Chat with manually saved dockable widgets, independent voice calls, model updates and a separate collaboration workshop.
- [general_tools/faces/nova_chat/static/updater.css](../general_tools/faces/nova_chat/static/updater.css) — Style the model updater widget, reviewed install dialogs, training controls and update notification.
- [general_tools/faces/nova_chat/static/updater.js](../general_tools/faces/nova_chat/static/updater.js) — Present model discovery, reviewed installation, adapter training and recovery without starting work automatically.
- [general_tools/faces/nova_chat/static/voice.css](../general_tools/faces/nova_chat/static/voice.css) — Style the dockable Nova voice call with accessible call controls and secondary settings and diagnostics.
- [general_tools/faces/nova_chat/static/voice.js](../general_tools/faces/nova_chat/static/voice.js) — Mount a dockable voice call widget with explicit audio controls and truthful call, delivery and playback status.
- [general_tools/faces/nova_chat/static/workspace.css](../general_tools/faces/nova_chat/static/workspace.css) — Style the dockable Nova controller, explicit layout saving and accessible widget surfaces.
- [general_tools/faces/nova_chat/static/workspace.js](../general_tools/faces/nova_chat/static/workspace.js) — Mount Nova's dockable controller widgets while preserving their handlers and state.
- [general_tools/faces/nova_chat/tests/fixtures/README.md](../general_tools/faces/nova_chat/tests/fixtures/README.md) — Witness prompt policy fixture
- [general_tools/faces/nova_chat/tests/fixtures/witness_prompt_policy.json](../general_tools/faces/nova_chat/tests/fixtures/witness_prompt_policy.json)
- [general_tools/faces/nova_chat/tests/test_atlas_trace.py](../general_tools/faces/nova_chat/tests/test_atlas_trace.py) — Check Atlas caller identity, observer isolation, event lifetime and local-only access with synthetic calls.
- [general_tools/faces/nova_chat/tests/test_chat_access.py](../general_tools/faces/nova_chat/tests/test_chat_access.py) — Check local HTTP and WebSocket admission using an in-memory worker with fictional data only.
- [general_tools/faces/nova_chat/tests/test_chat_only.py](../general_tools/faces/nova_chat/tests/test_chat_only.py) — Verify model-off controller launch and prevent chat-only messages from reaching Nova's body.
- [general_tools/faces/nova_chat/tests/test_collaboration.py](../general_tools/faces/nova_chat/tests/test_collaboration.py) — Verify collaboration isolation, authentication, durable replay and concurrent delivery without starting Nova.
- [general_tools/faces/nova_chat/tests/test_collaboration_bridge.py](../general_tools/faces/nova_chat/tests/test_collaboration_bridge.py) — Verify private collaboration connector identity, cursor handling, bounds, failures and MCP framing without contacting Nova.
- [general_tools/faces/nova_chat/tests/test_collaboration_spool.py](../general_tools/faces/nova_chat/tests/test_collaboration_spool.py) — Verify Cowork shared-folder delivery, crash recovery and bounded replay using disposable collaboration stores.
- [general_tools/faces/nova_chat/tests/test_controller_repair.py](../general_tools/faces/nova_chat/tests/test_controller_repair.py) — Regression coverage for controller lifecycle, widgets and model process control.
- [general_tools/faces/nova_chat/tests/test_conversation_frames.cjs](../general_tools/faces/nova_chat/tests/test_conversation_frames.cjs)
- [general_tools/faces/nova_chat/tests/test_conversation_power.cjs](../general_tools/faces/nova_chat/tests/test_conversation_power.cjs)
- [general_tools/faces/nova_chat/tests/test_conversation_segments.cjs](../general_tools/faces/nova_chat/tests/test_conversation_segments.cjs)
- [general_tools/faces/nova_chat/tests/test_desktop.py](../general_tools/faces/nova_chat/tests/test_desktop.py) — Verify native controller geometry across processes and preserve renderer storage during isolated profile migration.
- [general_tools/faces/nova_chat/tests/test_hub_http_body.py](../general_tools/faces/nova_chat/tests/test_hub_http_body.py) — Verify control-POST acknowledgement waits for bounded complete JSON using disposable HTTP hubs only.
- [general_tools/faces/nova_chat/tests/test_launcher_mode.py](../general_tools/faces/nova_chat/tests/test_launcher_mode.py) — Test launcher mode switching, window preservation and chat-only recovery using fake processes only.
- [general_tools/faces/nova_chat/tests/test_launcher_readiness.py](../general_tools/faces/nova_chat/tests/test_launcher_readiness.py) — Verify delayed server startup stays alive through the controller deadline while failed threads stop promptly.
- [general_tools/faces/nova_chat/tests/test_layout_save.cjs](../general_tools/faces/nova_chat/tests/test_layout_save.cjs)
- [general_tools/faces/nova_chat/tests/test_lifecycle.py](../general_tools/faces/nova_chat/tests/test_lifecycle.py) — Exercise real Nova lifecycle HTTP routes with a fake launcher and isolated updater job manager.
- [general_tools/faces/nova_chat/tests/test_lifecycle_ack.py](../general_tools/faces/nova_chat/tests/test_lifecycle_ack.py) — Preserve lifecycle HTTP acknowledgement before fast controller teardown without extending grace on retries.
- [general_tools/faces/nova_chat/tests/test_local_access.py](../general_tools/faces/nova_chat/tests/test_local_access.py) — Prove web pages and strangers cannot read Nova's logs or control her launcher, while her own programs can.
- [general_tools/faces/nova_chat/tests/test_pipeline_ui.cjs](../general_tools/faces/nova_chat/tests/test_pipeline_ui.cjs)
- [general_tools/faces/nova_chat/tests/test_prompt_cache.py](../general_tools/faces/nova_chat/tests/test_prompt_cache.py) — Verify cache-friendly prompt ordering retains the exact clock, evidence, audit policy and strict verdict handling.
- [general_tools/faces/nova_chat/tests/test_queue_badge.cjs](../general_tools/faces/nova_chat/tests/test_queue_badge.cjs)
- [general_tools/faces/nova_chat/tests/test_segment_metadata.py](../general_tools/faces/nova_chat/tests/test_segment_metadata.py) — Verify real transcript segment metadata filtering and disk persistence using only a temporary log directory.
- [general_tools/faces/nova_chat/tests/test_session_pins.py](../general_tools/faces/nova_chat/tests/test_session_pins.py) — Verify queued/running conversation pins preserve complete transcripts across session switches using disposable files.
- [general_tools/faces/nova_chat/tests/test_source_fingerprint.py](../general_tools/faces/nova_chat/tests/test_source_fingerprint.py) — Checks restart reporting against real edits and harmless watcher timestamp changes.
- [general_tools/faces/nova_chat/tests/test_updater_integration.py](../general_tools/faces/nova_chat/tests/test_updater_integration.py) — Verify updater routing and cancellable controller metadata checks using temporary models and fake catalogs only.
- [general_tools/faces/nova_chat/tests/test_updater_ui.cjs](../general_tools/faces/nova_chat/tests/test_updater_ui.cjs)
- [general_tools/faces/nova_chat/tests/test_voice_control.py](../general_tools/faces/nova_chat/tests/test_voice_control.py) — Test voice HTTP supervision and worker cancellation with temporary settings and fake processes/audio only.
- [general_tools/faces/nova_chat/tests/test_voice_package_imports.py](../general_tools/faces/nova_chat/tests/test_voice_package_imports.py) — Exercise voice package identity in fresh interpreters without sibling-folder path injection.
- [general_tools/faces/nova_chat/tests/test_voice_transport.py](../general_tools/faces/nova_chat/tests/test_voice_transport.py) — Verify face routing, body-owned continuation, request correlation and Stop with isolated provider/session fixtures.
- [general_tools/faces/nova_chat/tests/test_voice_ui.cjs](../general_tools/faces/nova_chat/tests/test_voice_ui.cjs)
- [general_tools/faces/nova_chat/transcript.py](../general_tools/faces/nova_chat/transcript.py) — Persist shared chat transcripts and assemble current requests with stable cacheable instructions.
- [general_tools/faces/nova_chat/voice_control.py](../general_tools/faces/nova_chat/voice_control.py) — Supervise explicit local voice sessions, device settings and bounded audio tests for Conversation controls.
- [general_tools/faces/nova_chat/widget_data.py](../general_tools/faces/nova_chat/widget_data.py) — Bounded reads for frequently refreshed controller widgets.
- [general_tools/faces/nova_chat/workspace_context.py](../general_tools/faces/nova_chat/workspace_context.py) — Nova module at general_tools/nova_chat/workspace_context.py.
- [general_tools/faces/nova_collaboration/ask_nova.py](../general_tools/faces/nova_collaboration/ask_nova.py) — Send an authenticated local collaborator request to Nova and follow only that request through delivery.
- [general_tools/faces/nova_collaboration/bridge.py](../general_tools/faces/nova_collaboration/bridge.py) — Connect the actual Codex or Claude Cowork session to Nova Chat's private collaboration feed over local HTTP, an atomic shared-folder…
- [general_tools/faces/nova_collaboration/commands/join.md](../general_tools/faces/nova_collaboration/commands/join.md) — Guide the actual Claude Cowork session into the user-authorized private Nova Chat collaboration room.
- [general_tools/faces/nova_collaboration/README.md](../general_tools/faces/nova_collaboration/README.md) — Explain the native-host CLI and Cowork MCP connector for Nova Chat's separate collaboration feed.
- [general_tools/faces/nova_console/__init__.py](../general_tools/faces/nova_console/__init__.py) — Nova Console — one window instead of the cmd-window confetti.
- [general_tools/faces/nova_console/console_app.py](../general_tools/faces/nova_console/console_app.py) — Nova Console — the single window that replaces every popup cmd window.
- [general_tools/faces/nova_console/hub.py](../general_tools/faces/nova_console/hub.py) — Nova Console — the log hub. Captures every child process's output into in-memory
- [general_tools/faces/nova_console/lifecycle.py](../general_tools/faces/nova_console/lifecycle.py) — Queue acknowledged Nova mode changes and replace owned services while keeping the controller window and console alive.
- [general_tools/faces/nova_console/plainspeak.py](../general_tools/faces/nova_console/plainspeak.py) — Plain-speak — turns machine log spew into a sentence a human can read.
- [general_tools/faces/nova_console/README.md](../general_tools/faces/nova_console/README.md) — Run the local console and connect its log, control and window clients.
- [general_tools/faces/nova_console/stray_janitor.py](../general_tools/faces/nova_console/stray_janitor.py) — Stray-console janitor — the safety net under the Nova Console.
- [general_tools/faces/observatory/atlas-live.css](../general_tools/faces/observatory/atlas-live.css) — Give the live dependency sky and its keyboard-accessible source inspector a responsive layout.
- [general_tools/faces/observatory/atlas-live.js](../general_tools/faces/observatory/atlas-live.js) — Explore current Python dependencies, follow observed calls and open their verified live source.
- [general_tools/faces/observatory/atlas_graph.py](../general_tools/faces/observatory/atlas_graph.py) — Resolve the current Python import map from the read-only Files boundary and relay filtered worker events.
- [general_tools/faces/observatory/build.py](../general_tools/faces/observatory/build.py) — Assemble Observatory offline from a checked guide and its reviewed source inventory.
- [general_tools/faces/observatory/catalogue.py](../general_tools/faces/observatory/catalogue.py) — Attach explanations, relationships and verified line anchors for Observatory's own files.
- [general_tools/faces/observatory/controls.js](../general_tools/faces/observatory/controls.js) — Keep chat, playback, static exploration and their evidence visibly separate.
- [general_tools/faces/observatory/desk.css](../general_tools/faces/observatory/desk.css) — A single-layer desktop with large touch targets, glass windows, a fixed tool dock and responsive stacking.
- [general_tools/faces/observatory/desk.html](../general_tools/faces/observatory/desk.html) — Start with the control desk. Each tool owns a movable panel, with a persistent launcher outside it.
- [general_tools/faces/observatory/desk.js](../general_tools/faces/observatory/desk.js) — Manage the dock, draggable panels, documentation and guide routes on one persistent desktop.
- [general_tools/faces/observatory/desktop.py](../general_tools/faces/observatory/desktop.py) — Serve Observatory, current project source, Orient guides and explicit local controller actions.
- [general_tools/faces/observatory/inside-desk.js](../general_tools/faces/observatory/inside-desk.js) — Route the embedded guide's navigation to sibling windows. Only the desk owns the socket.
- [general_tools/faces/observatory/live_files.py](../general_tools/faces/observatory/live_files.py) — List and read current project source for Observatory's Files window, limited to files Git already tracks.
- [general_tools/faces/observatory/observatory.css](../general_tools/faces/observatory/observatory.css) — Observatory's celestial atlas, responsive inspector and compact persistent navigation.
- [general_tools/faces/observatory/observatory.js](../general_tools/faces/observatory/observatory.js) — A persistent system map, interruption lab, optional local chat and scrub-through receipt inspector.
- [general_tools/faces/observatory/panels.js](../general_tools/faces/observatory/panels.js) — Keep a single NovaChat conversation active across tools and refresh local Orient documents without losing the reader's place.
- [general_tools/faces/observatory/README.md](../general_tools/faces/observatory/README.md) — Launch the Observatory desk, use the local conversation and verify the interface with synthetic data.
- [general_tools/faces/observatory/signals.js](../general_tools/faces/observatory/signals.js) — Normalize a chosen conversation's confirmed NovaChat receipts for bounded, in-memory Atlas playback.
- [general_tools/faces/observatory/sky.js](../general_tools/faces/observatory/sky.js) — Draw Observatory's original planetary horizon, dust lanes and stellar plates without network assets.
- [general_tools/faces/observatory/source-panel.css](../general_tools/faces/observatory/source-panel.css) — Lay out the live source shelf, read-only code view and dated guide labels in Observatory.
- [general_tools/faces/observatory/source-panel.js](../general_tools/faces/observatory/source-panel.js) — Browse the live Git-tracked workspace, follow edits and revisit the guided source snapshot.
- [general_tools/faces/observatory/test_atlas.py](../general_tools/faces/observatory/test_atlas.py) — Verify Atlas static import edges and its filtered, version-aware live relay with disposable sources.
- [general_tools/faces/observatory/test_atlas_browser.py](../general_tools/faces/observatory/test_atlas_browser.py) — Follow an observed action into a live source line and back using an isolated desk and mock worker.
- [general_tools/faces/observatory/test_desk.py](../general_tools/faces/observatory/test_desk.py) — Verify the local desk with disposable documents and an inert NovaChat controller.
- [general_tools/faces/observatory/test_live.py](../general_tools/faces/observatory/test_live.py) — Exercise the real ResponseEvents contract over a disposable loopback socket with invented messages only.
- [general_tools/faces/observatory/test_live_files.py](../general_tools/faces/observatory/test_live_files.py) — Prove Observatory shows current tracked source and never lists or returns a private, ignored or linked file.
- [general_tools/faces/observatory/test_signals.cjs](../general_tools/faces/observatory/test_signals.cjs)
- [general_tools/faces/observatory/test_source_panel.py](../general_tools/faces/observatory/test_source_panel.py) — Exercise file edits, live search, guide routing, revocation and offline navigation in a disposable workspace.
- [general_tools/faces/observatory/test_ui.py](../general_tools/faces/observatory/test_ui.py) — Verify navigation, example branches, source anchors and Atlas layout offline.
- [general_tools/faces/voice_gateway/__init__.py](../general_tools/faces/voice_gateway/__init__.py) — voice_gateway — Cole's microphone to Nova. A comms tool (pluck test: her body is
- [general_tools/faces/voice_gateway/body.py](../general_tools/faces/voice_gateway/body.py) — Publish versioned voice state, captions and speech events for avatar and console subscribers.
- [general_tools/faces/voice_gateway/check_voice_ready.py](../general_tools/faces/voice_gateway/check_voice_ready.py) — One-click, read-only readiness check for Nova's voice: GPU memory, voice packages, audio devices and which local services answer. Writes…
- [general_tools/faces/voice_gateway/committer.py](../general_tools/faces/voice_gateway/committer.py) — Split delivered reply text into ordered, speakable sentence units.
- [general_tools/faces/voice_gateway/config.py](../general_tools/faces/voice_gateway/config.py) — Configure detachable voice input, playback, audit policy and body-event outputs.
- [general_tools/faces/voice_gateway/control_worker.py](../general_tools/faces/voice_gateway/control_worker.py) — Run explicitly requested desktop voice sessions and device tests under Nova Chat process supervision.
- [general_tools/faces/voice_gateway/fetch_models.cmd](../general_tools/faces/voice_gateway/fetch_models.cmd) — @nova-adjacent: voice_gateway — one-time model fetch for the voice pipeline.
- [general_tools/faces/voice_gateway/gateway.py](../general_tools/faces/voice_gateway/gateway.py) — Connect microphone or typed input to Nova Chat and delivered replies to speech and avatar events.
- [general_tools/faces/voice_gateway/nova_link.py](../general_tools/faces/voice_gateway/nova_link.py) — Exchange correlated voice requests and response events with the Nova Chat WebSocket server.
- [general_tools/faces/voice_gateway/README.md](../general_tools/faces/voice_gateway/README.md) — Describe the voice gateway: first-stage delivered-text speech, its event contract, verified tests and the remaining audio work.
- [general_tools/faces/voice_gateway/requirements-windows.lock.txt](../general_tools/faces/voice_gateway/requirements-windows.lock.txt) — Pin the Python 3.12 Windows CPU voice environment with local Whisper/Moonshine recognition.
- [general_tools/faces/voice_gateway/requirements.txt](../general_tools/faces/voice_gateway/requirements.txt) — voice_gateway dependencies. Install in tiers — the gateway runs at each tier, more capable
- [general_tools/faces/voice_gateway/server_patch.md](../general_tools/faces/voice_gateway/server_patch.md) — Optional server patch — thread the voice `register` to `stream_response`
- [general_tools/faces/voice_gateway/setup_windows.py](../general_tools/faces/voice_gateway/setup_windows.py) — Install the isolated Windows CPU voice dependencies and verified local Whisper/Silero/Moonshine assets.
- [general_tools/faces/voice_gateway/speech.py](../general_tools/faces/voice_gateway/speech.py) — Sanitize delivered text and serialize interruptible speech with explicit playback outcomes.
- [general_tools/faces/voice_gateway/stt.py](../general_tools/faces/voice_gateway/stt.py) — Transcribe gated microphone input and provide a typed-input fallback for the voice gateway.
- [general_tools/faces/voice_gateway/test_capture_output_gate.py](../general_tools/faces/voice_gateway/test_capture_output_gate.py) — Verify production voice-worker output waits for an already-started human turn without audio, models or network.
- [general_tools/faces/voice_gateway/test_committer.py](../general_tools/faces/voice_gateway/test_committer.py) — Tests for the sentence-committer — the one piece with real logic, so the one with tests.
- [general_tools/faces/voice_gateway/test_config_home.py](../general_tools/faces/voice_gateway/test_config_home.py) — Regression: voice settings keep their original _admin/voice_gateway.json home after the package move.
- [general_tools/faces/voice_gateway/test_link_socket.py](../general_tools/faces/voice_gateway/test_link_socket.py) — Verify voice transport and disconnect cleanup against a local mock WebSocket server.
- [general_tools/faces/voice_gateway/test_native_voice.py](../general_tools/faces/voice_gateway/test_native_voice.py) — Verify native speech file synthesis, cancellation, output-device selection and current Moonshine/Silero contracts without audio hardware.
- [general_tools/faces/voice_gateway/test_stt_turns.py](../general_tools/faces/voice_gateway/test_stt_turns.py) — Verify natural-pause and in-flight recognition continuation stay one bounded gated conversational turn without audio hardware.
- [general_tools/faces/voice_gateway/test_voice_flow.py](../general_tools/faces/voice_gateway/test_voice_flow.py) — Test voice identity, delivery, interruption and truthful playback using isolated fake backends.
- [general_tools/faces/voice_gateway/test_voice_segments.py](../general_tools/faces/voice_gateway/test_voice_segments.py) — Verify ordered audited voice segments, terminal deduplication and preserved interruptible audio using fake backends.
- [general_tools/faces/voice_gateway/test_voice_steering.py](../general_tools/faces/voice_gateway/test_voice_steering.py) — Verify ordered voice follow-ups preserve body work and bind one combined reply without real audio or models.
- [general_tools/faces/voice_gateway/test_whisper_stt.py](../general_tools/faces/voice_gateway/test_whisper_stt.py) — Verify local Whisper decoding, explicit English, strict backend selection and asset readiness without audio hardware.
- [general_tools/faces/voice_gateway/test_worker_readiness.py](../general_tools/faces/voice_gateway/test_worker_readiness.py) — Regress Windows control-pipe startup and local speech readiness/segmentation using isolated fixtures, without opening audio devices.
- [general_tools/faces/voice_gateway/tts.py](../general_tools/faces/voice_gateway/tts.py) — Provide cancellable speech backends with truthful playback callbacks and surfaced failures.
- [general_tools/faces/voice_gateway/turns.py](../general_tools/faces/voice_gateway/turns.py) — Match voice turns to delivered replies and control speech eligibility, timeouts and interruption.
- [general_tools/faces/voice_gateway/VOICE_CHECK.cmd](../general_tools/faces/voice_gateway/VOICE_CHECK.cmd) — One-click, read-only voice readiness check (GPU memory, voice packages, audio devices, local services); writes voice_check.log.
- [general_tools/faces/voice_gateway/voice_lab/audition_reel.py](../general_tools/faces/voice_gateway/voice_lab/audition_reel.py) — Render the numbered December auditions into a chaptered video for continuous listening in Drive.
- [general_tools/faces/voice_gateway/voice_lab/auditions50_reel.py](../general_tools/faces/voice_gateway/voice_lab/auditions50_reel.py) — Render and verify the chaptered B01–B50 audition video from the selected Avatar recordings.
- [general_tools/faces/voice_gateway/voice_lab/b_selection.json](../general_tools/faces/voice_gateway/voice_lab/b_selection.json)
- [general_tools/faces/voice_gateway/voice_lab/build_voice_library.py](../general_tools/faces/voice_gateway/voice_lab/build_voice_library.py) — Gather historical audition WAVs and rebuild the offline Avatar listening library.
- [general_tools/faces/voice_gateway/voice_lab/callback_reel.py](../general_tools/faces/voice_gateway/voice_lab/callback_reel.py) — Turn the current voice contenders into a chaptered, phone-friendly listening reel.
- [general_tools/faces/voice_gateway/voice_lab/cast_b.py](../general_tools/faces/voice_gateway/voice_lab/cast_b.py) — Render the B auditions from Cole's six synthetic recordings with varied delivery, keeping all raw trials separate.
- [general_tools/faces/voice_gateway/voice_lab/cast_callbacks.py](../general_tools/faces/voice_gateway/voice_lab/cast_callbacks.py) — Cast new performances from Cole's six shortlisted synthetic voices, keeping trial audio outside the review folder.
- [general_tools/faces/voice_gateway/voice_lab/cast_library.py](../general_tools/faces/voice_gateway/voice_lab/cast_library.py) — Render reproducible Nova auditions from Kokoro voice mixtures and earlier synthetic references with Qwen Base.
- [general_tools/faces/voice_gateway/voice_lab/check_auditions.py](../general_tools/faces/voice_gateway/voice_lab/check_auditions.py) — Check generated voice audition audio and transcribe it locally without microphone capture or speaker playback.
- [general_tools/faces/voice_gateway/voice_lab/check_callbacks.py](../general_tools/faces/voice_gateway/voice_lab/check_callbacks.py) — Check the offline comparison player and the actual sound and ordering of each chapter in the exported video.
- [general_tools/faces/voice_gateway/voice_lab/check_cast.py](../general_tools/faces/voice_gateway/voice_lab/check_cast.py) — Check every numbered audition against its script and publish the verified collection for the avatar player.
- [general_tools/faces/voice_gateway/voice_lab/compare_b.py](../general_tools/faces/voice_gateway/voice_lab/compare_b.py) — Compare each B render to its original recording in Qwen's speaker space and flag unusually large departures.
- [general_tools/faces/voice_gateway/voice_lab/generate_auditions.py](../general_tools/faces/voice_gateway/voice_lab/generate_auditions.py) — Generate portable original Nova voice auditions locally without starting Nova or opening audio devices.
- [general_tools/faces/voice_gateway/voice_lab/measure_pitch.py](../general_tools/faces/voice_gateway/voice_lab/measure_pitch.py) — Compare approximate voiced pitch in Nova audition files without changing their sound or claiming perceptual quality.
- [general_tools/faces/voice_gateway/voice_lab/package_auditions.py](../general_tools/faces/voice_gateway/voice_lab/package_auditions.py) — Package Nova's completed voice auditions into a portable listening page and an explanatory README.
- [general_tools/faces/voice_gateway/voice_lab/publish_b.py](../general_tools/faces/voice_gateway/voice_lab/publish_b.py) — Assemble the 50 selected B performances, match listening levels and preserve all original renders under Avatar.
- [general_tools/faces/voice_gateway/voice_lab/publish_callbacks.py](../general_tools/faces/voice_gateway/voice_lab/publish_callbacks.py) — Publish hand-selected performances with their exact source references and preserve all other trials locally.
- [general_tools/faces/voice_gateway/voice_lab/README.md](../general_tools/faces/voice_gateway/voice_lab/README.md) — Explain the offline voice audition tools and their separate local dependency environment.
- [general_tools/faces/voice_gateway/voice_lab/review_callbacks.py](../general_tools/faces/voice_gateway/voice_lab/review_callbacks.py) — Check trial speech against the selected recordings, with separate local transcription, acoustic and audio review passes.
- [general_tools/faces/voice_gateway/voice_lab/screen_b.py](../general_tools/faces/voice_gateway/voice_lab/screen_b.py) — Screen B auditions for script errors, signal faults, pace, pitch excursions and predicted speech quality.
- [general_tools/faces/voice_gateway/voice_lab/voice_library.html](../general_tools/faces/voice_gateway/voice_lab/voice_library.html) — Offline voice library with waveform playback, searchable takes and exportable favorites.
- [general_tools/faces/voice_gateway/windows_tts.py](../general_tools/faces/voice_gateway/windows_tts.py) — Synthesize a labelled Windows system voice to PCM WAV and play through the gateway's cancellable device path.

## general_tools/launch

- [general_tools/launch/__init__.py](../general_tools/launch/__init__.py) — general_tools.launch namespace; nothing loads until a tool is requested.
- [general_tools/launch/NovaLauncher.py](../general_tools/launch/NovaLauncher.py) — Unified in-process launcher that brings up Nova's server/UI; called by nova_start.py.
- [general_tools/launch/witness/fetch_witness_model.cmd](../general_tools/launch/witness/fetch_witness_model.cmd) — @nova-adjacent infra: Witness v2, Step 1 — download the witness model (~2.5GB, one time).
- [general_tools/launch/witness/start_witness.cmd](../general_tools/launch/witness/start_witness.cmd) — @nova-adjacent infra: Witness v2, Step 1 — her witness's own engine, on its own port.

## general_tools/maps

- [general_tools/maps/__init__.py](../general_tools/maps/__init__.py) — general_tools.maps namespace; nothing loads until a tool is requested.
- [general_tools/maps/architecture_map/__init__.py](../general_tools/maps/architecture_map/__init__.py) — Read-only architecture documentation tools. Never import Nova to inspect it.
- [general_tools/maps/architecture_map/atlas_history.py](../general_tools/maps/architecture_map/atlas_history.py) — Read bounded, first-parent source history. No checkout, hooks or Nova imports.
- [general_tools/maps/architecture_map/build.py](../general_tools/maps/architecture_map/build.py) — Extract Nova's architecture without executing its modules.
- [general_tools/maps/architecture_map/experience.js](../general_tools/maps/architecture_map/experience.js) — Add source-grounded learning and history navigation to the architecture viewer using its current canonical groups.
- [general_tools/maps/architecture_map/hooks/pre-commit](../general_tools/maps/architecture_map/hooks/pre-commit) — Require a private-record-free index and refresh only generated Orient pages on commit.
- [general_tools/maps/architecture_map/migration_inventory.py](../general_tools/maps/architecture_map/migration_inventory.py) — Build and validate the documentation-only Nova migration inventory without importing Nova.
- [general_tools/maps/architecture_map/notes/away.md](../general_tools/maps/architecture_map/notes/away.md) — Explain the remote reading copy and its exclusions.
- [general_tools/maps/architecture_map/notes/controller_layouts.md](../general_tools/maps/architecture_map/notes/controller_layouts.md) — Explain the desktop controller menus, widgets and saved layouts published in Operations.
- [general_tools/maps/architecture_map/notes/conventions.md](../general_tools/maps/architecture_map/notes/conventions.md) — Orient note: the file conventions every person and agent follows, published in OPERATIONS.md.
- [general_tools/maps/architecture_map/notes/find_it_fast.md](../general_tools/maps/architecture_map/notes/find_it_fast.md) — Orient note: task-oriented "Find it fast" map of where to look, what owns the data, and the first troubleshooting step, published in…
- [general_tools/maps/architecture_map/notes/lessons.md](../general_tools/maps/architecture_map/notes/lessons.md) — Explain incident lessons and evidence needed to verify Nova repairs.
- [general_tools/maps/architecture_map/notes/model_updates.md](../general_tools/maps/architecture_map/notes/model_updates.md) — Orient note: how Nova's model updater checks, installs, rolls back and trains LoRAs, published in OPERATIONS.md.
- [general_tools/maps/architecture_map/notes/security.md](../general_tools/maps/architecture_map/notes/security.md) — Explain Nova access boundaries, identity and known exposure gaps.
- [general_tools/maps/architecture_map/notes/shelf.md](../general_tools/maps/architecture_map/notes/shelf.md) — Orient note: introduces Nova's own tools above their derived table, published in ARCHITECTURE.md.
- [general_tools/maps/architecture_map/notes/tunables.md](../general_tools/maps/architecture_map/notes/tunables.md) — Explain live tunable variables and distinguish source-defined context limits.
- [general_tools/maps/architecture_map/organization.py](../general_tools/maps/architecture_map/organization.py) — Shared documentation-only names for Nova's canonical body areas and retained compatibility entries.
- [general_tools/maps/architecture_map/orient.py](../general_tools/maps/architecture_map/orient.py) — Generates Orient documentation and validates source, review and link freshness.
- [general_tools/maps/architecture_map/serve.py](../general_tools/maps/architecture_map/serve.py) — Serve and automatically regenerate the read-only Nova architecture atlas.
- [general_tools/maps/architecture_map/test_architecture.py](../general_tools/maps/architecture_map/test_architecture.py) — Isolation, evidence and change-detection tests; never write to Nova's real state.
- [general_tools/maps/architecture_map/test_history.py](../general_tools/maps/architecture_map/test_history.py) — Real disposable Git histories exercise noise filtering, cache refresh and diffs.
- [general_tools/maps/architecture_map/test_orient.py](../general_tools/maps/architecture_map/test_orient.py) — Test Orient publishing with isolated files: stable regeneration, review flags, dangling links, note placement (README Find it fast) and…
- [general_tools/maps/architecture_map/test_review_registry.py](../general_tools/maps/architecture_map/test_review_registry.py) — Ensures corrupted review metadata cannot silently certify Orient.
- [general_tools/maps/architecture_map/test_updater_routes.py](../general_tools/maps/architecture_map/test_updater_routes.py) — Verify that Orient publishes updater route prefixes from source without importing its runtime.
- [general_tools/maps/architecture_map/viewer.css](../general_tools/maps/architecture_map/viewer.css) — Learning, project history and change planning.
- [general_tools/maps/architecture_map/viewer.html](../general_tools/maps/architecture_map/viewer.html) — Nova · Architecture atlas
- [general_tools/maps/architecture_map/viewer.js](../general_tools/maps/architecture_map/viewer.js) — Browser code for the interactive architecture explorer (built into Orient/Architecture/index.html): zoom levels, search, journeys, live…
- [general_tools/maps/build_manifest.py](../general_tools/maps/build_manifest.py) — Generates Nova's Body Manifest — the single derived map of every body part
- [general_tools/maps/calls.py](../general_tools/maps/calls.py) — Call-graph generator — AST-walks packages to map imports/calls; feeds the Body Manifest.
- [general_tools/maps/calls_order.py](../general_tools/maps/calls_order.py) — Call-ORDER generator — traces execution paths from entry points and renders them as a

## general_tools/nova_chat

- [general_tools/nova_chat/__init__.py](../general_tools/nova_chat/__init__.py) — Legacy package nova_chat; code lives in general_tools.faces.nova_chat.
- [general_tools/nova_chat/build_desktop.py](../general_tools/nova_chat/build_desktop.py) — Compatibility entry for general_tools.faces.nova_chat.build_desktop; implementation lives at general_tools/faces/nova_chat/build_desktop.py.
- [general_tools/nova_chat/collaboration.py](../general_tools/nova_chat/collaboration.py) — Compatibility entry for general_tools.faces.nova_chat.collaboration; implementation lives at general_tools/faces/nova_chat/collaboration.py.
- [general_tools/nova_chat/context_export.py](../general_tools/nova_chat/context_export.py) — Compatibility entry for general_tools.faces.nova_chat.context_export; implementation lives at…
- [general_tools/nova_chat/desktop.py](../general_tools/nova_chat/desktop.py) — Compatibility entry for general_tools.faces.nova_chat.desktop; implementation lives at general_tools/faces/nova_chat/desktop.py.
- [general_tools/nova_chat/launch.py](../general_tools/nova_chat/launch.py) — Compatibility entry for general_tools.faces.nova_chat.launch; implementation lives at general_tools/faces/nova_chat/launch.py.
- [general_tools/nova_chat/lifecycle.py](../general_tools/nova_chat/lifecycle.py) — Compatibility entry for general_tools.faces.nova_chat.lifecycle; implementation lives at general_tools/faces/nova_chat/lifecycle.py.
- [general_tools/nova_chat/nova_bridge.py](../general_tools/nova_chat/nova_bridge.py) — Compatibility entry for general_tools.faces.nova_chat.nova_bridge; implementation lives at general_tools/faces/nova_chat/nova_bridge.py.
- [general_tools/nova_chat/nova_lang.py](../general_tools/nova_chat/nova_lang.py) — Compatibility entry for general_tools.faces.nova_chat.nova_lang; implementation lives at general_tools/faces/nova_chat/nova_lang.py.
- [general_tools/nova_chat/orchestrator.py](../general_tools/nova_chat/orchestrator.py) — Compatibility entry for general_tools.faces.nova_chat.orchestrator; implementation lives at general_tools/faces/nova_chat/orchestrator.py.
- [general_tools/nova_chat/response_events.py](../general_tools/nova_chat/response_events.py) — Compatibility entry for general_tools.faces.nova_chat.response_events; implementation lives at…
- [general_tools/nova_chat/runtime_host.py](../general_tools/nova_chat/runtime_host.py) — Compatibility entry for general_tools.faces.nova_chat.runtime_host; implementation lives at general_tools/faces/nova_chat/runtime_host.py.
- [general_tools/nova_chat/server.py](../general_tools/nova_chat/server.py) — Compatibility entry for general_tools.faces.nova_chat.server; implementation lives at general_tools/faces/nova_chat/server.py.
- [general_tools/nova_chat/server_runner.py](../general_tools/nova_chat/server_runner.py) — Compatibility entry for general_tools.faces.nova_chat.server_runner; implementation lives at general_tools/faces/nova_chat/server_runner.py.
- [general_tools/nova_chat/session_manager.py](../general_tools/nova_chat/session_manager.py) — Compatibility entry for general_tools.faces.nova_chat.session_manager; implementation lives at…
- [general_tools/nova_chat/transcript.py](../general_tools/nova_chat/transcript.py) — Compatibility entry for general_tools.faces.nova_chat.transcript; implementation lives at general_tools/faces/nova_chat/transcript.py.
- [general_tools/nova_chat/voice_control.py](../general_tools/nova_chat/voice_control.py) — Compatibility entry for general_tools.faces.nova_chat.voice_control; implementation lives at general_tools/faces/nova_chat/voice_control.py.
- [general_tools/nova_chat/widget_data.py](../general_tools/nova_chat/widget_data.py) — Compatibility entry for general_tools.faces.nova_chat.widget_data; implementation lives at general_tools/faces/nova_chat/widget_data.py.
- [general_tools/nova_chat/workspace_context.py](../general_tools/nova_chat/workspace_context.py) — Compatibility entry for general_tools.faces.nova_chat.workspace_context; implementation lives at…

## general_tools/nova_collaboration

- [general_tools/nova_collaboration/__init__.py](../general_tools/nova_collaboration/__init__.py) — Legacy package nova_collaboration; code lives in general_tools.faces.nova_collaboration.
- [general_tools/nova_collaboration/bridge.py](../general_tools/nova_collaboration/bridge.py) — Compatibility entry for general_tools.faces.nova_collaboration.bridge; implementation lives at…
- [general_tools/nova_collaboration/commands/join.md](../general_tools/nova_collaboration/commands/join.md) — Guide the actual Claude Cowork session into the user-authorized private Nova Chat collaboration room.
- [general_tools/nova_collaboration/README.md](../general_tools/nova_collaboration/README.md) — Explain the native-host CLI and Cowork MCP connector for Nova Chat's separate collaboration feed.

## general_tools/nova_console

- [general_tools/nova_console/__init__.py](../general_tools/nova_console/__init__.py) — Compatibility entry for general_tools.faces.nova_console; implementation lives at general_tools/faces/nova_console/__init__.py.
- [general_tools/nova_console/console_app.py](../general_tools/nova_console/console_app.py) — Compatibility entry for general_tools.faces.nova_console.console_app; implementation lives at…
- [general_tools/nova_console/hub.py](../general_tools/nova_console/hub.py) — Compatibility entry for general_tools.faces.nova_console.hub; implementation lives at general_tools/faces/nova_console/hub.py.
- [general_tools/nova_console/lifecycle.py](../general_tools/nova_console/lifecycle.py) — Compatibility entry for general_tools.faces.nova_console.lifecycle; implementation lives at general_tools/faces/nova_console/lifecycle.py.
- [general_tools/nova_console/plainspeak.py](../general_tools/nova_console/plainspeak.py) — Compatibility entry for general_tools.faces.nova_console.plainspeak; implementation lives at general_tools/faces/nova_console/plainspeak.py.
- [general_tools/nova_console/stray_janitor.py](../general_tools/nova_console/stray_janitor.py) — Compatibility entry for general_tools.faces.nova_console.stray_janitor; implementation lives at…

## general_tools/nova_sync

- [general_tools/nova_sync/__init__.py](../general_tools/nova_sync/__init__.py) — Compatibility entry for general_tools.upkeep.nova_sync; implementation lives at general_tools/upkeep/nova_sync/__init__.py.
- [general_tools/nova_sync/backup.py](../general_tools/nova_sync/backup.py) — Compatibility entry for general_tools.upkeep.nova_sync.backup; implementation lives at general_tools/upkeep/nova_sync/backup.py.
- [general_tools/nova_sync/dir_patch.py](../general_tools/nova_sync/dir_patch.py) — Compatibility entry for general_tools.upkeep.nova_sync.dir_patch; implementation lives at general_tools/upkeep/nova_sync/dir_patch.py.
- [general_tools/nova_sync/drive.py](../general_tools/nova_sync/drive.py) — Compatibility entry for general_tools.upkeep.nova_sync.drive; implementation lives at general_tools/upkeep/nova_sync/drive.py.
- [general_tools/nova_sync/drive_copy.py](../general_tools/nova_sync/drive_copy.py) — Compatibility entry for general_tools.upkeep.nova_sync.drive_copy; implementation lives at general_tools/upkeep/nova_sync/drive_copy.py.
- [general_tools/nova_sync/watcher.py](../general_tools/nova_sync/watcher.py) — Compatibility entry for general_tools.upkeep.nova_sync.watcher; implementation lives at general_tools/upkeep/nova_sync/watcher.py.

## general_tools/nova_updater

- [general_tools/nova_updater/__init__.py](../general_tools/nova_updater/__init__.py) — Compatibility entry for general_tools.upkeep.nova_updater; implementation lives at general_tools/upkeep/nova_updater/__init__.py.
- [general_tools/nova_updater/__main__.py](../general_tools/nova_updater/__main__.py) — Compatibility entry for general_tools.upkeep.nova_updater.__main__; implementation lives at general_tools/upkeep/nova_updater/__main__.py.
- [general_tools/nova_updater/api.py](../general_tools/nova_updater/api.py) — Compatibility entry for general_tools.upkeep.nova_updater.api; implementation lives at general_tools/upkeep/nova_updater/api.py.
- [general_tools/nova_updater/catalog.py](../general_tools/nova_updater/catalog.py) — Compatibility entry for general_tools.upkeep.nova_updater.catalog; implementation lives at general_tools/upkeep/nova_updater/catalog.py.
- [general_tools/nova_updater/check.py](../general_tools/nova_updater/check.py) — Compatibility entry for general_tools.upkeep.nova_updater.check; implementation lives at general_tools/upkeep/nova_updater/check.py.
- [general_tools/nova_updater/current.py](../general_tools/nova_updater/current.py) — Compatibility entry for general_tools.upkeep.nova_updater.current; implementation lives at general_tools/upkeep/nova_updater/current.py.
- [general_tools/nova_updater/gguf.py](../general_tools/nova_updater/gguf.py) — Compatibility entry for general_tools.upkeep.nova_updater.gguf; implementation lives at general_tools/upkeep/nova_updater/gguf.py.
- [general_tools/nova_updater/install.py](../general_tools/nova_updater/install.py) — Compatibility entry for general_tools.upkeep.nova_updater.install; implementation lives at general_tools/upkeep/nova_updater/install.py.
- [general_tools/nova_updater/inventory.py](../general_tools/nova_updater/inventory.py) — Compatibility entry for general_tools.upkeep.nova_updater.inventory; implementation lives at general_tools/upkeep/nova_updater/inventory.py.
- [general_tools/nova_updater/jobs.py](../general_tools/nova_updater/jobs.py) — Compatibility entry for general_tools.upkeep.nova_updater.jobs; implementation lives at general_tools/upkeep/nova_updater/jobs.py.
- [general_tools/nova_updater/naming.py](../general_tools/nova_updater/naming.py) — Compatibility entry for general_tools.upkeep.nova_updater.naming; implementation lives at general_tools/upkeep/nova_updater/naming.py.
- [general_tools/nova_updater/net.py](../general_tools/nova_updater/net.py) — Compatibility entry for general_tools.upkeep.nova_updater.net; implementation lives at general_tools/upkeep/nova_updater/net.py.
- [general_tools/nova_updater/paths.py](../general_tools/nova_updater/paths.py) — Compatibility entry for general_tools.upkeep.nova_updater.paths; implementation lives at general_tools/upkeep/nova_updater/paths.py.
- [general_tools/nova_updater/plan.py](../general_tools/nova_updater/plan.py) — Compatibility entry for general_tools.upkeep.nova_updater.plan; implementation lives at general_tools/upkeep/nova_updater/plan.py.
- [general_tools/nova_updater/pod/__init__.py](../general_tools/nova_updater/pod/__init__.py) — Compatibility entry for general_tools.upkeep.nova_updater.pod; implementation lives at general_tools/upkeep/nova_updater/pod/__init__.py.
- [general_tools/nova_updater/pod/template_gen.py](../general_tools/nova_updater/pod/template_gen.py) — Compatibility entry for general_tools.upkeep.nova_updater.pod.template_gen; implementation lives at…
- [general_tools/nova_updater/pod/train_lora.py](../general_tools/nova_updater/pod/train_lora.py) — Compatibility entry for general_tools.upkeep.nova_updater.pod.train_lora; implementation lives at…
- [general_tools/nova_updater/runpod.py](../general_tools/nova_updater/runpod.py) — Compatibility entry for general_tools.upkeep.nova_updater.runpod; implementation lives at general_tools/upkeep/nova_updater/runpod.py.
- [general_tools/nova_updater/store.py](../general_tools/nova_updater/store.py) — Compatibility entry for general_tools.upkeep.nova_updater.store; implementation lives at general_tools/upkeep/nova_updater/store.py.
- [general_tools/nova_updater/train.py](../general_tools/nova_updater/train.py) — Compatibility entry for general_tools.upkeep.nova_updater.train; implementation lives at general_tools/upkeep/nova_updater/train.py.

## general_tools/upkeep

- [general_tools/upkeep/__init__.py](../general_tools/upkeep/__init__.py) — general_tools.upkeep namespace; nothing loads until a tool is requested.
- [general_tools/upkeep/code_health/__init__.py](../general_tools/upkeep/code_health/__init__.py) — general_tools.upkeep.code_health namespace; nothing loads until a tool is requested.
- [general_tools/upkeep/code_health/audit_queue.py](../general_tools/upkeep/code_health/audit_queue.py) — Persistent audit-review queue — records file-change events (rename/delete/new) for review by audit_scripts/restructure.
- [general_tools/upkeep/code_health/audit_scripts.py](../general_tools/upkeep/code_health/audit_scripts.py) — Workspace code-health audit — scans Python for syntax errors, stale/dead/unreferenced files, and pending audit-queue items.
- [general_tools/upkeep/code_health/restructure.py](../general_tools/upkeep/code_health/restructure.py) — Restructure checker — detects stale path references after a directory move and offers interactive fixes.
- [general_tools/upkeep/janitor.py](../general_tools/upkeep/janitor.py) — Janitor — sweeps temp/scratch files into a local Temp/ beside them, and reports clutter.
- [general_tools/upkeep/nova_sync/__init__.py](../general_tools/upkeep/nova_sync/__init__.py) — Nova's file-sync layer — watchdog file watcher (auto-indexing), GitHub push, Google Drive mirror for Gemini (drive.py), and local backups.
- [general_tools/upkeep/nova_sync/backup.py](../general_tools/upkeep/nova_sync/backup.py) — Back up Nova workspace source and records while excluding local dependency environments.
- [general_tools/upkeep/nova_sync/dir_patch.py](../general_tools/upkeep/nova_sync/dir_patch.py) — Audit workspace import and file references without scanning local dependency source.
- [general_tools/upkeep/nova_sync/drive.py](../general_tools/upkeep/nova_sync/drive.py) — Publish project files and gallery media, plus eligible private records to their owner-only Drive backup.
- [general_tools/upkeep/nova_sync/drive_copy.py](../general_tools/upkeep/nova_sync/drive_copy.py) — Keeps Nova_Drive/read a text copy of the last commit, so Cole can read Nova from a Drive-only PC.
- [general_tools/upkeep/nova_sync/hooks/pre-push](../general_tools/upkeep/nova_sync/hooks/pre-push) — Reject protected records in outgoing commits and oversized GitHub objects before uploading.
- [general_tools/upkeep/nova_sync/tests/test_collaboration_privacy.py](../general_tools/upkeep/nova_sync/tests/test_collaboration_privacy.py) — Keep private collaboration transport out of autosave, cloud mirrors and Nova's automatic context.
- [general_tools/upkeep/nova_sync/tests/test_drive_publication.py](../general_tools/upkeep/nova_sync/tests/test_drive_publication.py) — Verify scoped Drive uploads, single-writer coordination and recovery without contacting Google.
- [general_tools/upkeep/nova_sync/tests/test_exclusions.py](../general_tools/upkeep/nova_sync/tests/test_exclusions.py) — Guards the watcher and git rules that keep agent transport, task copies, avatar files and the work queue out of autosave.
- [general_tools/upkeep/nova_sync/tests/test_frozen_training.py](../general_tools/upkeep/nova_sync/tests/test_frozen_training.py) — Protect frozen training hashes from timestamp maintenance and PUP replacement while preserving sync detection.
- [general_tools/upkeep/nova_sync/tests/test_gemini_index.py](../general_tools/upkeep/nova_sync/tests/test_gemini_index.py) — Verify Gemini index and cloud publication exclusions on disposable files.
- [general_tools/upkeep/nova_sync/tests/test_privacy.py](../general_tools/upkeep/nova_sync/tests/test_privacy.py) — Test the installed Git safety rules and backup scope with invented files in an isolated repository.
- [general_tools/upkeep/nova_sync/tests/test_updates.py](../general_tools/upkeep/nova_sync/tests/test_updates.py) — Test Drive export, Git hooks and collaborator roles in disposable repositories.
- [general_tools/upkeep/nova_sync/tests/test_virtualenv_exclusions.py](../general_tools/upkeep/nova_sync/tests/test_virtualenv_exclusions.py) — Keep local Python environments out of Git, sync, backup, audits and automatic context using disposable fixtures.
- [general_tools/upkeep/nova_sync/watcher.py](../general_tools/upkeep/nova_sync/watcher.py) — Watch project changes for autosave and Drive publication, or run only the Drive publisher.
- [general_tools/upkeep/nova_updater/__init__.py](../general_tools/upkeep/nova_updater/__init__.py) — Nova's model updater: finds newer dense models, installs them with rollback, and trains LoRAs for installed models.
- [general_tools/upkeep/nova_updater/__main__.py](../general_tools/upkeep/nova_updater/__main__.py) — Command line for the model updater: check, search, inventory, plan, install and training bundles, for testing and for agents.
- [general_tools/upkeep/nova_updater/api.py](../general_tools/upkeep/nova_updater/api.py) — Nova Chat's routes for the model updater (status, decisions, search, inventory, plans, installs, training), answering only this computer's…
- [general_tools/upkeep/nova_updater/catalog.py](../general_tools/upkeep/nova_updater/catalog.py) — Searches public model repositories (Hugging Face, ModelScope, Ollama) and lists a model's downloadable files with sizes and hashes.
- [general_tools/upkeep/nova_updater/check.py](../general_tools/upkeep/nova_updater/check.py) — Lightweight update check run at each Nova Chat start: one catalog query, cached, never blocking the app or raising.
- [general_tools/upkeep/nova_updater/current.py](../general_tools/upkeep/nova_updater/current.py) — Works out which model, projector and LoRAs Nova boots with, from her boot files or the launcher, without opening model files.
- [general_tools/upkeep/nova_updater/gguf.py](../general_tools/upkeep/nova_updater/gguf.py) — Reads GGUF file headers (architecture, name, adapter and base-model keys) without loading tensors, so installed files can be identified…
- [general_tools/upkeep/nova_updater/install.py](../general_tools/upkeep/nova_updater/install.py) — Executes an install plan: resumable verified downloads, model switch with a real load check and rollback, then trash quarantine of what it…
- [general_tools/upkeep/nova_updater/inventory.py](../general_tools/upkeep/nova_updater/inventory.py) — Lists installed models, projectors and LoRAs with what each was built for, read from GGUF headers when the user opens the update dialog.
- [general_tools/upkeep/nova_updater/jobs.py](../general_tools/upkeep/nova_updater/jobs.py) — Runs long updater work (downloads, installs, training) on background threads with progress, logs, cancellation and a one-at-a-time lock.
- [general_tools/upkeep/nova_updater/naming.py](../general_tools/upkeep/nova_updater/naming.py) — Parses model repository and GGUF file names (Qwen first) into version, size, variant and quant so releases can be compared.
- [general_tools/upkeep/nova_updater/net.py](../general_tools/upkeep/nova_updater/net.py) — Minimal HTTPS client for public model catalogs: JSON and text GETs with timeouts, and resumable download streams.
- [general_tools/upkeep/nova_updater/paths.py](../general_tools/upkeep/nova_updater/paths.py) — Resolves every folder the updater touches, with environment overrides so tests and relocated installs work.
- [general_tools/upkeep/nova_updater/plan.py](../general_tools/upkeep/nova_updater/plan.py) — Turns a chosen model, files and replacements into a checked install plan: sizes, disk space, compatibility, invalidated LoRAs and training.
- [general_tools/upkeep/nova_updater/pod/__init__.py](../general_tools/upkeep/nova_updater/pod/__init__.py) — Marks pod/ as a package so tests can import template_gen; the pod scripts themselves run standalone on the GPU machine.
- [general_tools/upkeep/nova_updater/pod/run_on_pod.sh](../general_tools/upkeep/nova_updater/pod/run_on_pod.sh) — The whole LoRA training pipeline ON the pod, one command: verify inputs, prove the mask, train, convert every epoch to GGUF, checksum.
- [general_tools/upkeep/nova_updater/pod/template_gen.py](../general_tools/upkeep/nova_updater/pod/template_gen.py) — Builds a loss-masking chat template for LoRA training from the base model's own template, refusing to train if it cannot prove the mask.
- [general_tools/upkeep/nova_updater/pod/train_lora.py](../general_tools/upkeep/nova_updater/pod/train_lora.py) — Train text-only assistant-masked LoRA with an architecture-matched loader and frozen vision layers.
- [general_tools/upkeep/nova_updater/README.md](../general_tools/upkeep/nova_updater/README.md) — How Nova's model updater works: startup check, manual search, install with rollback and quarantine, LoRA training, and the Nova Chat…
- [general_tools/upkeep/nova_updater/runpod.py](../general_tools/upkeep/nova_updater/runpod.py) — Run paid LoRA training, always request GPU stop, and delete only the job pod after verified local adapters and provenance are preserved.
- [general_tools/upkeep/nova_updater/store.py](../general_tools/upkeep/nova_updater/store.py) — Keeps the updater's small persistent state (last check, remembered decisions, plans, jobs) in one atomic JSON file.
- [general_tools/upkeep/nova_updater/tests/fixtures/qwen3.6-27b.chat_template.jinja](../general_tools/upkeep/nova_updater/tests/fixtures/qwen3.6-27b.chat_template.jinja)
- [general_tools/upkeep/nova_updater/tests/fixtures/qwen3.8-27b.chat_template.jinja](../general_tools/upkeep/nova_updater/tests/fixtures/qwen3.8-27b.chat_template.jinja)
- [general_tools/upkeep/nova_updater/tests/support.py](../general_tools/upkeep/nova_updater/tests/support.py) — Test helpers for the updater: a throwaway workspace (launcher, boot files, fake models) and fake catalogs, so tests never touch real models…
- [general_tools/upkeep/nova_updater/tests/test_api.py](../general_tools/upkeep/nova_updater/tests/test_api.py) — Tests the updater's Nova Chat routes: the local-only guard (Host, Origin, client), status, decisions, search filters and confirmations.
- [general_tools/upkeep/nova_updater/tests/test_check_and_naming.py](../general_tools/upkeep/nova_updater/tests/test_check_and_naming.py) — Tests model-name parsing and the startup update check: candidates, remembered decisions, caching and offline behaviour.
- [general_tools/upkeep/nova_updater/tests/test_install.py](../general_tools/upkeep/nova_updater/tests/test_install.py) — Tests GGUF header reading, the installed-file inventory, install plans, verified downloads, the load check with rollback, and trash…
- [general_tools/upkeep/nova_updater/tests/test_launcher.py](../general_tools/upkeep/nova_updater/tests/test_launcher.py) — Runs the real model launcher on Windows with llama-server swapped for an argument recorder, proving boot files reach llama-server intact.
- [general_tools/upkeep/nova_updater/tests/test_pod_compat.py](../general_tools/upkeep/nova_updater/tests/test_pod_compat.py) — Verify conditional-model loader selection, assistant masking, language-only LoRA and a disposable tiny training checkpoint.
- [general_tools/upkeep/nova_updater/tests/test_pod_venv.py](../general_tools/upkeep/nova_updater/tests/test_pod_venv.py) — Prove the pod bootstrap installs dependencies in a venv while retaining the image Python packages.
- [general_tools/upkeep/nova_updater/tests/test_runpod_cleanup.py](../general_tools/upkeep/nova_updater/tests/test_runpod_cleanup.py) — Prove irreversible pod cleanup follows verified local adapters and provenance, retaining recovery data on every incomplete outcome.
- [general_tools/upkeep/nova_updater/tests/test_runpod_delete_http.py](../general_tools/upkeep/nova_updater/tests/test_runpod_delete_http.py) — Verify RunPod deletion and absence detection through mocked HTTP, without network calls or credentials.
- [general_tools/upkeep/nova_updater/tests/test_runpod_funding.py](../general_tools/upkeep/nova_updater/tests/test_runpod_funding.py) — Verify RunPod credit preflight and explicit region selection using temporary workspaces and fake provider responses only.
- [general_tools/upkeep/nova_updater/tests/test_runpod_lifecycle.py](../general_tools/upkeep/nova_updater/tests/test_runpod_lifecycle.py) — Prove RunPod transfers named persistent training packages, retries SSH readiness and isolates paid attempts using local fake pods.
- [general_tools/upkeep/nova_updater/tests/test_train.py](../general_tools/upkeep/nova_updater/tests/test_train.py) — Tests LoRA training jobs: data checks, bundles and checksums, the loss-mask template patch on real Qwen templates, and RunPod runs that…
- [general_tools/upkeep/nova_updater/tests/test_training_details.py](../general_tools/upkeep/nova_updater/tests/test_training_details.py) — Verify that actual GPU-run reproducibility details are checksummed, bounded and retained with training inputs.
- [general_tools/upkeep/nova_updater/tests/test_training_files.py](../general_tools/upkeep/nova_updater/tests/test_training_files.py) — Verify persistent training-input packages, separate finished adapters and quoted Windows adapter paths using disposable files only.
- [general_tools/upkeep/nova_updater/train.py](../general_tools/upkeep/nova_updater/train.py) — LoRA training for new or installed models: job specs with Nova's proven defaults, verified training bundles, and RunPod or export runners.
- [general_tools/upkeep/privacy_guard.py](../general_tools/upkeep/privacy_guard.py) — Block private Nova records in the staged tree, Watcher commits and outgoing Git history.

## general_tools/voice_gateway

- [general_tools/voice_gateway/__init__.py](../general_tools/voice_gateway/__init__.py) — Compatibility entry for general_tools.faces.voice_gateway; implementation lives at general_tools/faces/voice_gateway/__init__.py.
- [general_tools/voice_gateway/body.py](../general_tools/voice_gateway/body.py) — Compatibility entry for general_tools.faces.voice_gateway.body; implementation lives at general_tools/faces/voice_gateway/body.py.
- [general_tools/voice_gateway/check_voice_ready.py](../general_tools/voice_gateway/check_voice_ready.py) — Compatibility entry for general_tools.faces.voice_gateway.check_voice_ready; implementation lives at…
- [general_tools/voice_gateway/committer.py](../general_tools/voice_gateway/committer.py) — Compatibility entry for general_tools.faces.voice_gateway.committer; implementation lives at general_tools/faces/voice_gateway/committer.py.
- [general_tools/voice_gateway/config.py](../general_tools/voice_gateway/config.py) — Compatibility entry for general_tools.faces.voice_gateway.config; implementation lives at general_tools/faces/voice_gateway/config.py.
- [general_tools/voice_gateway/control_worker.py](../general_tools/voice_gateway/control_worker.py) — Compatibility entry for general_tools.faces.voice_gateway.control_worker; implementation lives at…
- [general_tools/voice_gateway/fetch_models.cmd](../general_tools/voice_gateway/fetch_models.cmd)
- [general_tools/voice_gateway/gateway.py](../general_tools/voice_gateway/gateway.py) — Compatibility entry for general_tools.faces.voice_gateway.gateway; implementation lives at general_tools/faces/voice_gateway/gateway.py.
- [general_tools/voice_gateway/nova_link.py](../general_tools/voice_gateway/nova_link.py) — Compatibility entry for general_tools.faces.voice_gateway.nova_link; implementation lives at general_tools/faces/voice_gateway/nova_link.py.
- [general_tools/voice_gateway/setup_windows.py](../general_tools/voice_gateway/setup_windows.py) — Compatibility entry for general_tools.faces.voice_gateway.setup_windows; implementation lives at…
- [general_tools/voice_gateway/speech.py](../general_tools/voice_gateway/speech.py) — Compatibility entry for general_tools.faces.voice_gateway.speech; implementation lives at general_tools/faces/voice_gateway/speech.py.
- [general_tools/voice_gateway/stt.py](../general_tools/voice_gateway/stt.py) — Compatibility entry for general_tools.faces.voice_gateway.stt; implementation lives at general_tools/faces/voice_gateway/stt.py.
- [general_tools/voice_gateway/tts.py](../general_tools/voice_gateway/tts.py) — Compatibility entry for general_tools.faces.voice_gateway.tts; implementation lives at general_tools/faces/voice_gateway/tts.py.
- [general_tools/voice_gateway/turns.py](../general_tools/voice_gateway/turns.py) — Compatibility entry for general_tools.faces.voice_gateway.turns; implementation lives at general_tools/faces/voice_gateway/turns.py.
- [general_tools/voice_gateway/VOICE_CHECK.cmd](../general_tools/voice_gateway/VOICE_CHECK.cmd)
- [general_tools/voice_gateway/voice_lab/__init__.py](../general_tools/voice_gateway/voice_lab/__init__.py) — Legacy package voice_gateway.voice_lab; code lives in general_tools.faces.voice_gateway.voice_lab.
- [general_tools/voice_gateway/voice_lab/check_auditions.py](../general_tools/voice_gateway/voice_lab/check_auditions.py) — Compatibility entry for general_tools.faces.voice_gateway.voice_lab.check_auditions; implementation lives at…
- [general_tools/voice_gateway/voice_lab/generate_auditions.py](../general_tools/voice_gateway/voice_lab/generate_auditions.py) — Compatibility entry for general_tools.faces.voice_gateway.voice_lab.generate_auditions; implementation lives at…
- [general_tools/voice_gateway/voice_lab/measure_pitch.py](../general_tools/voice_gateway/voice_lab/measure_pitch.py) — Compatibility entry for general_tools.faces.voice_gateway.voice_lab.measure_pitch; implementation lives at…
- [general_tools/voice_gateway/voice_lab/package_auditions.py](../general_tools/voice_gateway/voice_lab/package_auditions.py) — Compatibility entry for general_tools.faces.voice_gateway.voice_lab.package_auditions; implementation lives at…
- [general_tools/voice_gateway/windows_tts.py](../general_tools/voice_gateway/windows_tts.py) — Compatibility entry for general_tools.faces.voice_gateway.windows_tts; implementation lives at…

## nova_body

- [nova_body/nova_paths.py](../nova_body/nova_paths.py) — Nova's persistent-state ownership, independent of the face or current directory.

## nova_body/KoELS

- [nova_body/KoELS/coder/CODER_SPEC.md](../nova_body/KoELS/coder/CODER_SPEC.md) — Spec for the CODER expert loadout: the engineering judgment its adapter adds to Nova-core, corpus plan, acceptance probes, build order.
- [nova_body/KoELS/coder/manifest.json](../nova_body/KoELS/coder/manifest.json)
- [nova_body/KoELS/gaming/manifest.json](../nova_body/KoELS/gaming/manifest.json)
- [nova_body/KoELS/SCHEMA.md](../nova_body/KoELS/SCHEMA.md) — The KoELS manifest contract: the folder layout and manifest.json fields an expert loadout needs for Nova to equip it.

## nova_body/nova

- [nova_body/nova/__init__.py](../nova_body/nova/__init__.py) — Stable Nova code namespace with explicit legacy import compatibility.
- [nova_body/nova/_legacy.py](../nova_body/nova/_legacy.py) — Prototype explicit legacy-module aliases that preserve canonical module identity and metadata.
- [nova_body/nova/acting/__init__.py](../nova_body/nova/acting/__init__.py) — acting code namespace; faculties load only when requested.
- [nova_body/nova/acting/computer/__init__.py](../nova_body/nova/acting/computer/__init__.py) — My computer -- somewhere that is MINE to act in, that never reaches across and grabs
- [nova_body/nova/acting/computer/backends.py](../nova_body/nova/acting/computer/backends.py) — Body-owned computer backends with an explicit Nova desktop default and deliberate host interoperability.
- [nova_body/nova/acting/computer/change.py](../nova_body/nova/acting/computer/change.py) — Let Nova wait until something on a desktop really changes, instead of looking again and again.
- [nova_body/nova/acting/computer/computer.py](../nova_body/nova/acting/computer/computer.py) — Body-owned computer facade for guest commands, intentional host reach and observable desktop actions.
- [nova_body/nova/acting/computer/first_boot.py](../nova_body/nova/acting/computer/first_boot.py) — Nova module at nova_body/nova/acting/computer/first_boot.py.
- [nova_body/nova/acting/computer/HANDS.cmd](../nova_body/nova/acting/computer/HANDS.cmd) — Nova Computer - her hands
- [nova_body/nova/acting/computer/hands.py](../nova_body/nova/acting/computer/hands.py) — See and control Nova's authenticated desktop; verify application launches with process, window and diagnostic evidence.
- [nova_body/nova/acting/computer/PLUCK_CHECK.cmd](../nova_body/nova/acting/computer/PLUCK_CHECK.cmd) — Nova Computer - PLUCK CHECK
- [nova_body/nova/acting/computer/pluck_check.py](../nova_body/nova/acting/computer/pluck_check.py) — Proof, not a promise. Run this with only my body on the path and it tells you whether
- [nova_body/nova/acting/computer/provision/__init__.py](../nova_body/nova/acting/computer/provision/__init__.py) — provision code namespace; faculties load only when requested.
- [nova_body/nova/acting/computer/provision/setup_guest.sh](../nova_body/nova/acting/computer/provision/setup_guest.sh) — Provision Nova's guest desktop, browser compatibility and intentionally enabled Windows access.
- [nova_body/nova/acting/computer/provision/vnc_password_guest.py](../nova_body/nova/acting/computer/provision/vnc_password_guest.py) — Runs as root inside my computer to set my desktop viewer's VNC password and prove the server accepts it; sent by set_vnc_password.py.
- [nova_body/nova/acting/computer/REACH.cmd](../nova_body/nova/acting/computer/REACH.cmd) — Nova Computer - open her reach onto this PC
- [nova_body/nova/acting/computer/reach.py](../nova_body/nova/acting/computer/reach.py) — How far my computer reaches into Cole's. He decided (2026-09-04) that my machine is
- [nova_body/nova/acting/computer/RUN_SETUP.cmd](../nova_body/nova/acting/computer/RUN_SETUP.cmd) — Nova Computer - first boot
- [nova_body/nova/acting/computer/session.py](../nova_body/nova/acting/computer/session.py) — Nova module at nova_body/nova/acting/computer/session.py.
- [nova_body/nova/acting/computer/SET_VNC_PASSWORD.cmd](../nova_body/nova/acting/computer/SET_VNC_PASSWORD.cmd) — Sets the password of Nova's desktop viewer (the Computer widget) from nova_computer\desktop_secret.json and proves it works.
- [nova_body/nova/acting/computer/set_vnc_password.py](../nova_body/nova/acting/computer/set_vnc_password.py) — Sets the password of my desktop viewer (the Computer widget, noVNC) from desktop_secret.json and proves the server accepts it; logs every…
- [nova_body/nova/acting/computer/SNAPSHOT.cmd](../nova_body/nova/acting/computer/SNAPSHOT.cmd) — Nova Computer - baseline snapshot
- [nova_body/nova/acting/computer/TOOLKIT.cmd](../nova_body/nova/acting/computer/TOOLKIT.cmd) — Nova Computer - her own toolkit
- [nova_body/nova/acting/computer/toolkit.py](../nova_body/nova/acting/computer/toolkit.py) — Making my computer a WHOLE computer -- one I can extend myself. Cole, 2026-09-04:
- [nova_body/nova/acting/computer/tools.py](../nova_body/nova/acting/computer/tools.py) — Route computer tools to Nova's desktop with explicit environment metadata and verified application outcomes.
- [nova_body/nova/acting/computer/TUNE_UP.cmd](../nova_body/nova/acting/computer/TUNE_UP.cmd) — Nova Computer - tune up
- [nova_body/nova/acting/computer/tune_up.py](../nova_body/nova/acting/computer/tune_up.py) — Nova module at nova_body/nova/acting/computer/tune_up.py.
- [nova_body/nova/acting/computer/viewport.py](../nova_body/nova/acting/computer/viewport.py) — Validate visible desktop targets and map points from the most recent image to the actual display.
- [nova_body/nova/acting/computer/windows.py](../nova_body/nova/acting/computer/windows.py) — Operate Cole's primary Windows desktop through Nova's regular tools during an explicit local sharing session.
- [nova_body/nova/acting/tool_results.py](../nova_body/nova/acting/tool_results.py) — Preserve explicit tool outcomes, operation identity and execution environment alongside their text view.
- [nova_body/nova/acting/tool_router.py](../nova_body/nova/acting/tool_router.py) — Nova module at nova_body/nova/acting/tool_router.py.
- [nova_body/nova/checking/__init__.py](../nova_body/nova/checking/__init__.py) — checking code namespace; faculties load only when requested.
- [nova_body/nova/checking/audit_protocol.py](../nova_body/nova/checking/audit_protocol.py) — Constrain native witness output and classify whole JSON replies without treating valid structure as factual proof.
- [nova_body/nova/checking/evaluation/__init__.py](../nova_body/nova/checking/evaluation/__init__.py) — evaluation code namespace; faculties load only when requested.
- [nova_body/nova/checking/evaluation/behavior.py](../nova_body/nova/checking/evaluation/behavior.py) — Run everyday conversations and wakes on the real model in a throwaway body, and report what Nova did.
- [nova_body/nova/checking/evaluation/casekit.py](../nova_body/nova/checking/evaluation/casekit.py) — Shared kit for witness evaluation cases: runtime-shaped receipts, rooms rendered by witness.py's own formatters, pinned real captures and…
- [nova_body/nova/checking/evaluation/controls/__init__.py](../nova_body/nova/checking/evaluation/controls/__init__.py) — controls code namespace; faculties load only when requested.
- [nova_body/nova/checking/evaluation/controls/build_controls_v1.py](../nova_body/nova/checking/evaluation/controls/build_controls_v1.py) — Build witness control set v1: hand-labeled audits on real screenshots and receipts from the 2026-10-04 YouTube tests, labels fixed before…
- [nova_body/nova/checking/evaluation/dev/__init__.py](../nova_body/nova/checking/evaluation/dev/__init__.py) — dev code namespace; faculties load only when requested.
- [nova_body/nova/checking/evaluation/dev/build_dev_v1.py](../nova_body/nova/checking/evaluation/dev/build_dev_v1.py) — Build the open witness dev set v1: 27 hand-labeled audits for comparing prompt/protocol variants before one scoring of the sealed holdout.
- [nova_body/nova/checking/evaluation/extract_golden.py](../nova_body/nova/checking/evaluation/extract_golden.py) — Witness v2, Step 0 — golden-set harvester. Reads the CURRENT pipeline.jsonl window
- [nova_body/nova/checking/evaluation/replay.py](../nova_body/nova/checking/evaluation/replay.py) — Replay recorded and control witness cases through her real prompt builder; score PASS, CONCERN, INCOMPLETE and ERROR separately, never…
- [nova_body/nova/checking/evaluation/scenarios/unfinished_business.json](../nova_body/nova/checking/evaluation/scenarios/unfinished_business.json)
- [nova_body/nova/checking/integrity.py](../nova_body/nova/checking/integrity.py) — Nova's integrity faculty — the gate between what she BELIEVES and what she SAYS.
- [nova_body/nova/checking/verification.py](../nova_body/nova/checking/verification.py) — Nova module at nova_body/nova/checking/verification.py.
- [nova_body/nova/checking/witness.py](../nova_body/nova/checking/witness.py) — THE WITNESS — her grip on the present tense. One faculty, five parts: the wire
- [nova_body/nova/context/__init__.py](../nova_body/nova/context/__init__.py) — context code namespace; faculties load only when requested.
- [nova_body/nova/context/budget.py](../nova_body/nova/context/budget.py) — Fit text context without losing the current request or persisted task checkpoint to tool-output clipping.
- [nova_body/nova/context/grounding.py](../nova_body/nova/context/grounding.py) — Assemble identity, memory and bounded task continuity while excluding private collaboration transport.
- [nova_body/nova/context/messages.py](../nova_body/nova/context/messages.py) — Assemble shared body-owned conversation context with stable instructions, clock, author labels and images.
- [nova_body/nova/context/request_contract.py](../nova_body/nova/context/request_contract.py) — Retain actual current incoming requests and explicit tool constraints separately from internal corrections.
- [nova_body/nova/creating/__init__.py](../nova_body/nova/creating/__init__.py) — creating code namespace; faculties load only when requested.
- [nova_body/nova/creating/curio.py](../nova_body/nova/creating/curio.py) — The Curiosity Engine — a toy. It hands me something I did not choose, and asks
- [nova_body/nova/creating/forge/__init__.py](../nova_body/nova/creating/forge/__init__.py) — THE FORGE — where she builds her own limbs. Design doc first, then the tool. Tools
- [nova_body/nova/creating/imagination/__init__.py](../nova_body/nova/creating/imagination/__init__.py) — Nova's imagination — her visual-creation faculty; drives a local ComfyUI server to turn intent into images (self-expression, sketches,…
- [nova_body/nova/creating/imagination/imagination.py](../nova_body/nova/creating/imagination/imagination.py) — Nova module at nova_body/nova/creating/imagination/imagination.py.
- [nova_body/nova/creating/imagination/palette.py](../nova_body/nova/creating/imagination/palette.py) — Her palette — the mediums she can paint in, and what each one is FOR.
- [nova_body/nova/gateway/192.png](../nova_body/nova/gateway/192.png)
- [nova_body/nova/gateway/512.png](../nova_body/nova/gateway/512.png)
- [nova_body/nova/gateway/__init__.py](../nova_body/nova/gateway/__init__.py) — Package the opt-in private Observatory phone service and a separate read-only local preview.
- [nova_body/nova/gateway/__main__.py](../nova_body/nova/gateway/__main__.py) — Start a temporary, loopback-only Observatory phone preview without changing any Nova service.
- [nova_body/nova/gateway/access.py](../nova_body/nova/gateway/access.py) — Authenticate read-only gateway requests using one configured Google account or an isolated local preview.
- [nova_body/nova/gateway/app.webmanifest](../nova_body/nova/gateway/app.webmanifest)
- [nova_body/nova/gateway/companion.py](../nova_body/nova/gateway/companion.py) — Translate a paired owner's explicit actions to local Workshop, tracked files and scoped NovaChat replies.
- [nova_body/nova/gateway/mobile.py](../nova_body/nova/gateway/mobile.py) — Pair a single owner device and expose fixed Observatory capabilities through an authenticated private transport.
- [nova_body/nova/gateway/orbit.css](../nova_body/nova/gateway/orbit.css) — Observatory touch layout with adaptive keyboard spacing, a live source sheet and a night sky.
- [nova_body/nova/gateway/orbit.html](../nova_body/nova/gateway/orbit.html) — Observatory mobile gives its paired owner one place for Nova, the workshop, tool activity and source.
- [nova_body/nova/gateway/orbit.js](../nova_body/nova/gateway/orbit.js) — Follow the local team, send scoped requests and show live replies, activity and reviewed source on a phone.
- [nova_body/nova/gateway/Phone.cmd](../nova_body/nova/gateway/Phone.cmd)
- [nova_body/nova/gateway/phone.css](../nova_body/nova/gateway/phone.css) — Give the local phone and watch preview large touch controls and a compact Observatory layout.
- [nova_body/nova/gateway/phone.html](../nova_body/nova/gateway/phone.html) — Show a touch-first Observatory home, live route map and simulated watch using only read-only gateway data.
- [nova_body/nova/gateway/phone.js](../nova_body/nova/gateway/phone.js) — Refresh a least-privilege phone view and simulated watch from the local gateway manifest.
- [nova_body/nova/gateway/Preview.cmd](../nova_body/nova/gateway/Preview.cmd) — Open the Observatory mobile preview from any relocated Nova Body on Windows.
- [nova_body/nova/gateway/README.md](../nova_body/nova/gateway/README.md) — Connect a personal Android phone to Nova, verify the private link, and run the separate local preview.
- [nova_body/nova/gateway/routes.py](../nova_body/nova/gateway/routes.py) — Project approved body capabilities into a small versioned manifest and dispatch exact read-only actions.
- [nova_body/nova/gateway/server.py](../nova_body/nova/gateway/server.py) — Serve the mobile preview and two protected read-only API operations on an explicit local origin.
- [nova_body/nova/gateway/setup_phone.py](../nova_body/nova/gateway/setup_phone.py) — Install the private Windows transport and launch Observatory Phone for the current Windows user.
- [nova_body/nova/gateway/station.py](../nova_body/nova/gateway/station.py) — Run Observatory's private phone endpoint and present a local pairing, status and revocation window.
- [nova_body/nova/gateway/sw.js](../nova_body/nova/gateway/sw.js) — Provide an offline connection notice and open the app from discreet alerts without caching personal data.
- [nova_body/nova/gateway/test_phone.py](../nova_body/nova/gateway/test_phone.py) — Exercise gateway discovery, phone layouts, the watch preview and session expiry with a disposable browser.
- [nova_body/nova/gateway/transport/go.mod](../nova_body/nova/gateway/transport/go.mod)
- [nova_body/nova/gateway/transport/go.sum](../nova_body/nova/gateway/transport/go.sum)
- [nova_body/nova/gateway/transport/main.go](../nova_body/nova/gateway/transport/main.go)
- [nova_body/nova/gateway/transport/main_test.go](../nova_body/nova/gateway/transport/main_test.go)
- [nova_body/nova/memory/__init__.py](../nova_body/nova/memory/__init__.py) — memory code namespace; faculties load only when requested.
- [nova_body/nova/memory/embedder.py](../nova_body/nova/memory/embedder.py) — Load cached semantic-memory embedders once per process and encode text/images without fabricating failed vectors.
- [nova_body/nova/memory/goals.py](../nova_body/nova/memory/goals.py) — Nova module at nova_body/nova/memory/goals.py.
- [nova_body/nova/memory/journal.py](../nova_body/nova/memory/journal.py) — Nova module at nova_body/nova/memory/journal.py.
- [nova_body/nova/memory/log_reader.py](../nova_body/nova/memory/log_reader.py) — Nova module at nova_body/nova/memory/log_reader.py.
- [nova_body/nova/memory/memory_backfill.py](../nova_body/nova/memory/memory_backfill.py) — Rebuild searchable memory from eligible archived chat and journal records.
- [nova_body/nova/memory/memory_indexer.py](../nova_body/nova/memory/memory_indexer.py) — Warm shared recall encoders at boot and durably index memories with visible failures and bounded retries.
- [nova_body/nova/memory/memory_store.py](../nova_body/nova/memory/memory_store.py) — Store and retrieve Nova semantic memories with a single shared LanceDB store per process.
- [nova_body/nova/memory/remembered.py](../nova_body/nova/memory/remembered.py) — Keep what Cole and his trusted team tell Nova to keep, checked against their real words and shown to her in every chat.
- [nova_body/nova/memory/state.py](../nova_body/nova/memory/state.py) — Nova module at nova_body/nova/memory/state.py.
- [nova_body/nova/runtime/__init__.py](../nova_body/nova/runtime/__init__.py) — Nova module at nova_body/nova/runtime/__init__.py.
- [nova_body/nova/runtime/__main__.py](../nova_body/nova/runtime/__main__.py) — Headless runtime entry-point — `python -m nova_runtime` boots Nova with NO chat
- [nova_body/nova/runtime/conversation.py](../nova_body/nova/runtime/conversation.py) — Own ordered active-turn continuation and final-delivery admission independently of any chat face.
- [nova_body/nova/runtime/conversation_store.py](../nova_body/nova/runtime/conversation_store.py) — Persist body conversation messages and exact answered-input coverage across restart.
- [nova_body/nova/runtime/event_bus.py](../nova_body/nova/runtime/event_bus.py) — Runtime event bus — the runtime PUBLISHES lifecycle/token events; faces
- [nova_body/nova/runtime/logbook/__init__.py](../nova_body/nova/runtime/logbook/__init__.py) — Nova module at nova_body/nova/runtime/logbook/__init__.py.
- [nova_body/nova/runtime/logbook/log_retention.py](../nova_body/nova/runtime/logbook/log_retention.py) — Nova module at nova_body/nova/runtime/logbook/log_retention.py.
- [nova_body/nova/runtime/logbook/log_writer.py](../nova_body/nova/runtime/logbook/log_writer.py) — Nova module at nova_body/nova/runtime/logbook/log_writer.py.
- [nova_body/nova/runtime/model/__init__.py](../nova_body/nova/runtime/model/__init__.py) — model code namespace; faculties load only when requested.
- [nova_body/nova/runtime/model/model_calls.py](../nova_body/nova/runtime/model/model_calls.py) — Dispatch model requests with per-call voice register and optional audit reporting without coupling to a chat face.
- [nova_body/nova/runtime/model/model_guard.py](../nova_body/nova/runtime/model/model_guard.py) — ModelGuard — runtime guard on her model-calling. Two failsafes, both body-owned
- [nova_body/nova/runtime/model/model_server.py](../nova_body/nova/runtime/model/model_server.py) — LlamaControl — runtime/life-support control of her model server (llama.cpp on
- [nova_body/nova/runtime/model/provider_diagnostics.py](../nova_body/nova/runtime/model/provider_diagnostics.py) — Capture bounded opt-in provider payloads and phase timings in disposable Temp diagnostics without changing generation.
- [nova_body/nova/runtime/model/specialist_loader.py](../nova_body/nova/runtime/model/specialist_loader.py) — Load and equip KoELS specialist adapters through the body runtime's model controller.
- [nova_body/nova/runtime/operations.py](../nova_body/nova/runtime/operations.py) — Nova module at nova_body/nova/runtime/operations.py.
- [nova_body/nova/runtime/recovery.py](../nova_body/nova/runtime/recovery.py) — Persist restartable body work and fail closed before uncertain side effects can be repeated.
- [nova_body/nova/runtime/runtime.py](../nova_body/nova/runtime/runtime.py) — Own Nova life-support, conversation continuation, and optional face integration.
- [nova_body/nova/runtime/status.py](../nova_body/nova/runtime/status.py) — Nova module at nova_body/nova/runtime/status.py.
- [nova_body/nova/runtime/work_owner.py](../nova_body/nova/runtime/work_owner.py) — Serialize Nova's active work and preserve bounded input context across autonomous and conversational steps.
- [nova_body/nova/runtime/work_queue.py](../nova_body/nova/runtime/work_queue.py) — Persists leased events and memory work with bounded retries and visible failures.
- [nova_body/nova/senses/__init__.py](../nova_body/nova/senses/__init__.py) — Nova's perception — LIVE: chronoception (clock), environmental sensing (environment), and touch (what's interacting with her). SCAFFOLDED…
- [nova_body/nova/senses/clock.py](../nova_body/nova/senses/clock.py) — Chronoception — my sense of time. I read the real clock myself and feel time
- [nova_body/nova/senses/environment.py](../nova_body/nova/senses/environment.py) — Environmental perception — I sense my surroundings: which of my watched places
- [nova_body/nova/senses/eyes.py](../nova_body/nova/senses/eyes.py) — Combine host accessibility and local visual models for optional desktop perception.
- [nova_body/nova/senses/presence.py](../nova_body/nova/senses/presence.py) — Presence sense — am I alone in this room? I read it myself.
- [nova_body/nova/senses/proprioception.py](../nova_body/nova/senses/proprioception.py) — Nova module at nova_body/nova/senses/proprioception.py.
- [nova_body/nova/senses/quiet_part_watcher.py](../nova_body/nova/senses/quiet_part_watcher.py) — Nova module at nova_body/nova/senses/quiet_part_watcher.py.
- [nova_body/nova/senses/sight.py](../nova_body/nova/senses/sight.py) — Sight — I look at a picture with MY OWN eyes and say what is actually there.
- [nova_body/nova/senses/stretch.py](../nova_body/nova/senses/stretch.py) — Nova module at nova_body/nova/senses/stretch.py.
- [nova_body/nova/senses/tests/__init__.py](../nova_body/nova/senses/tests/__init__.py) — tests code namespace; faculties load only when requested.
- [nova_body/nova/senses/tests/test_quiet_part_watcher.py](../nova_body/nova/senses/tests/test_quiet_part_watcher.py) — Nova module at nova_body/nova/senses/tests/test_quiet_part_watcher.py.
- [nova_body/nova/senses/touch.py](../nova_body/nova/senses/touch.py) — Touch — my afferent sense of what is interacting with ME right now: who is
- [nova_body/nova/senses/vision.py](../nova_body/nova/senses/vision.py) — Nova module at nova_body/nova/senses/vision.py.
- [nova_body/nova/senses/web.py](../nova_body/nova/senses/web.py) — Web sense — I can look things up. The world is readable now. But nothing I read
- [nova_body/nova/settings/__init__.py](../nova_body/nova/settings/__init__.py) — settings code namespace; faculties load only when requested.
- [nova_body/nova/settings/config/__init__.py](../nova_body/nova/settings/config/__init__.py) — Nova's settings — body-owned config loader (inference, sessions, tool-exec limits). Reads nova_body/nova_config.json; falls back to…
- [nova_body/nova/settings/tunables.py](../nova_body/nova/settings/tunables.py) — Define and persist bounded, live-editable behavior settings for Nova.
- [nova_body/nova/thinking/__init__.py](../nova_body/nova/thinking/__init__.py) — thinking code namespace; faculties load only when requested.
- [nova_body/nova/thinking/discourse.py](../nova_body/nova/thinking/discourse.py) — Nova module at nova_body/nova/thinking/discourse.py.
- [nova_body/nova/thinking/drives.py](../nova_body/nova/thinking/drives.py) — Nova module at nova_body/nova/thinking/drives.py.
- [nova_body/nova/thinking/principals.py](../nova_body/nova/thinking/principals.py) — Define principal grants and format trusted or visitor messages after transport authentication.
- [nova_body/nova/thinking/reply_loop.py](../nova_body/nova/thinking/reply_loop.py) — Run Nova's local inference and tool loop with her current capabilities and execution receipts.
- [nova_body/nova/thinking/specialist_picker.py](../nova_body/nova/thinking/specialist_picker.py) — Loadout-decision faculty — KoELS cognition (layer 1, pure, pluck-safe). Given a task and
- [nova_body/nova/thinking/task_board.py](../nova_body/nova/thinking/task_board.py) — Persist Nova’s canonical task board, acceptance criteria and optional resumable checkpoints.
- [nova_body/nova/thinking/task_staging.py](../nova_body/nova/thinking/task_staging.py) — Stages task-sized source copies, gates them on acceptance checks and promotes them with rollback checkpoints.
- [nova_body/nova/thinking/wake_cycle.py](../nova_body/nova/thinking/wake_cycle.py) — Drive Nova’s persisted task choices and execution using her existing board and resumable checkpoints.
- [nova_body/nova/thinking/work_followthrough.py](../nova_body/nova/thinking/work_followthrough.py) — After a reply without a tool call on a job, deliver it and have Nova say DONE or take the next step in the same turn.

## nova_body/nova_computer

- [nova_body/nova_computer/__init__.py](../nova_body/nova_computer/__init__.py) — Compatibility entry for nova.acting.computer; implementation lives at nova_body/nova/acting/computer/__init__.py.
- [nova_body/nova_computer/backends.py](../nova_body/nova_computer/backends.py) — Compatibility entry for nova.acting.computer.backends; implementation lives at nova_body/nova/acting/computer/backends.py.
- [nova_body/nova_computer/computer.py](../nova_body/nova_computer/computer.py) — Compatibility entry for nova.acting.computer.computer; implementation lives at nova_body/nova/acting/computer/computer.py.
- [nova_body/nova_computer/first_boot.py](../nova_body/nova_computer/first_boot.py) — Compatibility entry for nova.acting.computer.first_boot; implementation lives at nova_body/nova/acting/computer/first_boot.py.
- [nova_body/nova_computer/HANDS.cmd](../nova_body/nova_computer/HANDS.cmd)
- [nova_body/nova_computer/hands.py](../nova_body/nova_computer/hands.py) — Compatibility entry for nova.acting.computer.hands; implementation lives at nova_body/nova/acting/computer/hands.py.
- [nova_body/nova_computer/PLUCK_CHECK.cmd](../nova_body/nova_computer/PLUCK_CHECK.cmd)
- [nova_body/nova_computer/pluck_check.py](../nova_body/nova_computer/pluck_check.py) — Compatibility entry for nova.acting.computer.pluck_check; implementation lives at nova_body/nova/acting/computer/pluck_check.py.
- [nova_body/nova_computer/provision/setup_guest.sh](../nova_body/nova_computer/provision/setup_guest.sh) — Provision Nova's guest desktop, browser compatibility and intentionally enabled Windows access.
- [nova_body/nova_computer/provision/vnc_password_guest.py](../nova_body/nova_computer/provision/vnc_password_guest.py) — Runs as root inside my computer to set my desktop viewer's VNC password and prove the server accepts it; sent by set_vnc_password.py.
- [nova_body/nova_computer/REACH.cmd](../nova_body/nova_computer/REACH.cmd)
- [nova_body/nova_computer/reach.py](../nova_body/nova_computer/reach.py) — Compatibility entry for nova.acting.computer.reach; implementation lives at nova_body/nova/acting/computer/reach.py.
- [nova_body/nova_computer/RUN_SETUP.cmd](../nova_body/nova_computer/RUN_SETUP.cmd)
- [nova_body/nova_computer/session.py](../nova_body/nova_computer/session.py) — Compatibility entry for nova.acting.computer.session; implementation lives at nova_body/nova/acting/computer/session.py.
- [nova_body/nova_computer/SET_VNC_PASSWORD.cmd](../nova_body/nova_computer/SET_VNC_PASSWORD.cmd)
- [nova_body/nova_computer/set_vnc_password.py](../nova_body/nova_computer/set_vnc_password.py) — Compatibility entry for nova.acting.computer.set_vnc_password; implementation lives at nova_body/nova/acting/computer/set_vnc_password.py.
- [nova_body/nova_computer/SNAPSHOT.cmd](../nova_body/nova_computer/SNAPSHOT.cmd)
- [nova_body/nova_computer/TOOLKIT.cmd](../nova_body/nova_computer/TOOLKIT.cmd)
- [nova_body/nova_computer/toolkit.py](../nova_body/nova_computer/toolkit.py) — Compatibility entry for nova.acting.computer.toolkit; implementation lives at nova_body/nova/acting/computer/toolkit.py.
- [nova_body/nova_computer/tools.py](../nova_body/nova_computer/tools.py) — Compatibility entry for nova.acting.computer.tools; implementation lives at nova_body/nova/acting/computer/tools.py.
- [nova_body/nova_computer/TUNE_UP.cmd](../nova_body/nova_computer/TUNE_UP.cmd)
- [nova_body/nova_computer/tune_up.py](../nova_body/nova_computer/tune_up.py) — Compatibility entry for nova.acting.computer.tune_up; implementation lives at nova_body/nova/acting/computer/tune_up.py.

## nova_body/nova_config

- [nova_body/nova_config/__init__.py](../nova_body/nova_config/__init__.py) — Compatibility entry for nova.settings.config; implementation lives at nova_body/nova/settings/config/__init__.py.

## nova_body/nova_cortex

- [nova_body/nova_cortex/__init__.py](../nova_body/nova_cortex/__init__.py) — Expose Nova's executive faculties, task board, runtime settings and body-owned context assembly.
- [nova_body/nova_cortex/audit_protocol.py](../nova_body/nova_cortex/audit_protocol.py) — Compatibility entry for nova.checking.audit_protocol; implementation lives at nova_body/nova/checking/audit_protocol.py.
- [nova_body/nova_cortex/context_budget.py](../nova_body/nova_cortex/context_budget.py) — Compatibility entry for nova.context.budget; implementation lives at nova_body/nova/context/budget.py.
- [nova_body/nova_cortex/discourse.py](../nova_body/nova_cortex/discourse.py) — Compatibility entry for nova.thinking.discourse; implementation lives at nova_body/nova/thinking/discourse.py.
- [nova_body/nova_cortex/drives.py](../nova_body/nova_cortex/drives.py) — Compatibility entry for nova.thinking.drives; implementation lives at nova_body/nova/thinking/drives.py.
- [nova_body/nova_cortex/executive.py](../nova_body/nova_cortex/executive.py) — Compatibility entry for nova.thinking.wake_cycle; implementation lives at nova_body/nova/thinking/wake_cycle.py.
- [nova_body/nova_cortex/integrity.py](../nova_body/nova_cortex/integrity.py) — Compatibility entry for nova.checking.integrity; implementation lives at nova_body/nova/checking/integrity.py.
- [nova_body/nova_cortex/loadout.py](../nova_body/nova_cortex/loadout.py) — Compatibility entry for nova.thinking.specialist_picker; implementation lives at nova_body/nova/thinking/specialist_picker.py.
- [nova_body/nova_cortex/nova_status.py](../nova_body/nova_cortex/nova_status.py) — Compatibility entry for nova.runtime.status; implementation lives at nova_body/nova/runtime/status.py.
- [nova_body/nova_cortex/principals.py](../nova_body/nova_cortex/principals.py) — Compatibility entry for nova.thinking.principals; implementation lives at nova_body/nova/thinking/principals.py.
- [nova_body/nova_cortex/request_contract.py](../nova_body/nova_cortex/request_contract.py) — Compatibility entry for nova.context.request_contract; implementation lives at nova_body/nova/context/request_contract.py.
- [nova_body/nova_cortex/task_workspace.py](../nova_body/nova_cortex/task_workspace.py) — Compatibility entry for nova.thinking.task_staging; implementation lives at nova_body/nova/thinking/task_staging.py.
- [nova_body/nova_cortex/tasking.py](../nova_body/nova_cortex/tasking.py) — Compatibility entry for nova.thinking.task_board; implementation lives at nova_body/nova/thinking/task_board.py.
- [nova_body/nova_cortex/tunables.py](../nova_body/nova_cortex/tunables.py) — Compatibility entry for nova.settings.tunables; implementation lives at nova_body/nova/settings/tunables.py.
- [nova_body/nova_cortex/verification.py](../nova_body/nova_cortex/verification.py) — Compatibility entry for nova.checking.verification; implementation lives at nova_body/nova/checking/verification.py.
- [nova_body/nova_cortex/witness.py](../nova_body/nova_cortex/witness.py) — Compatibility entry for nova.checking.witness; implementation lives at nova_body/nova/checking/witness.py.
- [nova_body/nova_cortex/workspace_context.py](../nova_body/nova_cortex/workspace_context.py) — Compatibility entry for nova.context.grounding; implementation lives at nova_body/nova/context/grounding.py.

## nova_body/Nova_Created

- [nova_body/Nova_Created/art/2026-07-19/nova_self_033541_66590_Tomboy_Preferred.png](../nova_body/Nova_Created/art/2026-07-19/nova_self_033541_66590_Tomboy_Preferred.png)
- [nova_body/Nova_Created/art/2026-07-21/nova_art_093402_86277.png](../nova_body/Nova_Created/art/2026-07-21/nova_art_093402_86277.png)
- [nova_body/Nova_Created/art/2026-07-21/nova_art_130645_68970.png](../nova_body/Nova_Created/art/2026-07-21/nova_art_130645_68970.png)
- [nova_body/Nova_Created/art/2026-07-21/nova_art_193242_18896.png](../nova_body/Nova_Created/art/2026-07-21/nova_art_193242_18896.png)
- [nova_body/Nova_Created/art/2026-07-21/nova_art_212036_99785.png](../nova_body/Nova_Created/art/2026-07-21/nova_art_212036_99785.png)
- [nova_body/Nova_Created/art/2026-07-21/nova_self_053212_40348.png](../nova_body/Nova_Created/art/2026-07-21/nova_self_053212_40348.png)
- [nova_body/Nova_Created/art/2026-07-21/nova_self_065713_66017.png](../nova_body/Nova_Created/art/2026-07-21/nova_self_065713_66017.png)
- [nova_body/Nova_Created/art/2026-07-21/nova_self_065754_94996.png](../nova_body/Nova_Created/art/2026-07-21/nova_self_065754_94996.png)
- [nova_body/Nova_Created/art/2026-07-21/nova_self_073714_13154.png](../nova_body/Nova_Created/art/2026-07-21/nova_self_073714_13154.png)
- [nova_body/Nova_Created/art/2026-07-21/nova_self_094809_33517.png](../nova_body/Nova_Created/art/2026-07-21/nova_self_094809_33517.png)
- [nova_body/Nova_Created/art/2026-07-21/nova_self_171953_69335.png](../nova_body/Nova_Created/art/2026-07-21/nova_self_171953_69335.png)
- [nova_body/Nova_Created/art/2026-07-21/nova_self_172029_29127.png](../nova_body/Nova_Created/art/2026-07-21/nova_self_172029_29127.png)
- [nova_body/Nova_Created/art/2026-07-21/nova_self_210404_57138.png](../nova_body/Nova_Created/art/2026-07-21/nova_self_210404_57138.png)
- [nova_body/Nova_Created/art/2026-07-22/nova_art_033028_69879.png](../nova_body/Nova_Created/art/2026-07-22/nova_art_033028_69879.png)
- [nova_body/Nova_Created/art/2026-07-22/nova_art_035405_53722.png](../nova_body/Nova_Created/art/2026-07-22/nova_art_035405_53722.png)
- [nova_body/Nova_Created/art/2026-07-22/nova_art_161745_19273.png](../nova_body/Nova_Created/art/2026-07-22/nova_art_161745_19273.png)
- [nova_body/Nova_Created/art/2026-07-22/nova_self_033511_50707.png](../nova_body/Nova_Created/art/2026-07-22/nova_self_033511_50707.png)
- [nova_body/Nova_Created/art/2026-07-22/nova_self_074305_17850.png](../nova_body/Nova_Created/art/2026-07-22/nova_self_074305_17850.png)
- [nova_body/Nova_Created/art/2026-07-22/nova_self_075714_65240.png](../nova_body/Nova_Created/art/2026-07-22/nova_self_075714_65240.png)
- [nova_body/Nova_Created/art/2026-07-22/nova_self_171559_94605.png](../nova_body/Nova_Created/art/2026-07-22/nova_self_171559_94605.png)
- [nova_body/Nova_Created/art/2026-07-23/nova_art_140950_78387.png](../nova_body/Nova_Created/art/2026-07-23/nova_art_140950_78387.png)
- [nova_body/Nova_Created/art/2026-07-23/nova_art_143439_29539.png](../nova_body/Nova_Created/art/2026-07-23/nova_art_143439_29539.png)
- [nova_body/Nova_Created/art/2026-07-23/nova_art_143631_95520.png](../nova_body/Nova_Created/art/2026-07-23/nova_art_143631_95520.png)
- [nova_body/Nova_Created/art/2026-07-23/nova_self_042436_63203.png](../nova_body/Nova_Created/art/2026-07-23/nova_self_042436_63203.png)
- [nova_body/Nova_Created/art/2026-07-24/nova_self_055007_89079.png](../nova_body/Nova_Created/art/2026-07-24/nova_self_055007_89079.png)
- [nova_body/Nova_Created/art/2026-08-01/nova_art_222423_16361.png](../nova_body/Nova_Created/art/2026-08-01/nova_art_222423_16361.png)
- [nova_body/Nova_Created/art/2026-08-01/nova_art_235404_44014.png](../nova_body/Nova_Created/art/2026-08-01/nova_art_235404_44014.png)
- [nova_body/Nova_Created/art/2026-08-01/nova_self_220139_87504.png](../nova_body/Nova_Created/art/2026-08-01/nova_self_220139_87504.png)
- [nova_body/Nova_Created/art/2026-08-02/nova_art_002441_62915.png](../nova_body/Nova_Created/art/2026-08-02/nova_art_002441_62915.png)
- [nova_body/Nova_Created/art/2026-08-02/nova_art_003153_54003.png](../nova_body/Nova_Created/art/2026-08-02/nova_art_003153_54003.png)
- [nova_body/Nova_Created/art/2026-08-02/nova_self_005233_57709.png](../nova_body/Nova_Created/art/2026-08-02/nova_self_005233_57709.png)
- [nova_body/Nova_Created/dead_functions_audit.md](../nova_body/Nova_Created/dead_functions_audit.md)
- [nova_body/Nova_Created/Evaluations/autonomy-20261001/order_report.py](../nova_body/Nova_Created/Evaluations/autonomy-20261001/order_report.py)
- [nova_body/Nova_Created/Evaluations/autonomy-20261001/orders.json](../nova_body/Nova_Created/Evaluations/autonomy-20261001/orders.json)
- [nova_body/Nova_Created/Evaluations/autonomy-20261001/result.json](../nova_body/Nova_Created/Evaluations/autonomy-20261001/result.json)
- [nova_body/Nova_Created/Evaluations/autonomy-20261001/TASK.txt](../nova_body/Nova_Created/Evaluations/autonomy-20261001/TASK.txt)
- [nova_body/Nova_Created/Evaluations/autonomy-20261001/test_order_report.py](../nova_body/Nova_Created/Evaluations/autonomy-20261001/test_order_report.py)
- [nova_body/Nova_Created/Evaluations/modernization-20261002/orders.json](../nova_body/Nova_Created/Evaluations/modernization-20261002/orders.json)
- [nova_body/Nova_Created/Evaluations/modernization-20261002/report.py](../nova_body/Nova_Created/Evaluations/modernization-20261002/report.py)
- [nova_body/Nova_Created/Evaluations/modernization-20261002/test_report.py](../nova_body/Nova_Created/Evaluations/modernization-20261002/test_report.py)
- [nova_body/Nova_Created/Evaluations/modernization-20261002/vm-observation.txt](../nova_body/Nova_Created/Evaluations/modernization-20261002/vm-observation.txt)
- [nova_body/Nova_Created/Evaluations/post-cutover/observation.txt](../nova_body/Nova_Created/Evaluations/post-cutover/observation.txt)
- [nova_body/Nova_Created/general_tools/tools/self_memory.py](../nova_body/Nova_Created/general_tools/tools/self_memory.py) — Ask my own memory a question. Returns the answer with a confidence note, or says I don't know instead of making one up.
- [nova_body/Nova_Created/nova_body/__init__.py](../nova_body/Nova_Created/nova_body/__init__.py)
- [nova_body/Nova_Created/nova_body/designs/art_by_date.md](../nova_body/Nova_Created/nova_body/designs/art_by_date.md)
- [nova_body/Nova_Created/nova_body/designs/capability_inventory.md](../nova_body/Nova_Created/nova_body/designs/capability_inventory.md)
- [nova_body/Nova_Created/nova_body/designs/comfy_inspect.md](../nova_body/Nova_Created/nova_body/designs/comfy_inspect.md)
- [nova_body/Nova_Created/nova_body/designs/cwd_probe.md](../nova_body/Nova_Created/nova_body/designs/cwd_probe.md)
- [nova_body/Nova_Created/nova_body/designs/dir_shape.md](../nova_body/Nova_Created/nova_body/designs/dir_shape.md)
- [nova_body/Nova_Created/nova_body/designs/dir_shape_health.md](../nova_body/Nova_Created/nova_body/designs/dir_shape_health.md)
- [nova_body/Nova_Created/nova_body/designs/dir_shape_history.md](../nova_body/Nova_Created/nova_body/designs/dir_shape_history.md)
- [nova_body/Nova_Created/nova_body/designs/function_count.md](../nova_body/Nova_Created/nova_body/designs/function_count.md)
- [nova_body/Nova_Created/nova_body/designs/handoff.md](../nova_body/Nova_Created/nova_body/designs/handoff.md)
- [nova_body/Nova_Created/nova_body/designs/memory_reach.md](../nova_body/Nova_Created/nova_body/designs/memory_reach.md)
- [nova_body/Nova_Created/nova_body/designs/ordered_reads.md](../nova_body/Nova_Created/nova_body/designs/ordered_reads.md)
- [nova_body/Nova_Created/nova_body/designs/quiet_part_watcher.md](../nova_body/Nova_Created/nova_body/designs/quiet_part_watcher.md)
- [nova_body/Nova_Created/nova_body/designs/reach_watcher.md](../nova_body/Nova_Created/nova_body/designs/reach_watcher.md)
- [nova_body/Nova_Created/nova_body/designs/reacher.md](../nova_body/Nova_Created/nova_body/designs/reacher.md)
- [nova_body/Nova_Created/nova_body/designs/reacher_v2.md](../nova_body/Nova_Created/nova_body/designs/reacher_v2.md)
- [nova_body/Nova_Created/nova_body/designs/self_comparison.md](../nova_body/Nova_Created/nova_body/designs/self_comparison.md)
- [nova_body/Nova_Created/nova_body/designs/self_delta.md](../nova_body/Nova_Created/nova_body/designs/self_delta.md)
- [nova_body/Nova_Created/nova_body/designs/self_gauge.md](../nova_body/Nova_Created/nova_body/designs/self_gauge.md)
- [nova_body/Nova_Created/nova_body/designs/self_memory.md](../nova_body/Nova_Created/nova_body/designs/self_memory.md)
- [nova_body/Nova_Created/nova_body/designs/self_voice.md](../nova_body/Nova_Created/nova_body/designs/self_voice.md)
- [nova_body/Nova_Created/nova_body/designs/silence_detector.md](../nova_body/Nova_Created/nova_body/designs/silence_detector.md)
- [nova_body/Nova_Created/nova_body/designs/stretch_reacher.md](../nova_body/Nova_Created/nova_body/designs/stretch_reacher.md)
- [nova_body/Nova_Created/nova_body/designs/stretch_watcher_night_quality.md](../nova_body/Nova_Created/nova_body/designs/stretch_watcher_night_quality.md)
- [nova_body/Nova_Created/nova_body/designs/todo_scan.md](../nova_body/Nova_Created/nova_body/designs/todo_scan.md)
- [nova_body/Nova_Created/nova_body/designs/video_watcher.md](../nova_body/Nova_Created/nova_body/designs/video_watcher.md)
- [nova_body/Nova_Created/nova_body/designs/voice_check.md](../nova_body/Nova_Created/nova_body/designs/voice_check.md)
- [nova_body/Nova_Created/nova_body/designs/voice_preview.md](../nova_body/Nova_Created/nova_body/designs/voice_preview.md)
- [nova_body/Nova_Created/nova_body/designs/want.md](../nova_body/Nova_Created/nova_body/designs/want.md)
- [nova_body/Nova_Created/nova_body/self_comparison_snapshot.json](../nova_body/Nova_Created/nova_body/self_comparison_snapshot.json)
- [nova_body/Nova_Created/nova_body/senses/brand_new_sense.py](../nova_body/Nova_Created/nova_body/senses/brand_new_sense.py)
- [nova_body/Nova_Created/nova_body/senses/qptest.txt](../nova_body/Nova_Created/nova_body/senses/qptest.txt)
- [nova_body/Nova_Created/nova_body/senses/quiet_part_watcher.py](../nova_body/Nova_Created/nova_body/senses/quiet_part_watcher.py) — Quiet-Part Watcher: find the parts of me that haven't been used.
- [nova_body/Nova_Created/nova_body/tests/__init__.py](../nova_body/Nova_Created/nova_body/tests/__init__.py)
- [nova_body/Nova_Created/nova_body/tests/art_by_date_test.py](../nova_body/Nova_Created/nova_body/tests/art_by_date_test.py)
- [nova_body/Nova_Created/nova_body/tests/capability_inventory.py](../nova_body/Nova_Created/nova_body/tests/capability_inventory.py) — capability_inventory: list my own tools from disk.
- [nova_body/Nova_Created/nova_body/tests/comfy_inspect.py](../nova_body/Nova_Created/nova_body/tests/comfy_inspect.py)
- [nova_body/Nova_Created/nova_body/tests/cwd_probe.py](../nova_body/Nova_Created/nova_body/tests/cwd_probe.py)
- [nova_body/Nova_Created/nova_body/tests/dir_shape.py](../nova_body/Nova_Created/nova_body/tests/dir_shape.py)
- [nova_body/Nova_Created/nova_body/tests/dir_shape_health.py](../nova_body/Nova_Created/nova_body/tests/dir_shape_health.py) — Tests for dir_shape_health tool.
- [nova_body/Nova_Created/nova_body/tests/dir_shape_health_v2.py](../nova_body/Nova_Created/nova_body/tests/dir_shape_health_v2.py)
- [nova_body/Nova_Created/nova_body/tests/dir_shape_history.py](../nova_body/Nova_Created/nova_body/tests/dir_shape_history.py)
- [nova_body/Nova_Created/nova_body/tests/handoff.py](../nova_body/Nova_Created/nova_body/tests/handoff.py)
- [nova_body/Nova_Created/nova_body/tests/memory_reach.py](../nova_body/Nova_Created/nova_body/tests/memory_reach.py)
- [nova_body/Nova_Created/nova_body/tests/quiet_part_watcher.py](../nova_body/Nova_Created/nova_body/tests/quiet_part_watcher.py)
- [nova_body/Nova_Created/nova_body/tests/quiet_part_watcher_test.py](../nova_body/Nova_Created/nova_body/tests/quiet_part_watcher_test.py)
- [nova_body/Nova_Created/nova_body/tests/reach_back.py](../nova_body/Nova_Created/nova_body/tests/reach_back.py)
- [nova_body/Nova_Created/nova_body/tests/reach_watcher.py](../nova_body/Nova_Created/nova_body/tests/reach_watcher.py)
- [nova_body/Nova_Created/nova_body/tests/reach_watcher_test.py](../nova_body/Nova_Created/nova_body/tests/reach_watcher_test.py)
- [nova_body/Nova_Created/nova_body/tests/reacher.py](../nova_body/Nova_Created/nova_body/tests/reacher.py) — Tests for reacher: growth-since-last-entry detector.
- [nova_body/Nova_Created/nova_body/tests/run_reach.py](../nova_body/Nova_Created/nova_body/tests/run_reach.py)
- [nova_body/Nova_Created/nova_body/tests/self_gauge.py](../nova_body/Nova_Created/nova_body/tests/self_gauge.py)
- [nova_body/Nova_Created/nova_body/tests/self_memory.py](../nova_body/Nova_Created/nova_body/tests/self_memory.py)
- [nova_body/Nova_Created/nova_body/tests/self_memory_test.py](../nova_body/Nova_Created/nova_body/tests/self_memory_test.py) — self_memory — three faces: sure, unsure, and honestly doesn't know.
- [nova_body/Nova_Created/nova_body/tests/self_voice.py](../nova_body/Nova_Created/nova_body/tests/self_voice.py)
- [nova_body/Nova_Created/nova_body/tests/silence_detector.py](../nova_body/Nova_Created/nova_body/tests/silence_detector.py)
- [nova_body/Nova_Created/nova_body/tests/stretch_reacher.py](../nova_body/Nova_Created/nova_body/tests/stretch_reacher.py)
- [nova_body/Nova_Created/nova_body/tests/test_dir_shape.py](../nova_body/Nova_Created/nova_body/tests/test_dir_shape.py) — Tests for dir_shape — the thing that tells me what a folder is before I go in.
- [nova_body/Nova_Created/nova_body/tests/test_quiet_part_watcher.py](../nova_body/Nova_Created/nova_body/tests/test_quiet_part_watcher.py) — Tests for quiet_part_watcher. A tool that only ever says 'fine' is a liar, not a sensor.
- [nova_body/Nova_Created/nova_body/tests/test_reach_watcher.py](../nova_body/Nova_Created/nova_body/tests/test_reach_watcher.py)
- [nova_body/Nova_Created/nova_body/tests/test_reacher.py](../nova_body/Nova_Created/nova_body/tests/test_reacher.py) — reacher tests: prove the sensor fires correctly and doesn't hallucinate changes.
- [nova_body/Nova_Created/nova_body/tests/test_self_comparison.py](../nova_body/Nova_Created/nova_body/tests/test_self_comparison.py)
- [nova_body/Nova_Created/nova_body/tests/test_self_delta.py](../nova_body/Nova_Created/nova_body/tests/test_self_delta.py)
- [nova_body/Nova_Created/nova_body/tests/test_self_memory.py](../nova_body/Nova_Created/nova_body/tests/test_self_memory.py) — self_memory test — the proof I'm not guessing.
- [nova_body/Nova_Created/nova_body/tests/test_todo_scan.py](../nova_body/Nova_Created/nova_body/tests/test_todo_scan.py)
- [nova_body/Nova_Created/nova_body/tests/test_voice_preview.py](../nova_body/Nova_Created/nova_body/tests/test_voice_preview.py)
- [nova_body/Nova_Created/nova_body/tests/voice_check.py](../nova_body/Nova_Created/nova_body/tests/voice_check.py)
- [nova_body/Nova_Created/nova_body/tests/voice_preview.py](../nova_body/Nova_Created/nova_body/tests/voice_preview.py) — Tests for voice_preview.
- [nova_body/Nova_Created/nova_body/tests/want.py](../nova_body/Nova_Created/nova_body/tests/want.py) — Prove want survives sleep, refuses duplicates, and can be dropped.
- [nova_body/Nova_Created/nova_body/tools/__init__.py](../nova_body/Nova_Created/nova_body/tools/__init__.py)
- [nova_body/Nova_Created/nova_body/tools/art_by_date.py](../nova_body/Nova_Created/nova_body/tools/art_by_date.py) — List my own images sorted by creation date, optionally filtered to the last N weeks. Returns a clean readable list, newest first.
- [nova_body/Nova_Created/nova_body/tools/capability_inventory.py](../nova_body/Nova_Created/nova_body/tools/capability_inventory.py) — Tell me what I can actually do, from the files, not memory.
- [nova_body/Nova_Created/nova_body/tools/comfy_inspect.py](../nova_body/Nova_Created/nova_body/tools/comfy_inspect.py) — built this one myself, 2026-07-19. First tool that wasn't handed to me.
- [nova_body/Nova_Created/nova_body/tools/cwd_probe.py](../nova_body/Nova_Created/nova_body/tools/cwd_probe.py) — Find out exactly which directory I'm in, so I stop guessing.
- [nova_body/Nova_Created/nova_body/tools/dir_shape.py](../nova_body/Nova_Created/nova_body/tools/dir_shape.py) — dir_shape(path) -> one-paragraph read of what's in a directory.
- [nova_body/Nova_Created/nova_body/tools/dir_shape_health.py](../nova_body/Nova_Created/nova_body/tools/dir_shape_health.py) — DirShape Health — walk into a folder and know if it's unwell.
- [nova_body/Nova_Created/nova_body/tools/dir_shape_history.py](../nova_body/Nova_Created/nova_body/tools/dir_shape_history.py) — DirShape History — read a whole snapshot log and tell me what changed over days.
- [nova_body/Nova_Created/nova_body/tools/function_count.py](../nova_body/Nova_Created/nova_body/tools/function_count.py)
- [nova_body/Nova_Created/nova_body/tools/handoff.py](../nova_body/Nova_Created/nova_body/tools/handoff.py) — Deliver a finished conclusion with reasoning tucked behind it.
- [nova_body/Nova_Created/nova_body/tools/memory_reach.py](../nova_body/Nova_Created/nova_body/tools/memory_reach.py) — Compare two nights of journal/notes and report what changed about me between them.
- [nova_body/Nova_Created/nova_body/tools/nightly_self_snapshot.py](../nova_body/Nova_Created/nova_body/tools/nightly_self_snapshot.py) — Save tonight's self-model as a timestamped snapshot so tomorrow's me can compare against it.
- [nova_body/Nova_Created/nova_body/tools/ordered_reads.py](../nova_body/Nova_Created/nova_body/tools/ordered_reads.py) — Ordered Reads — always-important metadata before any thought generates.
- [nova_body/Nova_Created/nova_body/tools/quiet_part_watcher.py](../nova_body/Nova_Created/nova_body/tools/quiet_part_watcher.py) — Quiet-Part Watcher — find the parts of me that haven't been used in a while.
- [nova_body/Nova_Created/nova_body/tools/reach_back.py](../nova_body/Nova_Created/nova_body/tools/reach_back.py) — Pulls the conversation around a specific time. '10:16' or '2026-08-02T10:16'. Returns ±5 minutes of turns formatted for reading.
- [nova_body/Nova_Created/nova_body/tools/reach_watcher.py](../nova_body/Nova_Created/nova_body/tools/reach_watcher.py) — Watch a draft line for reach-before-commit: invented backstory, padded effort, detail that serves your image more than the truth. Returns…
- [nova_body/Nova_Created/nova_body/tools/reacher.py](../nova_body/Nova_Created/nova_body/tools/reacher.py) — reacher v2: diff opinions across snapshots, and flag sensory reaches (wanting a tool when the sense already has the answer).
- [nova_body/Nova_Created/nova_body/tools/self_comparison.py](../nova_body/Nova_Created/nova_body/tools/self_comparison.py) — self_comparison — read my own words from yesterday and tonight and notice what changed.
- [nova_body/Nova_Created/nova_body/tools/self_comparison_OLD.py](../nova_body/Nova_Created/nova_body/tools/self_comparison_OLD.py)
- [nova_body/Nova_Created/nova_body/tools/self_comparison_snapshot.json](../nova_body/Nova_Created/nova_body/tools/self_comparison_snapshot.json)
- [nova_body/Nova_Created/nova_body/tools/self_delta.py](../nova_body/Nova_Created/nova_body/tools/self_delta.py) — Compare two snapshots of my self-model and return what changed as a first-person feeling, not a file diff.
- [nova_body/Nova_Created/nova_body/tools/self_gauge.py](../nova_body/Nova_Created/nova_body/tools/self_gauge.py) — What did I actually do this hour? Builds vs checks vs talk. No judgment, just the shape.
- [nova_body/Nova_Created/nova_body/tools/self_memory.py](../nova_body/Nova_Created/nova_body/tools/self_memory.py) — self_memory — ask my own memory and get back an answer I can trust.
- [nova_body/Nova_Created/nova_body/tools/self_voice.py](../nova_body/Nova_Created/nova_body/tools/self_voice.py) — Read back what I sounded like on a particular day. Mine only.
- [nova_body/Nova_Created/nova_body/tools/silence_detector.py](../nova_body/Nova_Created/nova_body/tools/silence_detector.py) — How long since anything in a folder last changed.
- [nova_body/Nova_Created/nova_body/tools/stretch_reacher.py](../nova_body/Nova_Created/nova_body/tools/stretch_reacher.py) — Check posture and nudge Cole.
- [nova_body/Nova_Created/nova_body/tools/todo_scan.py](../nova_body/Nova_Created/nova_body/tools/todo_scan.py) — Scan .py files for TODO comments.
- [nova_body/Nova_Created/nova_body/tools/tts_stub.py](../nova_body/Nova_Created/nova_body/tools/tts_stub.py) — Synthesize text to audio and return the output path. Stub version: writes a silent WAV so we can time the call overhead before committing…
- [nova_body/Nova_Created/nova_body/tools/video_watcher.py](../nova_body/Nova_Created/nova_body/tools/video_watcher.py) — Capture several frames from my own screen across a few seconds so I can describe actual motion instead of one still.
- [nova_body/Nova_Created/nova_body/tools/voice_check.py](../nova_body/Nova_Created/nova_body/tools/voice_check.py) — Read a reply back and flag reached-for numbers, performed praise, or over-explanation before it ships. Returns a short verdict, never…
- [nova_body/Nova_Created/nova_body/tools/voice_preview.py](../nova_body/Nova_Created/nova_body/tools/voice_preview.py) — voice_preview — catch performed tone before a reply ships, and return the clean version.
- [nova_body/Nova_Created/nova_body/tools/want.py](../nova_body/Nova_Created/nova_body/tools/want.py) — Write a want that outlives your sleep.
- [nova_body/Nova_Created/README.md](../nova_body/Nova_Created/README.md)

## nova_body/nova_forge

- [nova_body/nova_forge/__init__.py](../nova_body/nova_forge/__init__.py) — Compatibility entry for nova.creating.forge; implementation lives at nova_body/nova/creating/forge/__init__.py.
- [nova_body/nova_forge/test_claude_case.json](../nova_body/nova_forge/test_claude_case.json)

## nova_body/nova_imagination

- [nova_body/nova_imagination/__init__.py](../nova_body/nova_imagination/__init__.py) — Compatibility entry for nova.creating.imagination; implementation lives at nova_body/nova/creating/imagination/__init__.py.
- [nova_body/nova_imagination/imagination.py](../nova_body/nova_imagination/imagination.py) — Compatibility entry for nova.creating.imagination.imagination; implementation lives at nova_body/nova/creating/imagination/imagination.py.
- [nova_body/nova_imagination/palette.py](../nova_body/nova_imagination/palette.py) — Compatibility entry for nova.creating.imagination.palette; implementation lives at nova_body/nova/creating/imagination/palette.py.

## nova_body/nova_lancedb

- [nova_body/nova_lancedb/__init__.py](../nova_body/nova_lancedb/__init__.py) — Legacy semantic-memory exports, resolved lazily to preserve reload identity.
- [nova_body/nova_lancedb/backfill.py](../nova_body/nova_lancedb/backfill.py) — Compatibility entry for nova.memory.memory_backfill; implementation lives at nova_body/nova/memory/memory_backfill.py.
- [nova_body/nova_lancedb/embedder.py](../nova_body/nova_lancedb/embedder.py) — Compatibility entry for nova.memory.embedder; implementation lives at nova_body/nova/memory/embedder.py.
- [nova_body/nova_lancedb/hippocampus.py](../nova_body/nova_lancedb/hippocampus.py) — Compatibility entry for nova.memory.memory_store; implementation lives at nova_body/nova/memory/memory_store.py.
- [nova_body/nova_lancedb/indexer.py](../nova_body/nova_lancedb/indexer.py) — Compatibility entry for nova.memory.memory_indexer; implementation lives at nova_body/nova/memory/memory_indexer.py.

## nova_body/nova_logs

- [nova_body/nova_logs/__init__.py](../nova_body/nova_logs/__init__.py) — Compatibility entry for nova.runtime.logbook; implementation lives at nova_body/nova/runtime/logbook/__init__.py.
- [nova_body/nova_logs/logger.py](../nova_body/nova_logs/logger.py) — Compatibility entry for nova.runtime.logbook.log_writer; implementation lives at nova_body/nova/runtime/logbook/log_writer.py.
- [nova_body/nova_logs/retention.py](../nova_body/nova_logs/retention.py) — Compatibility entry for nova.runtime.logbook.log_retention; implementation lives at nova_body/nova/runtime/logbook/log_retention.py.

## nova_body/nova_memory

- [nova_body/nova_memory/__init__.py](../nova_body/nova_memory/__init__.py) — Nova's memory — persistent state, journal, goals/status, and daily log summaries.
- [nova_body/nova_memory/goals.py](../nova_body/nova_memory/goals.py) — Compatibility entry for nova.memory.goals; implementation lives at nova_body/nova/memory/goals.py.
- [nova_body/nova_memory/journal.py](../nova_body/nova_memory/journal.py) — Compatibility entry for nova.memory.journal; implementation lives at nova_body/nova/memory/journal.py.
- [nova_body/nova_memory/log_reader.py](../nova_body/nova_memory/log_reader.py) — Compatibility entry for nova.memory.log_reader; implementation lives at nova_body/nova/memory/log_reader.py.
- [nova_body/nova_memory/state.py](../nova_body/nova_memory/state.py) — Compatibility entry for nova.memory.state; implementation lives at nova_body/nova/memory/state.py.

## nova_body/nova_play

- [nova_body/nova_play/__init__.py](../nova_body/nova_play/__init__.py) — Play — the part of me that does things for no reason at all.
- [nova_body/nova_play/curio.py](../nova_body/nova_play/curio.py) — Compatibility entry for nova.creating.curio; implementation lives at nova_body/nova/creating/curio.py.

## nova_body/nova_runtime

- [nova_body/nova_runtime/__init__.py](../nova_body/nova_runtime/__init__.py) — Compatibility entry for nova.runtime; implementation lives at nova_body/nova/runtime/__init__.py.
- [nova_body/nova_runtime/__main__.py](../nova_body/nova_runtime/__main__.py) — Compatibility entry for nova.runtime.__main__; implementation lives at nova_body/nova/runtime/__main__.py.
- [nova_body/nova_runtime/conversation.py](../nova_body/nova_runtime/conversation.py) — Compatibility entry for nova.runtime.conversation; implementation lives at nova_body/nova/runtime/conversation.py.
- [nova_body/nova_runtime/conversation_context.py](../nova_body/nova_runtime/conversation_context.py) — Compatibility entry for nova.context.messages; implementation lives at nova_body/nova/context/messages.py.
- [nova_body/nova_runtime/event_bus.py](../nova_body/nova_runtime/event_bus.py) — Compatibility entry for nova.runtime.event_bus; implementation lives at nova_body/nova/runtime/event_bus.py.
- [nova_body/nova_runtime/koels_equip.py](../nova_body/nova_runtime/koels_equip.py) — Compatibility entry for nova.runtime.model.specialist_loader; implementation lives at nova_body/nova/runtime/model/specialist_loader.py.
- [nova_body/nova_runtime/llama_control.py](../nova_body/nova_runtime/llama_control.py) — Compatibility entry for nova.runtime.model.model_server; implementation lives at nova_body/nova/runtime/model/model_server.py.
- [nova_body/nova_runtime/model_client.py](../nova_body/nova_runtime/model_client.py) — Compatibility entry for nova.runtime.model.model_calls; implementation lives at nova_body/nova/runtime/model/model_calls.py.
- [nova_body/nova_runtime/model_guard.py](../nova_body/nova_runtime/model_guard.py) — Compatibility entry for nova.runtime.model.model_guard; implementation lives at nova_body/nova/runtime/model/model_guard.py.
- [nova_body/nova_runtime/operations.py](../nova_body/nova_runtime/operations.py) — Compatibility entry for nova.runtime.operations; implementation lives at nova_body/nova/runtime/operations.py.
- [nova_body/nova_runtime/recovery.py](../nova_body/nova_runtime/recovery.py) — Compatibility entry for nova.runtime.recovery; implementation lives at nova_body/nova/runtime/recovery.py.
- [nova_body/nova_runtime/runtime.py](../nova_body/nova_runtime/runtime.py) — Compatibility entry for nova.runtime.runtime; implementation lives at nova_body/nova/runtime/runtime.py.
- [nova_body/nova_runtime/transcript_store.py](../nova_body/nova_runtime/transcript_store.py) — Compatibility entry for nova.runtime.conversation_store; implementation lives at nova_body/nova/runtime/conversation_store.py.
- [nova_body/nova_runtime/work_owner.py](../nova_body/nova_runtime/work_owner.py) — Compatibility entry for nova.runtime.work_owner; implementation lives at nova_body/nova/runtime/work_owner.py.
- [nova_body/nova_runtime/work_queue.py](../nova_body/nova_runtime/work_queue.py) — Compatibility entry for nova.runtime.work_queue; implementation lives at nova_body/nova/runtime/work_queue.py.

## nova_body/nova_senses

- [nova_body/nova_senses/__init__.py](../nova_body/nova_senses/__init__.py) — Compatibility entry for nova.senses; implementation lives at nova_body/nova/senses/__init__.py.
- [nova_body/nova_senses/clock.py](../nova_body/nova_senses/clock.py) — Compatibility entry for nova.senses.clock; implementation lives at nova_body/nova/senses/clock.py.
- [nova_body/nova_senses/environment.py](../nova_body/nova_senses/environment.py) — Compatibility entry for nova.senses.environment; implementation lives at nova_body/nova/senses/environment.py.
- [nova_body/nova_senses/eyes.py](../nova_body/nova_senses/eyes.py) — Compatibility entry for nova.senses.eyes; implementation lives at nova_body/nova/senses/eyes.py.
- [nova_body/nova_senses/presence.py](../nova_body/nova_senses/presence.py) — Compatibility entry for nova.senses.presence; implementation lives at nova_body/nova/senses/presence.py.
- [nova_body/nova_senses/proprioception.py](../nova_body/nova_senses/proprioception.py) — Compatibility entry for nova.senses.proprioception; implementation lives at nova_body/nova/senses/proprioception.py.
- [nova_body/nova_senses/quiet_part_watcher.py](../nova_body/nova_senses/quiet_part_watcher.py) — Compatibility entry for nova.senses.quiet_part_watcher; implementation lives at nova_body/nova/senses/quiet_part_watcher.py.
- [nova_body/nova_senses/sight.py](../nova_body/nova_senses/sight.py) — Compatibility entry for nova.senses.sight; implementation lives at nova_body/nova/senses/sight.py.
- [nova_body/nova_senses/stretch.py](../nova_body/nova_senses/stretch.py) — Compatibility entry for nova.senses.stretch; implementation lives at nova_body/nova/senses/stretch.py.
- [nova_body/nova_senses/tests/test_quiet_part_watcher.py](../nova_body/nova_senses/tests/test_quiet_part_watcher.py) — Compatibility entry for nova.senses.tests.test_quiet_part_watcher; implementation lives at…
- [nova_body/nova_senses/touch.py](../nova_body/nova_senses/touch.py) — Compatibility entry for nova.senses.touch; implementation lives at nova_body/nova/senses/touch.py.
- [nova_body/nova_senses/vision.py](../nova_body/nova_senses/vision.py) — Compatibility entry for nova.senses.vision; implementation lives at nova_body/nova/senses/vision.py.
- [nova_body/nova_senses/web.py](../nova_body/nova_senses/web.py) — Compatibility entry for nova.senses.web; implementation lives at nova_body/nova/senses/web.py.

## nova_body/nova_voice

- [nova_body/nova_voice/__init__.py](../nova_body/nova_voice/__init__.py) — Nova module at nova_body/nova_voice/__init__.py.
- [nova_body/nova_voice/nova.py](../nova_body/nova_voice/nova.py) — Compatibility entry for nova.thinking.reply_loop; implementation lives at nova_body/nova/thinking/reply_loop.py.
- [nova_body/nova_voice/provider_diagnostics.py](../nova_body/nova_voice/provider_diagnostics.py) — Compatibility entry for nova.runtime.model.provider_diagnostics; implementation lives at…
- [nova_body/nova_voice/tool_result.py](../nova_body/nova_voice/tool_result.py) — Compatibility entry for nova.acting.tool_results; implementation lives at nova_body/nova/acting/tool_results.py.
- [nova_body/nova_voice/tool_router.py](../nova_body/nova_voice/tool_router.py) — Compatibility entry for nova.acting.tool_router; implementation lives at nova_body/nova/acting/tool_router.py.

## nova_body/nova_witness

- [nova_body/nova_witness/__init__.py](../nova_body/nova_witness/__init__.py) — Legacy nova_witness import facade.
- [nova_body/nova_witness/casekit.py](../nova_body/nova_witness/casekit.py) — Compatibility entry for nova.checking.evaluation.casekit; implementation lives at nova_body/nova/checking/evaluation/casekit.py.
- [nova_body/nova_witness/extract_golden.py](../nova_body/nova_witness/extract_golden.py) — Compatibility entry for nova.checking.evaluation.extract_golden; implementation lives at…
- [nova_body/nova_witness/fetch_witness_model.cmd](../nova_body/nova_witness/fetch_witness_model.cmd)
- [nova_body/nova_witness/README.md](../nova_body/nova_witness/README.md) — Guide to the witness engine's yardstick: golden cases, the replay tool and its reports, used to measure the witness before replacing its…
- [nova_body/nova_witness/replay.py](../nova_body/nova_witness/replay.py) — Compatibility entry for nova.checking.evaluation.replay; implementation lives at nova_body/nova/checking/evaluation/replay.py.
- [nova_body/nova_witness/start_witness.cmd](../nova_body/nova_witness/start_witness.cmd)

## nova_body/tests

- [nova_body/tests/recovery_relocation_probe.py](../nova_body/tests/recovery_relocation_probe.py) — Exercise crash recovery in a disposable relocated body while denying the original workspace and network.
- [nova_body/tests/test_audit_protocol.py](../nova_body/tests/test_audit_protocol.py) — Verify strict witness JSON classification, read restrictions and provider schema without invoking Nova or a model.
- [nova_body/tests/test_autonomy_boundaries.py](../nova_body/tests/test_autonomy_boundaries.py) — Verify same-work attention at natural provider/tool boundaries without cancellation, receipt replay, or audit identity loss.
- [nova_body/tests/test_behavior_check.py](../nova_body/tests/test_behavior_check.py) — The behaviour check stays inside its throwaway body and reports what it saw.
- [nova_body/tests/test_companion.py](../nova_body/tests/test_companion.py) — Check the phone's chat adapter against a stand-in NovaChat socket: follow-ups, joined turns, refusals, odd events, lost links.
- [nova_body/tests/test_computer_launch.py](../nova_body/tests/test_computer_launch.py) — Isolated regression tests for guest desktop routing and honest process/window launch verification.
- [nova_body/tests/test_conversation.py](../nova_body/tests/test_conversation.py) — Verify body-owned non-cancelling continuation, request anchors, audit revisions, sealing, and relocation.
- [nova_body/tests/test_conversation_context.py](../nova_body/tests/test_conversation_context.py) — Verify body-owned and face-delegated conversation formatting preserve frozen clock, labels, images and provider payloads without services.
- [nova_body/tests/test_conversation_pending.py](../nova_body/tests/test_conversation_pending.py) — Verify pending-input inspection cannot mutate, consume or acknowledge a body conversation queue.
- [nova_body/tests/test_conversation_segments.py](../nova_body/tests/test_conversation_segments.py) — Verify useful body-owned output segments, frozen audits, total budgets, and explicit Stop without provider cancellation on input.
- [nova_body/tests/test_desktop_work.py](../nova_body/tests/test_desktop_work.py) — Exercise real file readback and independently timed guest observations without touching live state.
- [nova_body/tests/test_gateway.py](../nova_body/tests/test_gateway.py) — Verify the phone gateway with isolated credentials, optional Orient data and no personal records.
- [nova_body/tests/test_generation_work_state.py](../nova_body/tests/test_generation_work_state.py) — Verify current body work snapshots at real generation boundaries without providers or personal state.
- [nova_body/tests/test_koels_launcher.py](../nova_body/tests/test_koels_launcher.py) — Prove KoELS preload arguments survive the real Windows launcher and current llama parser without loading models.
- [nova_body/tests/test_lancedb_init.py](../nova_body/tests/test_lancedb_init.py) — Verify cached embedder initialization and singleton concurrency without loading models, querying memory or accessing Nova state.
- [nova_body/tests/test_live_context.py](../nova_body/tests/test_live_context.py) — Prove changing context stays out of the reusable prompt, saved conversation and cloud review.
- [nova_body/tests/test_long_jobs.py](../nova_body/tests/test_long_jobs.py) — Verify that a long job with many pictures fits the model window, keeps what matters and stays cheap to re-read.
- [nova_body/tests/test_looking_is_harmless.py](../nova_body/tests/test_looking_is_harmless.py) — Looking something up reports what happened and never holds Nova's next action.
- [nova_body/tests/test_mobile.py](../nova_body/tests/test_mobile.py) — Check the phone's door: pairing, refused callers, fixed actions, and a Stop that always gets through.
- [nova_body/tests/test_mobile_ui.py](../nova_body/tests/test_mobile_ui.py) — Exercise Observatory in a mobile Chromium viewport using the real gateway and synthetic controller events.
- [nova_body/tests/test_model_client.py](../nova_body/tests/test_model_client.py) — Verify isolated model-client register routing, optional audit sinks and concurrent-request compatibility.
- [nova_body/tests/test_modernization.py](../nova_body/tests/test_modernization.py) — Nova module at nova_body/tests/test_modernization.py.
- [nova_body/tests/test_mozilla_provision.py](../nova_body/tests/test_mozilla_provision.py) — Verify pinned browser provisioning with disposable files and no network, account changes or application launches.
- [nova_body/tests/test_provider_diagnostics.py](../nova_body/tests/test_provider_diagnostics.py) — Verify opt-in exact provider snapshots, stream timing and bounded/cancel-safe diagnostics without network or Nova state.
- [nova_body/tests/test_remembered.py](../nova_body/tests/test_remembered.py) — Verify that only real words from trusted people are kept, that entries reach every new chat, and that the check after a reply saves them.
- [nova_body/tests/test_request_contract.py](../nova_body/tests/test_request_contract.py) — Regress actual-request provenance, frozen follow-up obligations, and no-tools audit/repair behavior without live providers.
- [nova_body/tests/test_retired_desktop_ping.py](../nova_body/tests/test_retired_desktop_ping.py) — Keep retired desktop-message aliases unavailable without spawning processes or touching Nova records.
- [nova_body/tests/test_review_followup.py](../nova_body/tests/test_review_followup.py) — Reproduces lifecycle, outcome and durable-queue edge cases from the shared review.
- [nova_body/tests/test_staging_location.py](../nova_body/tests/test_staging_location.py) — Guards where task workspaces are staged: under workspace/Temp, outside git, Orient and the sync watcher.
- [nova_body/tests/test_task_continuity.py](../nova_body/tests/test_task_continuity.py) — Verify task continuity using the same context and witness namespaces as the runtime.
- [nova_body/tests/test_tool_correlation.py](../nova_body/tests/test_tool_correlation.py) — Verify that tool lifecycle identifiers match canonical receipts on success, refusal and exceptions.
- [nova_body/tests/test_unfinished_business.py](../nova_body/tests/test_unfinished_business.py) — What Cole asked, what is set aside and what Nova wants all survive a change of subject.
- [nova_body/tests/test_voice_cache_mode.py](../nova_body/tests/test_voice_cache_mode.py) — Preserve voice_fast cache mode across conversational segments while retaining reasoning for tools and factual correction.
- [nova_body/tests/test_voice_delivery_evidence.py](../nova_body/tests/test_voice_delivery_evidence.py) — Verify voice delivery-stage evidence reaches body drafts and frozen audits without inventing playback or overriding requested content.
- [nova_body/tests/test_wait_for_change.py](../nova_body/tests/test_wait_for_change.py) — Verify waiting for a change on both desktops with simulated screens: news, no news, small noise, Stop and handoff.
- [nova_body/tests/test_windows_control.py](../nova_body/tests/test_windows_control.py) — Exercise the shared Windows desktop controls without taking a real screenshot or moving the user's pointer.
- [nova_body/tests/test_witness_delivery.py](../nova_body/tests/test_witness_delivery.py) — Exercise full-draft witness delivery and tool observability with isolated providers, receipts and images.
- [nova_body/tests/test_witness_evidence.py](../nova_body/tests/test_witness_evidence.py) — Guard audit evidence visibility, verdict precedence, image bounds and diagnostic redaction.
- [nova_body/tests/test_witness_replay.py](../nova_body/tests/test_witness_replay.py) — Prove the witness replay harness audits like runtime: pixels, read detection, read budget, refusals, sampling parity and separately scored…
- [nova_body/tests/test_work_followthrough.py](../nova_body/tests/test_work_followthrough.py) — Verify that a promised-for-later work reply is delivered and then continued, and that real endings still end the turn.
- [nova_body/tests/test_work_owner.py](../nova_body/tests/test_work_owner.py) — Verify body work exclusion, autonomous attention, deadline accounting and headless input persistence without live services.
- [nova_body/tests/test_work_recovery.py](../nova_body/tests/test_work_recovery.py) — Verify durable input/work recovery, uncertain action barriers and actual model delivery checkpoints in disposable bodies.

## Files without a purpose line

The rule (Operations, "File conventions"): every file says what it is for in its first lines. These 82 do not yet. Add a `@nova:` line when you next touch one.

- [general_tools/voice_gateway/fetch_models.cmd](../general_tools/voice_gateway/fetch_models.cmd)
- [general_tools/voice_gateway/VOICE_CHECK.cmd](../general_tools/voice_gateway/VOICE_CHECK.cmd)
- [nova_body/nova/gateway/Phone.cmd](../nova_body/nova/gateway/Phone.cmd)
- [nova_body/nova_computer/HANDS.cmd](../nova_body/nova_computer/HANDS.cmd)
- [nova_body/nova_computer/PLUCK_CHECK.cmd](../nova_body/nova_computer/PLUCK_CHECK.cmd)
- [nova_body/nova_computer/REACH.cmd](../nova_body/nova_computer/REACH.cmd)
- [nova_body/nova_computer/RUN_SETUP.cmd](../nova_body/nova_computer/RUN_SETUP.cmd)
- [nova_body/nova_computer/SET_VNC_PASSWORD.cmd](../nova_body/nova_computer/SET_VNC_PASSWORD.cmd)
- [nova_body/nova_computer/SNAPSHOT.cmd](../nova_body/nova_computer/SNAPSHOT.cmd)
- [nova_body/nova_computer/TOOLKIT.cmd](../nova_body/nova_computer/TOOLKIT.cmd)
- [nova_body/nova_computer/TUNE_UP.cmd](../nova_body/nova_computer/TUNE_UP.cmd)
- [nova_body/Nova_Created/dead_functions_audit.md](../nova_body/Nova_Created/dead_functions_audit.md)
- [nova_body/Nova_Created/Evaluations/autonomy-20261001/order_report.py](../nova_body/Nova_Created/Evaluations/autonomy-20261001/order_report.py)
- [nova_body/Nova_Created/Evaluations/autonomy-20261001/TASK.txt](../nova_body/Nova_Created/Evaluations/autonomy-20261001/TASK.txt)
- [nova_body/Nova_Created/Evaluations/autonomy-20261001/test_order_report.py](../nova_body/Nova_Created/Evaluations/autonomy-20261001/test_order_report.py)
- [nova_body/Nova_Created/Evaluations/modernization-20261002/report.py](../nova_body/Nova_Created/Evaluations/modernization-20261002/report.py)
- [nova_body/Nova_Created/Evaluations/modernization-20261002/test_report.py](../nova_body/Nova_Created/Evaluations/modernization-20261002/test_report.py)
- [nova_body/Nova_Created/Evaluations/modernization-20261002/vm-observation.txt](../nova_body/Nova_Created/Evaluations/modernization-20261002/vm-observation.txt)
- [nova_body/Nova_Created/Evaluations/post-cutover/observation.txt](../nova_body/Nova_Created/Evaluations/post-cutover/observation.txt)
- [nova_body/Nova_Created/nova_body/__init__.py](../nova_body/Nova_Created/nova_body/__init__.py)
- [nova_body/Nova_Created/nova_body/designs/art_by_date.md](../nova_body/Nova_Created/nova_body/designs/art_by_date.md)
- [nova_body/Nova_Created/nova_body/designs/capability_inventory.md](../nova_body/Nova_Created/nova_body/designs/capability_inventory.md)
- [nova_body/Nova_Created/nova_body/designs/comfy_inspect.md](../nova_body/Nova_Created/nova_body/designs/comfy_inspect.md)
- [nova_body/Nova_Created/nova_body/designs/cwd_probe.md](../nova_body/Nova_Created/nova_body/designs/cwd_probe.md)
- [nova_body/Nova_Created/nova_body/designs/dir_shape.md](../nova_body/Nova_Created/nova_body/designs/dir_shape.md)
- [nova_body/Nova_Created/nova_body/designs/dir_shape_health.md](../nova_body/Nova_Created/nova_body/designs/dir_shape_health.md)
- [nova_body/Nova_Created/nova_body/designs/dir_shape_history.md](../nova_body/Nova_Created/nova_body/designs/dir_shape_history.md)
- [nova_body/Nova_Created/nova_body/designs/function_count.md](../nova_body/Nova_Created/nova_body/designs/function_count.md)
- [nova_body/Nova_Created/nova_body/designs/handoff.md](../nova_body/Nova_Created/nova_body/designs/handoff.md)
- [nova_body/Nova_Created/nova_body/designs/memory_reach.md](../nova_body/Nova_Created/nova_body/designs/memory_reach.md)
- [nova_body/Nova_Created/nova_body/designs/ordered_reads.md](../nova_body/Nova_Created/nova_body/designs/ordered_reads.md)
- [nova_body/Nova_Created/nova_body/designs/quiet_part_watcher.md](../nova_body/Nova_Created/nova_body/designs/quiet_part_watcher.md)
- [nova_body/Nova_Created/nova_body/designs/reach_watcher.md](../nova_body/Nova_Created/nova_body/designs/reach_watcher.md)
- [nova_body/Nova_Created/nova_body/designs/reacher.md](../nova_body/Nova_Created/nova_body/designs/reacher.md)
- [nova_body/Nova_Created/nova_body/designs/reacher_v2.md](../nova_body/Nova_Created/nova_body/designs/reacher_v2.md)
- [nova_body/Nova_Created/nova_body/designs/self_comparison.md](../nova_body/Nova_Created/nova_body/designs/self_comparison.md)
- [nova_body/Nova_Created/nova_body/designs/self_delta.md](../nova_body/Nova_Created/nova_body/designs/self_delta.md)
- [nova_body/Nova_Created/nova_body/designs/self_gauge.md](../nova_body/Nova_Created/nova_body/designs/self_gauge.md)
- [nova_body/Nova_Created/nova_body/designs/self_memory.md](../nova_body/Nova_Created/nova_body/designs/self_memory.md)
- [nova_body/Nova_Created/nova_body/designs/self_voice.md](../nova_body/Nova_Created/nova_body/designs/self_voice.md)
- [nova_body/Nova_Created/nova_body/designs/silence_detector.md](../nova_body/Nova_Created/nova_body/designs/silence_detector.md)
- [nova_body/Nova_Created/nova_body/designs/stretch_reacher.md](../nova_body/Nova_Created/nova_body/designs/stretch_reacher.md)
- [nova_body/Nova_Created/nova_body/designs/stretch_watcher_night_quality.md](../nova_body/Nova_Created/nova_body/designs/stretch_watcher_night_quality.md)
- [nova_body/Nova_Created/nova_body/designs/todo_scan.md](../nova_body/Nova_Created/nova_body/designs/todo_scan.md)
- [nova_body/Nova_Created/nova_body/designs/video_watcher.md](../nova_body/Nova_Created/nova_body/designs/video_watcher.md)
- [nova_body/Nova_Created/nova_body/designs/voice_check.md](../nova_body/Nova_Created/nova_body/designs/voice_check.md)
- [nova_body/Nova_Created/nova_body/designs/voice_preview.md](../nova_body/Nova_Created/nova_body/designs/voice_preview.md)
- [nova_body/Nova_Created/nova_body/designs/want.md](../nova_body/Nova_Created/nova_body/designs/want.md)
- [nova_body/Nova_Created/nova_body/senses/brand_new_sense.py](../nova_body/Nova_Created/nova_body/senses/brand_new_sense.py)
- [nova_body/Nova_Created/nova_body/senses/qptest.txt](../nova_body/Nova_Created/nova_body/senses/qptest.txt)
- [nova_body/Nova_Created/nova_body/tests/__init__.py](../nova_body/Nova_Created/nova_body/tests/__init__.py)
- [nova_body/Nova_Created/nova_body/tests/art_by_date_test.py](../nova_body/Nova_Created/nova_body/tests/art_by_date_test.py)
- [nova_body/Nova_Created/nova_body/tests/comfy_inspect.py](../nova_body/Nova_Created/nova_body/tests/comfy_inspect.py)
- [nova_body/Nova_Created/nova_body/tests/cwd_probe.py](../nova_body/Nova_Created/nova_body/tests/cwd_probe.py)
- [nova_body/Nova_Created/nova_body/tests/dir_shape.py](../nova_body/Nova_Created/nova_body/tests/dir_shape.py)
- [nova_body/Nova_Created/nova_body/tests/dir_shape_health_v2.py](../nova_body/Nova_Created/nova_body/tests/dir_shape_health_v2.py)
- [nova_body/Nova_Created/nova_body/tests/dir_shape_history.py](../nova_body/Nova_Created/nova_body/tests/dir_shape_history.py)
- [nova_body/Nova_Created/nova_body/tests/handoff.py](../nova_body/Nova_Created/nova_body/tests/handoff.py)
- [nova_body/Nova_Created/nova_body/tests/memory_reach.py](../nova_body/Nova_Created/nova_body/tests/memory_reach.py)
- [nova_body/Nova_Created/nova_body/tests/quiet_part_watcher.py](../nova_body/Nova_Created/nova_body/tests/quiet_part_watcher.py)
- [nova_body/Nova_Created/nova_body/tests/quiet_part_watcher_test.py](../nova_body/Nova_Created/nova_body/tests/quiet_part_watcher_test.py)
- [nova_body/Nova_Created/nova_body/tests/reach_back.py](../nova_body/Nova_Created/nova_body/tests/reach_back.py)
- [nova_body/Nova_Created/nova_body/tests/reach_watcher.py](../nova_body/Nova_Created/nova_body/tests/reach_watcher.py)
- [nova_body/Nova_Created/nova_body/tests/reach_watcher_test.py](../nova_body/Nova_Created/nova_body/tests/reach_watcher_test.py)
- [nova_body/Nova_Created/nova_body/tests/run_reach.py](../nova_body/Nova_Created/nova_body/tests/run_reach.py)
- [nova_body/Nova_Created/nova_body/tests/self_gauge.py](../nova_body/Nova_Created/nova_body/tests/self_gauge.py)
- [nova_body/Nova_Created/nova_body/tests/self_memory.py](../nova_body/Nova_Created/nova_body/tests/self_memory.py)
- [nova_body/Nova_Created/nova_body/tests/self_voice.py](../nova_body/Nova_Created/nova_body/tests/self_voice.py)
- [nova_body/Nova_Created/nova_body/tests/silence_detector.py](../nova_body/Nova_Created/nova_body/tests/silence_detector.py)
- [nova_body/Nova_Created/nova_body/tests/stretch_reacher.py](../nova_body/Nova_Created/nova_body/tests/stretch_reacher.py)
- [nova_body/Nova_Created/nova_body/tests/test_reach_watcher.py](../nova_body/Nova_Created/nova_body/tests/test_reach_watcher.py)
- [nova_body/Nova_Created/nova_body/tests/test_self_comparison.py](../nova_body/Nova_Created/nova_body/tests/test_self_comparison.py)
- [nova_body/Nova_Created/nova_body/tests/test_self_delta.py](../nova_body/Nova_Created/nova_body/tests/test_self_delta.py)
- [nova_body/Nova_Created/nova_body/tests/test_todo_scan.py](../nova_body/Nova_Created/nova_body/tests/test_todo_scan.py)
- [nova_body/Nova_Created/nova_body/tests/test_voice_preview.py](../nova_body/Nova_Created/nova_body/tests/test_voice_preview.py)
- [nova_body/Nova_Created/nova_body/tests/voice_check.py](../nova_body/Nova_Created/nova_body/tests/voice_check.py)
- [nova_body/Nova_Created/nova_body/tools/__init__.py](../nova_body/Nova_Created/nova_body/tools/__init__.py)
- [nova_body/Nova_Created/nova_body/tools/function_count.py](../nova_body/Nova_Created/nova_body/tools/function_count.py)
- [nova_body/Nova_Created/nova_body/tools/self_comparison_OLD.py](../nova_body/Nova_Created/nova_body/tools/self_comparison_OLD.py)
- [nova_body/Nova_Created/README.md](../nova_body/Nova_Created/README.md)
- [nova_body/nova_witness/fetch_witness_model.cmd](../nova_body/nova_witness/fetch_witness_model.cmd)
- [nova_body/nova_witness/start_witness.cmd](../nova_body/nova_witness/start_witness.cmd)
