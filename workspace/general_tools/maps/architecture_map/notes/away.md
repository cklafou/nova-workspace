<!-- @nova: Explain the remote reading copy and its exclusions. -->
_Last updated: 2026-10-06 03:19:21_
---
doc: OPERATIONS.md
order: 40
---
<!-- @nova: Orient note: how Cole reads and writes Nova from a PC that only reaches Google Drive, published in OPERATIONS.md. -->
## Working away from this PC

Google Drive for Desktop must sync `Project_Nova/Nova_Drive/` only, never the repository: it cannot
skip subfolders, so syncing the repository uploaded `.git`, large model weights and token files, and
its temp folder stopped autosave (lesson 7 above).

- `Nova_Drive/read/` holds the text files of the last commit under `workspace/`, plus `AGENTS.md`:
  code, docs, Orient, configs and notes. Git already leaves out secrets, weights and logs; the copy
  also skips binaries, `node_modules`, `.venv`, `venv`, files over 5 MB and
  `workspace/Temp/collaboration` (even if a dependency or transport artifact were accidentally tracked). The private Collaboration room is not
  part of this remote reading copy. The watcher refreshes it after every
  autosave (`general_tools/upkeep/nova_sync/drive_copy.py`). It is a copy, so edits made there are
  overwritten.
- `Nova_Drive/inbox/` is where Cole puts anything he writes away from this PC. Nothing modifies or
  deletes it automatically; agents read it when he mentions it.

`Nova_Drive/` is ignored by git and by the watcher, and Orient does not index it.

Personal records excluded from Git no longer refresh through either the committed reading copy
or the Git-filtered project publisher. Previously uploaded items can remain in Drive. Verify the
local backup before relying on any remote copy.

### Watcher uploads

Watcher also publishes directly through Google's API. This works independently of Drive for Desktop.
Commands below run from `workspace/general_tools/upkeep/nova_sync/`.

- `python drive.py --reauthorize` renews access in your browser. A failed login preserves the existing authorization.
- On first use, run `python watcher.py --drive-only --drive-root FOLDER_ID --once` with the ID of your private
  Project_Nova folder. After validating write access, Watcher remembers the destination in
  `%LOCALAPPDATA%/Project_Nova/drive-root.json`. Check the folder's sharing settings yourself.
- `python watcher.py --drive-only` checks the Avatar voice gallery every two minutes. Cole's selection
  is **H — Easy Mischief**, at `workspace/nova_body/SELF/Avatar/Voice Samples/Earlier/Top contenders/H_EasyMischief.wav`.
  Play the WAV directly in Drive or download the gallery with its folder structure intact and open `Listen.html`.
- The publisher uploads WAVs under the gallery's `New/` and `Earlier/` directories. It also accepts the
  root listening page, README, and named casting manifests and reels when present. Earlier rounds are
  archived under `workspace/_admin/Trash/VoiceAuditions_2026-12-13/`. Watcher skips Trash. To keep the
  active gallery clean, restore any past audition to a separate working folder.
- `python watcher.py --drive-project` also publishes eligible working files, including pending changes,
  and refreshes the Gemini index after successful publication. Most new text files become Google Docs.
  Git exclusions and path filters omit local settings, known credential files, models, temporary work,
  private collaboration transport and the rest of Avatar. Keep sensitive material out of publishable files.
- Both Drive modes leave Git untouched. Add `--once` for one pass with a success or failure exit code.
  Normal Watcher also autosaves and pushes Git changes. Its separate project publisher checks every ten
  minutes and retries failures after two minutes. Concurrent passes on this PC take turns.

The publisher updates matching paths in place and checks uploaded file bytes against Drive's MD5.
For native Docs it records the local source digest instead. Edit the local originals. Duplicate remote names
need manual resolution. Local deletion and renaming leave old remote files alone, even with `--full`.
