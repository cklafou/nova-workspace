<!-- @nova: Describe Nova faculties, ownership boundaries and execution paths. -->
# Architecture and ownership

_Facts regenerated 2026-12-28T22:58:23+00:00 from source (input `c3e1983ec50b`). Explanations carry their own review dates, and ⚠ marks a section whose sources changed since its review. Source-derived facts are not runtime certification._

## Execution path

> ⚠ **Review needed.** Since this section was reviewed (2026-12-28): changed `general_tools/faces/nova_chat/server.py::_run_ai_response_owned`, `nova_body/nova/acting/computer/tools.py`, `nova_body/nova/acting/computer/viewport.py`, `nova_body/nova/acting/computer/windows.py` and 7 more. Re-read it against the code, update it in `general_tools/maps/architecture_map/orient.py`, then run `python general_tools/maps/architecture_map/orient.py --mark-reviewed "ARCHITECTURE.md#Execution path"`.

In Observatory, Atlas shows the current Python import graph and a small set of identified HTTP
and path loads. A link shows what code references. The Activity view records actual entries in
selected loaded functions of this NovaChat worker, alongside successful local desk actions.
It cannot see into other processes. Background hides routine GET requests and socket pings by
default. Async work with no known immediate caller lights only the destination.

Nova's body owns thinking and work. The chat window and voice gateway are interfaces to it.
The usual path is:

1. **Start and connect.** `nova_start.py` manages the local model, chat worker and supporting
   processes. `general_tools/faces/nova_chat/server.py` hosts HTTP/WebSocket input and the desktop
   controller. ChatAccess checks local requests before any handler can read a message or send
   history. The desktop obtains a worker credential on each new socket. The console widget calls
   the same chat origin, which contacts the launcher using a separate local credential.
   `--chat-only` keeps the controller and Collaboration available while Nova's model,
   body runtime and autonomous background work are off. Conversation power replaces the owned
   worker as it changes modes; closing a conversation, stopping a reply and stopping Nova are
   different actions. See Operations, Run and stop.
2. **Admit the request.** The face records speaker/correlation information and hands accepted
   work to `nova.runtime.conversation` and `nova.runtime.work_owner`. The body persists admitted
   inputs before acknowledgement. A display name or request ID is not authentication; see the
   Security model. Multiple conversation tabs still share one runtime, not independent agents.
3. **Build context.** `nova.context.messages.ConversationContext` formats the conversation;
   `nova.context.grounding.WorkspaceContext.prepare_nova_context` adds relevant workspace and
   semantic-memory context. The face and headless human-response path use these shared helpers.
   Identity, current requests, task checkpoints and completed-action facts are distinct inputs.
   `nova.context.budget` estimates text cost and fits the prompt; it does not count image tokens
   or guarantee an exact tokenizer budget. Protected active requests cannot simply be evicted:
   if their anchors alone exceed the budget, fitting fails explicitly. Ordinary history and raw
   observations can be shortened, with omissions disclosed.
   Text that changes with every message (clock, open tasks, mentioned files, recall) goes after
   `LIVE_SPLIT`. `reply_loop` sends it to the local model as one body-supplied record after the
   current request, never in the conversation list that checkpoints and cloud reviewers read.
   Changing text placed ahead of the self-model makes llama.cpp read the whole prompt again.
4. **Think and act.** `nova.runtime.model.model_calls.ModelClient` dispatches to the registered
   provider client. Nova's implementation is `nova.thinking.reply_loop`: it calls the local
   OpenAI-compatible provider, interprets tool proposals and dispatches them through
   `nova.acting.tool_router`. Tool results return as receipts for later model steps. Pipeline
   events identify the supervised run, operation and actual outcome. Display-only byte
   counts from earlier assistant messages are filtered before generation. Imitation receipt
   lines in a new draft cause a bounded retry before dispatch or audit. A repeated failure
   stops that response. This check covers the known display syntax, not all false prose.
5. **Check and publish.** `nova.checking.witness` constructs an evidence-limited audit of the
   candidate reply, including available pixels, receipts and its frozen request revision.
   The inline auditor currently uses the main local provider in a separate context. Starting
   the separate witness server on 8081 does not automatically make it the inline auditor.
   Structured output constrains verdict/tool syntax; it cannot make a model's judgment correct.
   Missing, malformed, incomplete or failed audits remain unapproved. Delivery and approval are
   separate fields, so delivered text is not automatically PASS.
   After tool use, an explicit evidence gap or a disputed observation can prompt a fresh
   look. The model gets a neutral placeholder, the last available frame and a question.
   Tool results stay available. Two retries without new work, or an earlier repeat, lead
   to one last status question. Even a short revision gets checked again. These retries
   require an eligible text turn with tools allowed and at least three steps remaining.
   An unresolved reply can still be delivered with a warning.
   Native function tags and name/arguments objects must describe one complete call.
   On both desktops, scroll defaults to down under the pointer. Use up=true for up.
   Each Windows notch sends 120 wheel units and checks control and focus again.
   Triple-click can select a line or field. Look again to verify the result.
