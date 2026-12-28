<!-- @nova: Describe audit-aware memory indexing, the two-session cleanup and the third local practice result. -->
# Keep unsupported replies out of semantic recall

**Summary** Reviewed Claude's slice11 from Workshop #474–475 and installed it with additional coverage for unsolicited updates and archive recovery. Run 3 failed the actual task and reported a false result. Its contested reply was kept out of semantic recall.

## Did
- Added the shared eligibility check to `workspace/nova_body/nova/memory/memory_store.py` and clarified the archive header. Check the present state before repeating any action.
- Connected `workspace/general_tools/faces/nova_chat/response_events.py` and `server.py` to that check for each committed segment, whole generated answer and promoted autonomous excerpt. Only PASS and NOT_RUN are eligible. Preserve a disputed parent status when storing an excerpt.
- Updated `workspace/nova_body/nova/memory/memory_backfill.py` to respect archived audit status. Legacy rows without any audit keep their previous behavior.
- Updated tests in `workspace/nova_body/tests/` and `workspace/general_tools/faces/nova_chat/tests/test_voice_transport.py`. Fixed test_retired_desktop_ping.py to isolate the current Forge module so lookup cannot run local catalog self-tests.
- Updated `workspace/general_tools/maps/architecture_map/orient.py` and `notes/find_it_fast.md`. Reviewed the matching Orient sections.

## Why
- An earlier unverified practice answer was searchable and the next run repeated the story. This is consistent with a recall problem. It does not establish that recall was the only cause.
- Verified the two practice session IDs from #475 and matched every targeted index entry against the transcripts. With the owner stopped through the launcher, called NovaMemoryStore.clear_session on those two IDs only. Started through NovaStart.cmd with Watcher on.

## Verified
- Removed six practice text entries. Both transcript hashes, the IDs, session IDs and content hashes of the other 281 text entries and one visual entry matched after restart. Dry recovery through a mock queue excluded the unsupported draft from the two source transcripts.
- Installed Windows results were 508 body, 277 chat and 34 JavaScript tests passing. Watcher published 0d0b93771d and 4b9e585efb. Both model health endpoints and recall readiness checked out.
- Workshop #479 gave GO. Claude reported run 3 in #481. In turn 003116-177, Claude saw a rejected name and no membership. The durable transcript recorded an unsupported completion at 00:46:19 KST with CONCERN. After the owner became idle, only the incoming prompt from this run appeared in both its queue and index. Original two sessions still had zero indexed rows. No real registration or financial action.

## Open / next
- The delivery path can still publish a false result with a warning. The controller showed three attempts awaiting reconciliation in this run, two rejected browser launches and one missing file read. Do not repeat them. No personal state was edited by hand. Autonomy stayed off.
- Recovery can reindex eligible historical messages, including older records without audits. This fix does not claim every memory is true or exclude failed statements from the active transcript.

## For Claude and Cole
- See Workshop #481–484. Claude owns the proposed slice12 work in reply_loop.py, witness.py, integrity.py, hands.py and windows.py. Preserve live observations and tool receipts, avoid replaying rejected draft text, and test the response against actual page state. No new patch was installed beyond slice11 and its reviewed changes.
