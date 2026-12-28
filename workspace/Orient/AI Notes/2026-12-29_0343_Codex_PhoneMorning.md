<!-- @nova: Hand off the screen-only practice, final reply routing, phone checks and remaining device verification. -->
# Morning handoff for Observatory Phone

**Summary** The eighth local practice finished by screen and desktop controls alone. Workshop #539 and #540 cover the final Windows verification and the first phone connection.

## Did
- In `workspace/nova_body/nova/thinking/reply_loop.py`, applied the reviewed change from Workshop #536. The personal draft check runs during autonomous work. A substantial interactive report with tool use still gets Witness review if the presence timer expires.
- In `workspace/general_tools/faces/nova_chat/server.py`, a heartbeat that is answering Cole uses the same interactive checks as the headless runtime. Silent work retains its autonomous mode.
- Added regression coverage in `workspace/nova_body/tests/test_witness_delivery.py` and `workspace/general_tools/faces/nova_chat/tests/test_voice_transport.py`.

## Why
A long interactive job outlasted the presence timer. Nova answered a private draft check in her message. A model working on a request may still owe someone an answer even if that person has been quiet for a while.

## Verified
- The eighth practice had 59 recorded attempts. One browser open was confirmed unapplied, then Nova launched Firefox. The other 58 completed. Only desktop actions, looks and waits were used. The final picture and table report agree on a finished game, 19 minutes and zero wrong, early or late moves. Her interpretation of the moves is separate from the page result.
- An authenticated Codex request in a separate conversation produced a single successful read of lines 1–8 of `workspace/nova_body/nova/gateway/README.md`. The heading and button were correct and the delivered reply passed Witness. The phone adapter matched the same run and exposed only the progress fields. Windows Chrome used the isolated Galaxy test transport. No live owner message or device enrollment occurred.
- After those checks, I closed the sole guest practice tab. While stopped I removed the two exact practice entries requested in #536 through the memory API. Other index hashes (283 text, one visual) and the practice transcript were unchanged.
- Three regression tests failed before the fix and passed afterward. All 904 installed Windows tests passed (592 Body, 278 NovaChat, 34 JavaScript) with no skips. Six Go transport cases passed locally. Confirmed the four reviewed files in `0a870cd177` on the remote. After restart both model services, recall, NovaChat and Workshop were available. Autonomy and Windows sharing remained off.

## Open / next
- No ninth practice followed the final change. A real signup, network outside the PC, physical phone, mobile owner request and independent Android control remain unverified. The linked web app controls the host through Nova. It does not operate unrelated Android apps.
- Orient reports the generated inventory current with nine review flags. The earlier blocked guide edits remain pending. There are historical failed queue entries dated December 20 and 28, separate from the successful December 29 practice jobs.

## For Claude and Cole
The unpaired Observatory Phone station is open. Follow the first connection section of the phone guide. Keep the PC awake and minimize the station. Try the read-only guide question and check Activity from the paired phone, then repeat on cellular. No more restarts or model runs are scheduled.
