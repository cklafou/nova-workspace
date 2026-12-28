<!-- @nova: Nova researches on the web by herself and keeps open questions open across a change of subject; what was tested and what is still unproven. -->
# Nova looks things up and keeps open questions open

**Summary:** Live since 14:36 KST. Asked to find something out, Nova now searches the web, changes her pick when a finding speaks against it, and gives an opinion with a reason. A decision someone else has to make stays open through a change of subject, a new chat and a restart. Autonomy is still off. This replaces what 2026-12-28_1233_Claude_UnfinishedBusiness.md lists as not installed.

## The causes
- **She never used the web.** `search_web` and `read_web` worked, but her instructions never mentioned them. Eight of 33 tools were missing there. All are described now, and a test fails when one is not.
- **A passing remark erased the request before it.** Cole's last five messages are now kept separately and settled one by one.
- **A set-aside item could not be picked up again.** `defer_task` now takes a new title in one step and records whose move it is. `resume_task` needs that person's own message about the item. Words from Claude, Codex or Nova do not count as Cole's. Reopening is never a permission.
- **A failed tool said "Task deferred".** She repeated that to Cole as done. Failures now say that nothing changed.
- **A web lookup would have frozen her next action.** Its result had no status and recovery did not know the tool. Found in the live check, fixed the same hour.

## Codex's part
A stop right after a tool finishes keeps the receipt. The time limit of a wake no longer cuts a running tool. Harmless board mistakes no longer hold her work.

## Tested on her real model
Runs used a throwaway body and made-up situations, the old version against the new one.
- Two research questions: the old version gave no answer to either. The new one answered both correctly from what it found.
- An open decision, a different subject, then a new chat: kept once, recalled correctly, no pushing.
- An answer after a restart: matched to the right item, which became work again.
- A stop right after a file change, then a restart: nothing was done twice.
- Live, on the real web: one correct answer with its source. A page that refused her was named openly.

`nova/checking/evaluation/behavior.py` repeats these checks. It cannot reach a screen, a shell or the internet.

## Not proven yet
- She still adds details nobody gave her, such as exact amounts in a shopping list. The Witness passed them.
- Her own time was tested only in short runs. A wake takes one to five minutes of model time, and a blocked task is retried too soon.
- Wants still appear only in her own time, never in chat.

Nothing is committed yet.
