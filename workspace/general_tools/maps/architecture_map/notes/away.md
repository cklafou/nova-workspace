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

### Private records

The Git reading copy and Gemini index omit personal records. The Drive project pass separately
refreshes eligible personal records as original bytes under `Project_Nova/Private_Backup/`, preserving
repository-relative paths. It skips local credentials, databases, archives and body runtime logs.
To run only this backup from `workspace/`, use
`py -3 -B general_tools/upkeep/nova_sync/drive.py --private-backup`. No Watcher or Git operation
is involved. A second pass should report matching files and no uploads when nothing has changed.

The host pins the destination in `%LOCALAPPDATA%/Project_Nova/private-backup.json`. With
`scope` set to `protected_records`, the publisher discovers new and changed records on every
project pass. It uses the Git privacy rules for memory, tasks, the journal, Witness records
and root logs, then filters for supported text files, images and the extensionless task board.
A missing local record leaves its Drive copy in place. Older plans with only a `paths` list
remain restricted to that list. Keep this configuration outside the repository.

Keep the entire destination private. The publisher checks ownership and sharing of the root,
each visited folder and each target file. A shared item or unknown sharing state blocks the
private pass. These checks cannot prevent later sharing of files already in Drive. Earlier copies
outside this folder can still exist.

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
