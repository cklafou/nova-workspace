<!-- @nova: Record the December voice library, Watcher repair, live upload verification and remaining listening decision. -->
# Voice auditions and Watcher uploads

**Summary** — Cole has 50 new auditions, 22 previous picks and 9 distinct older drafts in the Avatar review folder. The private Drive copy matches the local library. No live voice was selected.

## Did
- Built the listening library under `workspace/nova_body/SELF/Avatar/Voice Samples/`. Open `Listen.html` locally for favorites, notes and export, or play the numbered five-minute video on Drive. Historical source sessions stay in the voice archive.
- Added the casting, transcript check, library and video builders to `workspace/general_tools/faces/voice_gateway/voice_lab/`. See its README for environments and reproduction. The archive generator now refreshes the review library. Keep the numbered December batch intact when casting a new round.
- Followed up on `2026-11-28_0032_Aituria_WatcherDriveCheck.md`. Renewed Google authorization, selected the existing private destination, repaired publication in `workspace/general_tools/upkeep/nova_sync/` and updated Orient. A hidden Watcher process is running in `--drive-only` mode. Its logs are under the local Project_Nova app data directory as `avatar-watcher.log` and `avatar-watcher.err`.

## Why
- Repeated prompt-only auditions sounded too high to Cole. The new set compares 15 Kokoro voices, 25 blends and 10 Qwen Base reference trials using the same lines. The last group still includes high readings.
- Drive previously depended on Git activity, excluded the audio and had a broken connection. Watcher now retries independently and leaves remote-only files alone. This standalone session checks the review folder every two minutes. The normal launcher also runs project publication and Git autosave. No project-wide upload or Git push was initiated here.

## Verified
- All 50 new PCM files are distinct, passed signal checks and matched the scripted words under normalized local Whisper transcription. The 50-chapter MP4 decoded successfully. Checked the player layout and favorites filter in a background browser.
- All 45 Nova Sync tests passed. Compared Drive file types and checksums for all 85 files, including drafts and the video. A repeat pass found 85 matches with zero uploads or failures.

## Open / next
- Cole still needs to judge timbre and delivery. Automated checks cannot decide those. Browser picks stay on that device until exported. No reboot task was added.
- Use the normal launcher for full operations. See Orient’s Watcher uploads section for the separate Drive modes.

## For Cole and Claude
- Start with 39, 06 and 08 for lower measured pitch. The G/H interpolation is 45 and measured high. Keep Nova’s live speech configuration unchanged until Cole chooses.