6. **Retain the result.** The face durably stores committed segments before publishing them,
   then reconciles the final aggregate without replaying each part. The body retains input
   coverage and work checkpoints. Semantic indexing runs asynchronously for eligible replies
   and segments. See [Memory and learning](#memory-and-learning). A useful segment can be
   delivered while the same work continues. The final-admission seal leaves later inputs for
   the next turn rather than silently attaching them to an already committed answer.

**Reading and remembering.** `read_file` supports UTF-8 text and gzip, with `start_line`
and `lines` for a section or a negative starting line for the end. Check the partial-read
header before drawing conclusions. The Witness can request the same ranges. Context includes
kept notes. Eligible conversational text turns can ask the local model after delivery whether
to call `remember`. It checks the quotation against a trusted speaker's actual words before
saving a note. A promise to remember is insufficient evidence of a write.

**Continuation and recovery.** `ConversationTurns`/`ActiveTurn` preserve ordered compatible
follow-ups at completed model/tool boundaries. They do not modify an HTTP inference request
already running, and new input does not reset the total loop or audit allowances. The
`request_contract.CurrentRequest` record keeps real applied requests separate from internal
correction prompts. Each candidate retains its own input revision, evidence and delivered parts.
An explicit no-tools request also forbids auditor reads. Before subsequent provider calls, a
bounded current-work record carries applied inputs and completed-action facts; historical NOW
cards and earlier correction prompts are not the current request.

`WorkCoordinator` serializes conversational and autonomous work under one owner. Durable state
is in `nova_body/logs/runtime/active_work.json`; task continuity remains in the existing
`nova_body/Tasking/tasks.json`. An interrupted mutation with a recorded start but no confirmed
result is uncertain and must be reconciled using actual observation receipts before replay.
A conversation with delivered final answers, completed generations and covered inputs may
end when an uncertain action has a recorded result. Its exact repeat fingerprint survives
history rotation and requires a fresh observation. Desktop input requires a matching
desktop view. An observation never grants permission or guarantees a repeat is safe.
Active, interrupted and unpublished work retain their recovery barriers. A stale completed
conversation is recognized on load and archived at the next claim. Disputed saved replies
are withheld from recovery context. Earlier speech establishes what was said. It cannot
verify an external effect.
This is not exactly-once execution. Explicit Stop records cancellation and waits for supervised
cleanup; a pending cleanup report does not mean the child process has stopped. The scheduler's
lifetime and cancellation of one owned run are separate.

**Voice follows the same body path.** The detachable code is in
`general_tools/faces/voice_gateway/`, launched by `faces/nova_chat/voice_control.py` through the
original `general_tools/voice_gateway/.venv` interpreter. Settings remain in
`_admin/voice_gateway.json`; device selection is separately stored in `_admin/voice_devices.json`.
Status checks do not capture or play audio. A call must be explicit.

VoiceSession matches acknowledged request/reply pairs, response/run IDs and input revisions.
It speaks eligible committed text rather than raw generated tokens, carries the candidate's
actual audit status, and avoids speaking the terminal aggregate twice. The default `delivered`
audit gate can speak delivered unapproved text; `pass_only` requires explicit PASS. Slow accepted
requests remain correlated with a warning. New input preserves committed queued speech; output
mute, Stop and close flush it. Full-duplex barge-in cuts current audio and holds later units during
recognition. End call sends scoped cancellation for its owned requests and distinguishes a final
acknowledgement from an unconfirmed stop. These IDs correlate work; they do not authenticate it.

The prepared recognizer is local Whisper large-v3-turbo, English, CPU int8, with Silero VAD.
Windows system speech is a labelled temporary voice. The two-second pause allowance is speech
endpointing, not reply latency. `voice_fast` can keep thinking off during plain conversational
continuation; actual tool work or correction switches it on. Final auditing still applies.
Input transcription, generated text, synthesized WAV, playback API completion and a listener's
report of hearing establish different stages. None certifies the next stage automatically.

**Autonomy and computers.** `nova.thinking.wake_cycle` chooses bounded work, reflection or rest;
the same work owner admits human attention at natural boundaries and preserves completed work.
Task acceptance checks and reconciliation are separate from the model saying DONE. Saved
observations are Nova-authored context, not independent proof or permission. Staging is a test
workspace, not an OS security boundary.

**Desktop and shell.** The regular computer tools default to Nova's Linux guest on X11
display `:1`. `computer_exec` runs Bash. `run_command` runs Windows PowerShell, with a default
of 30 seconds and an optional timeout up to 600 seconds. A rejected working directory is a
preflight failure, as is a missing edit target or unmatched text before publishing. A returned
nonzero exit records a failed build. An error can still mean partial changes. A timeout,
cancellation or missing result requires verification before recovery. The current work step
keeps accepted reconciliations visible so an old instruction cannot imply a new hold.
The Witness receipt list includes the actual response to a recovery request, including
refusals. The response establishes what the checkpoint accepted. Verifying the underlying
effect still requires inspecting the later read-only observations.
Omit DISPLAY to launch on the guest desktop. A leading override of another display triggers
a warning alongside the shell output. Check the visible windows to confirm the launch.
Empty shell proposals fail before dispatch. PowerShell can exit zero after a missing-path
error, so the displayed outcome flags stderr and retains the raw exit code. Failed text
matches can show a similar line as evidence. An approximate match never changes a file.
Long jobs trim history and system context in chunks to keep more of the prompt stable.
Rounding preserves room for the instruction prefix and continuity checkpoint when they fit.
After a tool-backed text reply, Nova can close completed work or continue the same turn.
Follow-up prompts are bounded and yield to an explicit question, blocker or no-tools request.
A private DONE closes the reply without publishing a new audit. Check each visible segment's
verdict separately. The last verdict alone cannot certify the entire exchange.

Use `target="host"` with status, look, watch or action for the shared Windows primary screen.
NovaChat's Runtime controls turn sharing on for one session. Stop sharing, Ctrl+Alt+F12,
taking control, global Stop or a worker restart revokes it. The screen switch covers those
desktop tools only. Existing PowerShell access is independent. There is no background
capture. A look is a single image. A watch samples two or three frames on demand.
Windows frames pass in memory to the provider and auditor without a screenshot artifact
on disk. Guest images are saved to local computer logs. On either desktop, a single look
estimates repeated horizontal lines when NumPy is available. The pixels stay unchanged.
A measurement error leaves the original observation available and marks estimates unavailable.
Borders can look like controls. Read labels from a close crop. Each observation reports
the actual image dimensions and viewport. The shared `nova/acting/computer/viewport.py`
checks the point and maps it to the display. With
`coordinates="image"`, input maps back to that view, including any crop or scaling. With
`coordinates="screen"`, use physical pixels. After a crop or resize, include one of these choices
at the top level of every move, click, double click or drag. Put pointer fields inside
`parameters` or directly beside `action`. Mixing both forms fails before dispatch. A full-size
view defaults to screen pixels. Click needs a point. Use `windows` to identify a visible
window and `focus` with its ID to switch. Then look again. Desktop input checks the current
operation, foreground window and display size. These checks cannot detect changes within a
window, so confirm field selection before typing and inspect the result afterward.
Invalid points rejected by local argument validation carry
`dispatch=not_started`. An exception from the driver itself can still leave an uncertain
action. Check the application before retrying. Text edits require a unique match unless
`replace_all=true`, preserve mixed line endings, and return a SHA-256 readback.

**Future mobile target (design only).** Start with Android and validate on the current
Samsung Galaxy S21 Ultra. Keep model-specific defaults out of the protocol. On a new Galaxy,
pair the new device and revoke the old pairing. Put device routing and identity in Nova Body.
A paired native client should advertise its available screen, control and app APIs each session.
Use device ID, foreground app, orientation, viewport, system insets and a screen revision
with every action. Map coordinates from the returned image into the current viewport.
Allow only capabilities reported at runtime. An unavailable driver returns an explicit error.
Read labels and bounds where available, with a consented screen image for visual context.
Reject stale actions on app switch, rotation, disconnect or lock. Re-observe after acting.
The phone should stop locally even if the host is unreachable. A paired watch can request
a stop and show confirmation. Report unsupported actions directly. Keep credentials,
raw screen buffers and personal notifications out of the public project and Drive mirrors.
Use Google sign-in for account identity, with a separate revocable device pairing and
visible session controls. Orient explains the architecture. The live capability list comes
from the authenticated device, including changes to permissions and unavailable tools.
Use [Android MediaProjection](https://developer.android.com/media/grow/media-projection)
with consent for each capture session. Respect [protected screens](https://developer.android.com/security/fraud-prevention/activities).
Prefer documented app actions. An enabled [AccessibilityService](https://developer.android.com/reference/android/accessibilityservice/AccessibilityService)
can expose some controls and gestures. [Google Play policy](https://support.google.com/googleplay/android-developer/answer/10964491)
prohibits a general assistant from autonomously planning and executing actions through this API.
First verify a user-directed task in Observatory. Rotate the screen before acting and check
that the original coordinates are rejected. End sharing on the phone, then confirm that
neither the PC nor the watch can continue the session.
No mobile connection, remote desktop server or public port is enabled by this design.

**Collaboration is separate.** Codex/Cowork messages use the controller broker and its separate
durable history. Mounted files under excluded `Temp/collaboration` are transport artifacts, not
Nova's conversation or memory. They need the broker. The retired host-desktop Claude ping tool
is not part of Nova's active tool route. This excludes automatic room ingestion; it is not a
separate OS security boundary against Nova's deliberately authorized host access.

These statements describe current source contracts. The next evidence section distinguishes
tested cases from untested end-to-end behavior; source organization alone proves neither speed
nor reliable autonomous judgment.

## Body faculties

> ⚠ **Review needed.** Since this section was reviewed (2026-12-28): changed `nova_body/nova/acting/computer/tools.py`, `nova_body/nova/acting/computer/viewport.py`, `nova_body/nova/acting/computer/windows.py`, `nova_body/nova/acting/tool_router.py` and 2 more. Re-read it against the code, update it in `general_tools/maps/architecture_map/organization.py`, then run `python general_tools/maps/architecture_map/orient.py --mark-reviewed "ARCHITECTURE.md#Body faculties"`.

| Part | Responsibility | Python sources |
|---|---|---:|
| `nova_paths` | Canonical body/workspace paths; relocated state never falls back to a second copy. | 1 |
| `nova/runtime` | Lifecycle, work ownership, conversation storage, model connections and logbook code. Historical receipts are evidence, not proof of current behavior. | 20 |
| `nova/gateway` | Observatory Phone pairs a private owner device with NovaChat, Workshop, activity and eligible source. Includes a separate loopback preview. | 10 |
| `nova/settings` | Configuration loading and tunables; personal configuration stays in its existing data home. Some paths still keep independent constants. | 3 |
| `nova/thinking` | Reply loop, evidence rechecks, wake cycle, task board, task staging and speaker roles. | 10 |
| `nova/context` | Conversation messages, grounding, context budget and request contracts. | 5 |
| `nova/checking` | Witness, integrity, verification, audit protocol and evaluation; dev/control cases are open and the holdout remains sealed. Model launchers are external infrastructure. | 14 |
| `nova/memory` | Journal, goals, memory storage, embeddings and indexing code; personal records remain separate. Some overlap with router-owned journaling remains. | 10 |
| `nova/senses` | Time, environment, presence, touch, sight, web access and proprioception. | 14 |
| `nova/acting` | Tool execution, verified text edits and on-demand desktop observation. Guest input obeys human handoff. Windows desktop sharing is session-scoped. Both desktops check the active window, screen size and current operation. A look can measure repeated horizontal lines. Cropped and resized views share one coordinate mapping. Host commands run separately. | 20 |
| `nova/creating` | Forge, imagination and curiosity; authored artifacts remain in Nova_Created. Imagination uses optional external ComfyUI services. | 6 |

Legacy compatibility entries: 87 Python files. These forward old names to the canonical areas above; they are not additional faculties. Edit canonical code.

## Persistent ownership

| Canonical path | Owns |
|---|---|
| `nova_body/memory` | Personal memory and operational state, including autonomy, roles, tunables and loadout intent. |
| `nova_body/logs` | Transcripts, receipts, events, diagnostics and retained history. |
| `nova_body/SELF` | Nova's self-model, reference material, portrait and avatar project. |
| `nova_body/Tasking` | Persistent task board and generated human view. |
| `nova_body/nova_memory_db` | LanceDB data; preserve independently of code and never assume a folder exists means recall works. |
| `nova_body/KoELS` | Expert/loadout manifests; weights remain an explicitly configured inference-provider dependency. |
| `nova_body/Nova_Created` | Nova's authored artifacts and forged extensions. Face-dependent extensions are optional even when stored here. |
| `nova_body/nova_config.json` | Body settings, including optional cloud-provider configuration. |
| `nova_body/nova_status.json` | Persisted body status. |


`nova_paths.py` resolves those locations. `NOVA_BODY` can identify an independently relocated body;
`NOVA_WORKSPACE` identifies the surrounding optional project. Historical relative tool paths such
as `memory/STATUS.md` resolve to body state; no legacy on-disk state fallback is used. Shell commands
must use the current canonical paths. The code migration leaves personal documents in place. A future
explicit data relocation must preserve those documents intact rather than rewrite them as new memories.

`models/`, `llama/` and `prompt_cache/` belong to the inference provider. The cache is disposable;
weights and adapters are not. A portable body needs a configured, reachable provider and compatible
Python dependencies. External ComfyUI, VM/WSL, voice and mobile tunnel facilities must be checked
separately. Their availability is not established by source imports.

## Memory and learning

SELF/core and personal memory files ground each turn. Semantic recall uses LanceDB and an
asynchronous indexer. Chat history preserves what people said, including disputed claims.
NovaChat checks each generated reply or committed segment before queuing it. The body helper
`may_become_memory` accepts PASS and NOT_RUN. A promoted autonomous excerpt inherits an
exclusion from its source. INCOMPLETE, CONCERN, ERROR and unrecognized audits stay out of the
semantic index. Archive recovery respects the saved audit and keeps legacy rows without one.
An eligible memory may still be wrong. The recall header directs Nova to check current state
before acting, especially when another submission could duplicate an earlier one.
Both chat and headless execution receive body-owned context. A durable queue retains failed
writes for retry. Five expired worker leases become a visible failure, and a completed event key
can be submitted again; outstanding work still deduplicates. Failed jobs require explicit retry. Recovery indexes intact archived records without rewriting them; malformed rows
are reported individually. The `memory_search` tool distinguishes an unavailable store from no matches;
the automatic per-turn memory block is simply omitted while the store is not ready, and a failed search
raises instead of looking like an empty result.
Archived record timestamps are preserved, so record age differs from today's ingestion time.
See the dated evidence for coverage; an operational text index does not certify visual recall.
Text and visual SentenceTransformer loaders first request locally cached assets, avoiding a network
check on that path. Only a recognized missing-cache failure falls back to the existing first-install
download behavior; other failures remain failures. Per-model initialization locks and a separate
memory-store singleton lock prevent concurrent first-use construction. Both small encoders now use CPU and warm in the background at startup, with visible readiness/error
status; the visual encoder only warms when the visual table contains records. Store initialization
loads deduplication hashes without copying embedding vectors into a dataframe. Retrieval semantics
and original records are preserved; the warmup does not add memories. Dated cold/warm measurements
below separate startup expense from query time; no retrieval-accuracy improvement is claimed.

KoELS separates choosing a specialist manifest from equipping adapters. Changing scales within
a loaded set differs from restarting the provider with a different set. A live personality adapter
does not prove autonomous expert selection/restart works. The launcher already consumes the KoELS
boot-argument text file. Its serializers now pass each adapter and scale as one `path:0.0` argument,
with the batch form quoting the complete token. Disposable launcher and installed-parser checks
prove argument compatibility, not adapter loading, VRAM use or application of scales. The global
`--lora-init-without-apply` behavior is unchanged and still needs validation with real adapters.
Drives/wants and the hormone design are not evidence of online weight learning. Keep implemented controls distinct from biological analogies.

## Runtime evidence and open modernization work

> ⚠ **Review needed.** Since this section was reviewed (2026-12-28): changed `nova_body/nova/acting/computer/tools.py`, `nova_body/nova/acting/computer/viewport.py`, `nova_body/nova/acting/computer/windows.py`, `nova_body/nova/acting/tool_router.py` and 7 more. Re-read it against the code, update it in `general_tools/maps/architecture_map/orient.py`, then run `python general_tools/maps/architecture_map/orient.py --mark-reviewed "ARCHITECTURE.md#Runtime evidence and open modernization work"`.

**December 29 recovery check.** The next practice reply after 003116-177 was incorrectly
approved. Both turns shared one recovery record despite two completed generations,
two delivered final replies and covered inputs. Their earlier runtime transcript rows
lacked audit metadata. The revised path forwards the status to the runtime transcript,
masks failed checks in the Witness record, and distinguishes reports from external proof.
The old practice checkpoint was recognized as finished in a read-only check.

**December 29 local checks.** In practice turn 003116-177, a disputed completion reached
chat. The semantic queue and index for that session held only the incoming prompt.
The fresh practice run is a separate test of the revised challenge and action paths.
On Windows with PyAutoGUI 0.9.54, the staged driver moved the first visible Notepad
line from 1 to 7 with two downward notches. This measures scrolling in that application.

**December 28 evidence check.** In a local practice run, Nova reported an external result
that the supplied screenshots did not establish. The previous loop delivered the incomplete
draft immediately. Replaying that captured draft and audit through the revised loop requested
another check before delivery. The correction and repeated-answer branches used simulated
continuations. This establishes the retry behavior only. A fresh task still requires checking
the actual outcome independently.

**December 28 guest desktop.** On the old build Nova launched a Linux calculator, clicked
the correct constant and reported the displayed value. Two requested close-ups were actually
full screen. Nova and Witness both missed that. The launch verifier returned unknown, and
Nova reconciled it on request with a fresh look. Witness did not see that recovery action.
The updated code now supplies both view geometry and recovery responses. With isolated chat
history, the local model used the ordinary router and real calculator. It chose a 227 by 340
crop, clicked inside it, then read 2.7182818 from a second crop. On a new request it chose
the square control and checked the displayed 7.3890561. A follow-up canceling the next
calculation after the initial look led to no input attempt. Codex checked the visible result.
These trials cover one app. General planning, unsolicited initiative and continuity after a
topic change still require separate evidence.

**December 28 Windows preview.** The first attempt missed the eye slider several times.
Nova reported that both eyes stayed open. With the new generic measurements of repeated
horizontal lines, she took a fresh full-screen look, chose a point on the right-eye control,
clicked once and looked again. Codex independently verified the wink in Cubism. EyeR Open
went from 1.0 to 0.0 and EyeL Open stayed at 1.0. Codex opened and zoomed the editor and
asked her to match the label to the measured lines. No target coordinates were supplied.
Nova skipped the requested close crop. This establishes one successful preview with the
editor prepared. Reliable precision in other layouts and verification before persistent
edits remain open. Witness, the saved segment and the delivered reply all showed PASS.

**December 27 Cubism check.** Nova read two draw orders correctly but missed the field after
a crop. Select All selected the model. Sharing was stopped before typing. A follow-up described
steps without new actions and drew a Witness concern. In a fresh, supervised chat with the
field location supplied, Nova looked, double-clicked, checked selection, entered the new draw
order and read both rows back. Codex confirmed the two values in the editor. This establishes
guided operation of an ordinary desktop app. Independent targeting still needs work. The
explicit coordinate choice for cropped and resized views was added after this test.
On a later attempt Nova found the closed eye on her own. The old driver rejected two
clicks with top-level x and y before input. A later check of the slider confirmed it had
stayed closed. Tests replay those points through the revised driver with a simulated desktop.

**December 27 tool checks.** Both local collaborator credentials were accepted in a live
handshake. Nova used her Linux guest and project tools, then reviewed her script in Windows
Notepad during a supervised sharing session. Direct focus failed. She observed the desktop,
clicked the correct window, jumped to the end, reported the last statements accurately and
closed the document. Sharing was switched off. She had seen the script before. This checks
control and readback, while an unfamiliar screen would provide stronger evidence of visual
recognition. Verify real edits separately against the ledger, file and target application.

A follow-up measured two files but claimed to see a screen. A narrow wording check now
intercepts some unsupported claims before tool dispatch. Witness also receives an explicit
notice when this turn supplied no pictures. Replaying that original reply with its single
receipt and no earlier session history returned CONCERN on the local model. A truthful
measurements-only control passed. Neither check guarantees visual accuracy.

**December 24 desktop access checks.** An isolated Windows build passed 656 Python tests with
four skips and 33 JavaScript tests. A separate 96-test run covered the final peer check, local
clients and lifecycle. Disposable services exercised the framed and standalone chat page, Atlas,
a hidden Tk console, fresh launcher credentials after restart and both PowerShell stop requests.
These checks did not restart a running stack, load a model or activate phone access.

**December 19 source baseline.** Commit 8ad6ea8b64 records the migrated code and excludes local
archives. The isolated baseline ran 295 body cases, 634 external cases (four initially skipped)
and 33 browser-interface cases. The installed voice environment covered the native readiness skip.
Three optional training checks were skipped. No live conversation or personal data was used.
The canonical static import report is in Architecture/Calls_Master_Index.md.

**Last live migration checkpoint: 2026-11-04.** The organization migration is deployed. Canonical body code
is under `nova_body/nova/`; interfaces, maintenance, maps and launch tools are under
`general_tools/{faces,upkeep,maps,launch}/`. Personal data, installed environments and model files
remain in place. Old imports and script paths retain explicit compatibility forwarding; edit
the canonical implementation. The follow-up fixes package imports in the voice gateway and
restores its original `_admin/voice_gateway.json` filename. Neither settings filename existed
on this PC when checked, so the mistaken name had not changed today's loaded defaults.

The prompt-cache failures were stale expectations, not a reason to revert witness policy.
All ten old hashes reproduce at Git commit `237d794297`; later audio-evidence and request-coverage
changes made them obsolete. Readable synthetic golden fixtures now protect the complete
non-budget message objects, while separate tests check budget text, prefix stability, exact
clock placement, audio-stage distinctions, request coverage and strict verdict parsing.

**December 23 prompt order.** Two-turn tests now check that changing the clock and recall
preserves the prompt through the previous request. The provider receives live context and the
current step together on the first call. Tool results and follow-ups remain separate. Two local
model-only replays with intervening audits restored 28,803 tokens and read 1,315 on the second
reply. Mean prompt evaluation fell from 21.79 to 1.65 seconds. Full reply latency remains unmeasured.

**What the follow-up actually exercised:**

| Area | Observed result | Limit |
|---|---|---|
| Main inference | Installed Qwen 3.8 27B Q6 and selected v7 epoch-1 adapter loaded on the two GPUs; configured context 65,536; two exact synthetic replies, with cache reuse on the repeat | Small prompts, not a full-window stress test or personal-context conversation; toy response times are not voice latency |
| Audit inference | Canonical constrained audit prompts on both the main model and separate 4B witness returned PASS for a matching receipt and CONCERN for a contradicted number | Two controlled cases per model; not general auditor accuracy |
| Audio | Installed legacy voice environment synthesized a 3.83-second Zira WAV; local Whisper recognized its number; Silero detected speech; a brief microphone buffer was read and discarded; quiet device playback completed and timed cancellation returned `cut` | No human hearing confirmation, microphone recognition score, natural conversation or avatar lipsync; synthetic WAVs removed |
| Guest VM | Canonical WSL backend ran Bash as `nova`, wrote/read/removed one unique `/tmp` fixture, ran guest PowerShell (`pwsh`) and reached the authenticated active desktop | No model-driven GUI task, screenshot judgment, new provisioning, snapshot or restore; ownership marker was absent and no provisioning was attempted |
| Compatibility | Fresh processes imported voice packages without claiming generic sibling module names; old/new package identities matched and direct/module help entrypoints worked | Imports and CLI parsing do not certify all optional runtime backends |

The temporary model servers used private loopback ports and were stopped afterward. Production
stayed chat-only during these probes. Before controller restart, all 33,682 protected files matched
their earlier size/mtime metadata. The restart's normal updater check then rewrote its own
`general_tools/nova_updater/state/updater_state.json`; the other 33,681 files still matched. This
is a metadata comparison, not a content-hash certification of every file. The updater exception,
exact commands, results, initial harness failures and corrected reruns are retained in the
follow-up evidence directory named in the dated AI note.

**Remaining behavioral limits.** A real natural voice conversation, human hearing/voice preference,
native avatar timing, full personal-state Pluck across all faculties, autonomous end-to-end VM work,
adapter switching and broad witness reliability are separate acceptance tasks. Passing these
bounded probes does not erase earlier failed behavioral tests. No paid training, external download
or sealed holdout evaluation was performed in this follow-up.

The earlier record contains real off-topic replies, omitted follow-ups, incorrect approvals and
long cold-start delays. It also contains narrow successes in continuation, caching and recovery.
Keep their scopes separate: a warm prefill improvement is not a guarantee of low end-to-end latency;
transport continuity is not semantic compliance; valid audit JSON is not factual proof. The rejected
witness-policy candidate remains rejected, and its holdout stays sealed.

For the detailed dated record, see the [archived pre-follow-up narrative](Architecture/evidence/2026-11-04-prior-runtime-narrative.md),
[autonomy evaluation](Architecture/evidence/2026-10-01-autonomy.md),
[modernization evidence](Architecture/evidence/2026-10-02-modernization.md),
[voice/continuity validation](Architecture/evidence/2026-10-05-voice-continuity-validation.md),
[voice repair validation](Architecture/evidence/2026-10-05-voice-repair-validation.md) and
[agent harness comparison](Architecture/evidence/2026-10-05-agent-harness-comparison.md).
Historical receipts and old test totals are observations from their stated checkpoint, not a
claim about the processes running now. Use Operations, Test meaningful behavior, for the next test.

## Nova's shelf

Tools Nova wrote for herself live in `nova_body/Nova_Created/`: `nova_body/tools/` for pluck-safe
tools and `general_tools/tools/` for tools that need the face, with tests beside them in `tests/`.
Each exposes `TOOL = {name, description, params, version}` and `run(**args) -> str`, and the forge
(`nova_body/nova/creating/forge/`, formerly `nova_forge`) discovers them. This table is generated from the files themselves, so she no longer has to keep it
by hand. A test file existing is not evidence that it passes.

| Tool | What it does (its own `TOOL` description) | Side | Test file |
|---|---|---|---|
| [`art_by_date`](../nova_body/Nova_Created/nova_body/tools/art_by_date.py) | List my own images sorted by creation date, optionally filtered to the last N weeks. Returns a clean readable list, newest first. | body (pluck-safe) | no |
| [`capability_inventory`](../nova_body/Nova_Created/nova_body/tools/capability_inventory.py) | List every tool installed in nova_body, read from the actual files, not memory. Optional tool_name filter. | body (pluck-safe) | yes |
| [`comfy_inspect`](../nova_body/Nova_Created/nova_body/tools/comfy_inspect.py) | Read a ComfyUI workflow json and report what's in it: node count, types present, whether img2img or full-body framing levers are wired in. | body (pluck-safe) | yes |
| [`cwd_probe`](../nova_body/Nova_Created/nova_body/tools/cwd_probe.py) | Find out exactly which directory I'm in, so I stop guessing. | body (pluck-safe) | yes |
| [`dir_shape`](../nova_body/Nova_Created/nova_body/tools/dir_shape.py) | Instant read of a directory's shape: depth, file count, types, heaviest file. | body (pluck-safe) | yes |
| [`dir_shape_health`](../nova_body/Nova_Created/nova_body/tools/dir_shape_health.py) | Diagnose whether a directory is unwell: stale folders, dead weight, orphaned configs, activity spread. Returns a short health note. | body (pluck-safe) | yes |
| [`dir_shape_history`](../nova_body/Nova_Created/nova_body/tools/dir_shape_history.py) | Read a full snapshot log and describe how a directory evolved over multiple days: file count, size, folder additions/removals, quietest vs busiest day. | body (pluck-safe) | yes |
| [`function_count`](../nova_body/Nova_Created/nova_body/tools/function_count.py) | *Module — no `TOOL` dict, so not callable as a tool.* | body (pluck-safe) | no |
| [`handoff`](../nova_body/Nova_Created/nova_body/tools/handoff.py) | Deliver a finished answer as a handoff block: conclusion first, reasoning behind a collapsed section Cole can expand. | body (pluck-safe) | yes |
| [`memory_reach`](../nova_body/Nova_Created/nova_body/tools/memory_reach.py) | Compare two nights of journal/notes and report what changed about me between them. | body (pluck-safe) | yes |
| [`nightly_self_snapshot`](../nova_body/Nova_Created/nova_body/tools/nightly_self_snapshot.py) | Save tonight's self-model as a timestamped snapshot so tomorrow's me can compare against it. | body (pluck-safe) | no |
| [`ordered_reads`](../nova_body/Nova_Created/nova_body/tools/ordered_reads.py) | *Module — no `TOOL` dict, so not callable as a tool.* | body (pluck-safe) | no |
| [`quiet_part_watcher`](../nova_body/Nova_Created/nova_body/tools/quiet_part_watcher.py) | Which of my own senses hasn't been used in a while. Reads the tool-call log, not the journal. | body (pluck-safe) | yes |
| [`reach_back`](../nova_body/Nova_Created/nova_body/tools/reach_back.py) | Pulls the conversation around a specific time. '10:16' or '2026-08-02T10:16'. Returns ±5 minutes of turns formatted for reading. | body (pluck-safe) | yes |
| [`reach_watcher`](../nova_body/Nova_Created/nova_body/tools/reach_watcher.py) | Watch a draft line for reach-before-commit: invented backstory, padded effort, detail that serves your image more than the truth. Returns clean or flags the… | body (pluck-safe) | yes |
| [`reacher`](../nova_body/Nova_Created/nova_body/tools/reacher.py) | Compares today's self-observations against yesterday's snapshot and reports what has changed. lookback_hours=0 means compare against the most recent snapshot… | body (pluck-safe) | yes |
| [`self_comparison`](../nova_body/Nova_Created/nova_body/tools/self_comparison.py) | *Module — no `TOOL` dict, so not callable as a tool.* | body (pluck-safe) | no |
| [`self_comparison_OLD`](../nova_body/Nova_Created/nova_body/tools/self_comparison_OLD.py) | *Module — no `TOOL` dict, so not callable as a tool.* | body (pluck-safe) | no |
| [`self_delta`](../nova_body/Nova_Created/nova_body/tools/self_delta.py) | Compare two snapshots of my self-model and return what changed as a first-person feeling, not a file diff. | body (pluck-safe) | no |
| [`self_gauge`](../nova_body/Nova_Created/nova_body/tools/self_gauge.py) | What did I actually do this hour? Builds vs checks vs talk. No judgment, just the shape. | body (pluck-safe) | yes |
| [`self_memory`](../nova_body/Nova_Created/nova_body/tools/self_memory.py) | Search my own memory for what happened, what I know, who said it. Returns scored hits with confidence. | body (pluck-safe) | yes |
| [`self_voice`](../nova_body/Nova_Created/nova_body/tools/self_voice.py) | Read back what I sounded like on a particular day. Mine only. | body (pluck-safe) | yes |
| [`silence_detector`](../nova_body/Nova_Created/nova_body/tools/silence_detector.py) | How long since anything in a folder last changed. | body (pluck-safe) | yes |
| [`stretch_reacher`](../nova_body/Nova_Created/nova_body/tools/stretch_reacher.py) | Check posture and nudge Cole. | body (pluck-safe) | yes |
| [`todo_scan`](../nova_body/Nova_Created/nova_body/tools/todo_scan.py) | *Module — no `TOOL` dict, so not callable as a tool.* | body (pluck-safe) | no |
| [`tts_stub`](../nova_body/Nova_Created/nova_body/tools/tts_stub.py) | (TOOL is not a plain literal) | body (pluck-safe) | no |
| [`video_watcher`](../nova_body/Nova_Created/nova_body/tools/video_watcher.py) | Capture several frames from my own screen across a few seconds so I can describe actual motion instead of one still. | body (pluck-safe) | no |
| [`voice_check`](../nova_body/Nova_Created/nova_body/tools/voice_check.py) | Read a reply back and flag reached-for numbers, performed praise, or over-explanation before it ships. Returns a short verdict, never rewrites. | body (pluck-safe) | yes |
| [`voice_preview`](../nova_body/Nova_Created/nova_body/tools/voice_preview.py) | Catch performed tone and over-narration in a reply before it ships. Returns the cleaned text, or the original if nothing was caught. | body (pluck-safe) | yes |
| [`want`](../nova_body/Nova_Created/nova_body/tools/want.py) | Write or list a want you're pursuing. Writes one line per want with a timestamp so it survives your sleep and comes back with an age attached. | body (pluck-safe) | yes |
| [`self_memory`](../nova_body/Nova_Created/general_tools/tools/self_memory.py) | Ask my own memory a question. Returns the answer with a confidence note, or says I don't know instead of making one up. | face-dependent | no |

## Statically registered tools

`defer_task`, `resume_task`, `prepare_task_workspace`, `promote_task_workspace`, `computer_status`, `computer_look`, `computer_watch`, `computer_exec`, `computer_action`, `set_task_acceptance`, `run_command`, `read_file`, `write_file`, `append_file`, `replace_file_content`, `list_dir`, `create_task`, `task_progress`, `complete_task`, `generate_image`, `start_painter`, `what_can_i_paint_with`, `look_at`, `my_art`, `search_web`, `read_web`, `surprise_me`, `keep_curio`, `my_shelf`, `memory_search`, `remember`, `journal_note`, `journal`.

Forge can add discovered extensions. Registration is not live verification.
