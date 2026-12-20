<!-- @nova: Record the real Windows cold-start failure, fixes, live conversation and teardown. -->
# Observatory live test
**Summary** - The Windows desktop launcher now offers Start NovaChat when the chat port is closed. Full NovaChat, the compact chat and Atlas were tested with two real user turns and a model restart.

## Did
- Updated workspace/general_tools/faces/observatory/desktop.py to give a refused Windows connection time to finish, read the current speaker choices and detect launcher power transitions while the chat worker restarts.
- Updated desk.js, desk.css and panels.js in that folder. The local composer displays Send as and the reply state. The selected speaker travels with each message. The window can select a different sender without changing Full NovaChat's active speaker.
- Updated README.md, test_live.py and test_desk.py in the same folder. Added checks for real closed and unresponsive loopback ports, power transitions, explicit author and reply progress.

## Why
A Windows refusal took about 2.03 seconds. The previous 1.4-second timeout hid Start NovaChat as if a different service owned the port. During power-up the temporary worker outage also resembled a stopped controller. In the original composer the sender was implicit and the user had no progress indicator after acknowledgement.

## Verified
- On 2026-12-20 opened workspace/Observatory.cmd in Chrome, started the actual chat-only controller and used Conversation power for Nova. The local model, Witness and controller reached ready. Watcher was excluded for these test launches to avoid autosave and publication.
- Registered the missing Codex speaker using Full NovaChat. Sent two messages in a fresh, labeled test session. Both chat views displayed each reply once. The two Live traces each showed message received, reply started, a PASS receipt, a delivered segment and final delivery. Observed elapsed times were 76 and 66 seconds. The displayed result is evidence of the receipt, not an independent quality assessment.
- Verified paused map, catch-up, captured replay, draft preservation, paired documentation and source search. The second turn used Send as Codex with Cole active in the full controller. Checked the reply indicator, restart persistence, default speaker after reconnect and clean shutdown. Ports 8765, 8767, 8799, 8080 and 8081 were idle afterwards.
- Passed test_signals.cjs, test_live.py, test_desk.py and the isolated guide checks at 1360, 1040, 390 and 320 pixels.

## Open / next
Cold replies took over a minute on this run. Check provider and audit timings separately before attributing delay to the interface. The independent controller may still open its usual companion window. No voice or avatar testing and no Drive sync.

## For Claude and Codex
Use the normal speaker controls. Leave the Codex speaker and labeled test session available. The runtime updated its own logs and manifest during startup. Keep those and unrelated workspace edits outside the code commit. Do not publish the generated source bundle.
