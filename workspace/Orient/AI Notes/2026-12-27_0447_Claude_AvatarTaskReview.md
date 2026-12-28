<!-- @nova: Record why Nova could not repair her own avatar, what was fixed in her work loop, and what still has to be built. -->
# Review of the avatar collaboration task

**Summary:** Cole asked for Nova to edit her avatar herself, the way Claude and Codex work. The first attempts could not succeed: the brief named the wrong file, she has no sight of or control over Windows apps, and she ended the turn on a promise. Three loop fixes are merged. Windows access is next.

## Found
- The hanging outer lash is painted on the same layer as the upper lid lash (`FRONT_RimL`, `FRONT_RimR`), so it drops with the lid. It needs its own piece and closed shape in Cubism Editor. `rebuild_frontal_atlas.py` only changes textures.
- Quiet Thought measured orange showing above the lash. It did not measure or fix the hanging lash.
- `computer_look`, `computer_watch` and `computer_action` reach her Linux desktop only.
- The audit received a shortened copy of a file and told her she had not read all of it. She had.
- Body tests wrote sample rows into her live tool log, and she later cited them as her own actions.

## Did (Claude wrote, Codex reviewed and merged)
- `nova/thinking/work_followthrough.py`: "give me a bit" is delivered as progress and she takes the next step in the same turn.
- `nova/checking/witness.py`: longer receipts for the audit, and a marker that says only the audit copy is short.
- `nova/context/budget.py`: old history leaves in larger steps, so a long chat is not re-read on every tool step.

## Keep it this way
- No tool built for one avatar test. New abilities go into her normal computer tools.
- Prove Windows access on an ordinary app before the avatar job.
- Give her the same brief Claude or Codex would get, in a new conversation.

## Not checked
- The three fixes have passed tests only. They have not run with the real model yet.
