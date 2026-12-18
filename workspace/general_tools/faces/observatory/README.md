<!-- @nova: Launch, rebuild and validate Observatory without changing NovaChat or Nova's records. -->
# Observatory

Open `workspace/Observatory.cmd` on Windows. It prepares a standalone HTML file from the checked local Git source and opens it in your browser. The generated copy stays in this directory's ignored Temp folder. The original NovaChat and orientation guide remain available. The downloadable private edition also includes the guide's verified Drive links and Studio.

## Start exploring

- Use **Play the interruption** to compare three versions of a mid-reply correction. Replay shows a simulation until you select a captured session. Use the arrow keys to step or drag the slider. Reduced motion starts with playback paused.
- In **Atlas → Explore**, pick a component, open a file and inspect the source. The reference inventory and line numbers use the December 19 snapshot at 8edc2c3746. The Observatory files are added at build time. This is a point-in-time view.
- In **Atlas → Live**, start Nova normally first, then select **Connect to NovaChat**. Only connect on your own PC. The local server uses port 8765 and may require browser permission to reach the local network. NovaChat's active speaker and current conversation apply. Existing tabs keep working. Sending a message affects the real conversation.
- Atlas ignores earlier conversation history and token streams. It displays new conversation messages and keeps up to 160 receipts and 30 messages in this tab. Messages and receipts stay out of browser storage. The inspector reads the source snapshot. The server does not report execution line numbers.
- **Pause map** freezes the selection while chat continues. **Catch up** returns to the newest event. **Replay session** takes a snapshot without submitting anything. The connection menu lets you disconnect and clear. Changing sessions clears the trace and draft. There is no automatic reconnection, backfill or retry.
- The current integration handles chat input, waiting, steering, applied revisions, segment verdicts and delivery. Other subsystems are educational paths. A Witness result comes from a delivery receipt. The UI cannot infer earlier attempts or unreported calls. A connection indicates the chat handshake succeeded. Model readiness is separate.
- The Workshop is the existing brief editor. NovaChat still owns private agent collaboration, services and docked layouts. No private room data flows into Atlas.

## Rebuild and test

From this folder, `python -B build.py` uses Python 3 and Git. Source is assembled from the reviewed guide, exact Git blobs and these files. If the guide changes, verify the new inventory and anchors before updating the pinned hashes. Keep source-bearing output local. The separate private package uses the already reviewed personal edition as input. Never commit a generated source bundle.

Run `node test_signals.cjs`, `python -B test_ui.py -1360 -390` and `python -B test_live.py`. The browser checks need Playwright and Chrome. The live check also needs websockets and uses a disposable loopback socket, real ResponseEvents and synthetic messages. It never starts the body. The normal launcher needs no test dependencies.
