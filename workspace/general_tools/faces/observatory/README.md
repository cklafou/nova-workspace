_Last updated: 2026-12-29 05:37:26_
<!-- @nova: Launch the Observatory desk, use the local conversation and verify the interface with synthetic data. -->
# Observatory

Open `workspace/Observatory.cmd` on this PC. It rebuilds the page and opens the desk at `http://127.0.0.1:8767/`. You do not need Google Drive. The launcher leaves the model, Watcher and autonomous work alone. If the desk port is unavailable, it opens the self-contained snapshot with fewer local controls.

## Start exploring

- **NovaChat** opens the conversation window. Choose **Start NovaChat** at the top to open the chat controller and its widgets. A separate NovaChat app window may open too. Once the controller is ready, **Start Nova** starts the model and services through that controller. Wait for **Connect to NovaChat**. The offline copy shows desktop launch instructions when you choose **Start NovaChat**. Open the desktop desk to connect.
- **Sidebar** icons open, minimize and restore each tool. A hollow dot marks a minimized tool. Its draft, scroll position and connection survive. Use the edge arrow to tuck the sidebar away. The sliders button beside **Arrange** opens **Sidebar settings**. **Hover to expand** is off by default. When enabled, move the pointer to the collapsed edge to see your tools without moving the windows. Move away to hide them or click the arrow to pin them. This browser remembers both settings. On narrow screens the tools sit along the bottom.
- **Connect to NovaChat** attaches to the active conversation on this PC. The desktop shows **Send as** above the composer. It starts with the active NovaChat speaker. Choosing a name here affects this window only. Use **Full NovaChat → Conversation → Options → + User** to register a missing display name. A speaker change in Full NovaChat also updates this window. Check the name before sending. Enter sends a real message. Shift + Enter adds a line. Use **Full NovaChat** for session history, Collaboration, services and the original widgets. Use **Open separately** if the embedded controller needs more room.
- **Atlas → System map** opens the current dependency view on this PC. Select a star or search Connections for a Python file. Select its name to see both directions. The green source links open Files at the import or call. **Atlas** in the reader takes you back to that file’s connections. Enable **Tests** for the verification layer.
- **Trace a check** sends one read-only version request to NovaChat. Follow the glow and open the caller or function in Activity. Chat-only mode is enough. Routine reads are under **Background**. Pause holds the view, and Clear empties the displayed events. After a long pause the worker starts a fresh observation window.
- **Chat & replay** keeps the original guided map and chat receipts. The standalone HTML has the guided view only.
- **Arrange → Chat + Atlas** places the map alongside the composer. When connected, new NovaChat events light the map. Explore and Replay work offline. The example illustrates a mid-reply correction with three possible outcomes. Pausing the map leaves the conversation running. A delivered message and a matching Witness verdict are separate facts. The trace cannot show unreported model or tool calls.
- **Documentation** reads the local Orient start guide, Architecture and Operations. Jump to a section, search or choose **Arrange → Documentation + files**. The desk checks the open document every six seconds while visible. Editing documents elsewhere updates this view. The offline fallback is labeled. **Guided map**, **Workflows** and **Chronicle** keep the Dec 19 guide at Git revision 8edc2c3746, with Observatory sources captured at build time. Find the original tour under **More → Field guide**.
- **Files** opens **Live source** on the desktop. Search names, paths or purpose lines. Choose **Recent**, **Tests** or **Gateway** to narrow the list. Select a file to read it, find a line, wrap long lines or copy its text. On a narrow screen, **Browse files** returns to the list.
- **Latest edit** jumps to the changed range. The reader checks for saved changes every three seconds while visible and keeps its scroll position. An edit made only in an editor buffer is invisible until saved. **Guided map** reopens the explanations and diagrams. A newer file may not have a diagram yet. The offline page opens the guided map directly.
- **Move** a window by its title bar. Drag the lower right corner to resize. Drag a tool from the dock. The side edges snap a window to a half and the top edge maximizes it. You can use the title bar buttons instead. On small screens, tap a dock icon to switch windows. **Home** hides the open windows. **Return to workspace** restores them with their contents intact.
- **Arrange → Save this layout** records window positions and which tools to reopen in this browser. Use **Open saved layout** to recall it. **Reset positions** clears the layout. Leave the page open to keep drafts and reading positions. Closing chat disconnects it unless the draft needs to be preserved, in which case it minimizes.

## Local data

The desktop checks the local launcher during power transitions and reads the controller version and speaker list on `127.0.0.1:8765`. The self-contained file stays offline. Use Observatory.cmd for live chat. The compact client obtains a new local credential on each connection. The compact chat uses one opt-in socket, ignores history and token streams, and keeps up to 30 messages and 160 events in memory. A session change clears the current draft and trace. There is no automatic resend. Disconnect and choose **Clear trace** to discard receipts, or close the tab. The embedded controller has its own connections, data and layout. Private Collaboration messages are separate from the map.

The read-only Files routes require the desk key. Each request verifies Git's index and checks the path against the allowed source areas, file types, privacy guard and size limit of 600,000 bytes. Linked, binary and untracked files stay out. New files appear once staged. The text comes from disk and may include uncommitted edits. Source text is never written to browser storage by this reader. A lost connection or unavailable index disables live reads.

The local desk server exposes the generated page, fixed Orient routes and separate actions to open the controller and start Nova. Only the local desk can request these actions. It normally exits after ten minutes without contact. Reopen the launcher if a sleeping PC or frozen tab loses the local connection. Never publish a generated source bundle or expose the server on the network.

## What Atlas observes

Arrows group local Python imports, including imports inside functions. Special links identify selected
desktop HTTP requests and the cloud helper loaded by path. Only the first site per file pair and kind
is shown. The current Files boundary, including the Git index, controls membership. Old compatibility
shims are hidden. Atlas reparses changed files about every ten seconds. Invalid Python stays visible
while you edit. External libraries, JavaScript dependencies and arbitrary dynamic loads are outside the map.

Glow represents actual function entries in selected loaded NovaChat and Nova body modules in the worker
on Python 3.12+, plus successful desk version checks and selected local reads. It cannot observe a separate
model process, an uninstrumented caller or every function imported between polls. The call feed uses only
the immediate parent, so scheduled work may have no caller. A burst is sampled after twelve entries per
function per polling interval. Read the retained history as a sample, never a complete audit log. Unknown
versions are labeled. A known worker version mismatch offers a file link without a runtime line jump.

## Rebuild and test

From `workspace/general_tools/faces/observatory/` run `python -B build.py`. Python 3 and Git must be available. The builder checks the guide hash and source anchors before atomically replacing `Temp/Observatory.html`. Launch with `python -B desktop.py`. The downloaded guide is optional and separate from this installation.

Run the following checks from this folder. The browser checks require Playwright and Chrome. The socket test also uses websockets. These checks use invented messages, a disposable controller and local test documents. They do not start Nova.

```text
python -B build.py
node test_signals.cjs
python -B test_desk.py
python -B test_live.py
python -B test_live_files.py
python -B test_atlas.py
python -B test_atlas_browser.py
python -B ../nova_chat/tests/test_atlas_trace.py
python -B test_source_panel.py
python -B build.py --guide-only --output Temp/legacy/Observatory.html
python -B test_ui.py
```

The final two commands exercise the original guide and Atlas layout in isolation. The other browser checks exercise the new desk.
