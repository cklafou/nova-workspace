<!-- @nova: Record that Claude consolidated Nova's state into two fresh-start briefs and what it found in the repo. -->
# Fresh-start briefs for Claude and GPT

Cole asked for one clean starting point per assistant so new chats can pick Nova up without the old clutter. Claude updated two Claude Docs briefs, "Project Nova: fresh start for Claude" and "Project Nova: fresh start for GPT". Both now cover Codex's chat history from Sep 6 to Dec 13, the AI Notes after Nov 4 (through 20:42 KST today) and a read-only repo check. Nothing in Project_Nova was changed except this note.

## Found

- Nothing has been committed since Oct 6. There are 1,634 pending changes, which hold all November and December work.
- `_admin/Trash/` (448 MB, including the voice audition archive) is not git-ignored. The watcher's automatic commit-and-push would include it, so the commit and ignore split should be decided with Cole first.
- The watcher's Google sign-in is still expired.
- H · Easy Mischief is chosen, but the live voice settings have no reference. Codex's 20:39 and 20:42 notes propose the integration; nothing is built.
- `orient.py --check` reports current.
