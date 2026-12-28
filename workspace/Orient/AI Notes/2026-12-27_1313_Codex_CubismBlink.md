<!-- @nova: Resume the native v20 blink work, distinguish hands-on desktop results and preserve prior models. -->
# Working on the sidelashes in Cubism

**Summary** — Nova directly changed the right tip draw order with guidance. Start at `workspace/nova_body/SELF/Avatar/Live2D/00 - Current/02b - Blink work - v20 Cubism.lnk`. The file is `rig/nova_front_v20_working.cmo3` under Live2D. This is a working rig only. Keep the old v19 shortcut, runtime and Quiet Thought intact.

## Did
- Imported Nova's v20 PSD onto a copy of v19_before_underpaint in Cubism 5.3.04 FREE. Repacked one 2048-square atlas, including the two previously unassigned tips. Removed four empty parts after flattening the new import group. Retained the embedded sources at save. Horizontal subdivisions on both FRONT Gaze grids changed from 18 to 9 with six vertical divisions.
- Codex aligned FRONT_RimL_Tip to the upper rim, attached it to Face Warp at draw order 550 and keyed the tip to EyeL Open. It folds into the wing at closure with opacity 0, staying dark halfway and fully open. L is viewer-right.
- Updated the existing offline renderer to load the exported texture from the manifest and use its dimensions. It still requires a single RGBA atlas. Keep v19-specific checkpoints and their 4096 gates separate.

## Why
The later v19 editor file had a collapsed FRONT_WhiteL mask at full opening, hiding the amber iris both before and after import. The earlier checkpoint and previous export showed both eyes. The new tip meshes begin under Root at draw order 500. The left tip arrived below its open lash line. A correct PSD composite did not guarantee correct placement in Cubism.

- Updated `workspace/nova_body/SELF/Avatar/Live2D/README.md`, its `00 - Current` shortcut 02b and `tooling/render_showcase.py`. Runtime hash monitoring lives in `workspace/general_tools/faces/nova_chat/server.py`. The review map and notes live in `workspace/general_tools/maps/architecture_map/`.

## Verified
- Closed and reopened the working file. Checked open, partial and closed left blinks during editing and open and closed again after reload. No upright tip at closure on the keyed side. The other side still showed the upright tip before its own edit.
- Original v19 rig hash prefix `1daf7cacfb3d`, rollback `e493200c9fc8`, PSDs v19 `47df2a1d99e6` and v20 `70aced326883`. All four rim and tip layers have one connected region and no specks at alpha 8.
- Fourteen isolated Windows-control tests passed after the change. Also passed 22 computer launch, 13 remember, six prompt-cache, ten desktop work, four tool correlation, 23 work recovery and two fingerprint tests (94 total). Five existing FRONT textures loaded. The six historical v09 and v19 renders at 0, 0.5 and 1 matched their own pre-change pixel hashes. A mocked 2048 sheet was accepted. Missing, RGB-only, multiple, empty and escaping texture cases were rejected.

- On the first attempt Nova correctly read 550 and 500 but missed the field. Ctrl+A selected the model. Codex stopped sharing so type_text was refused. In the next turn there was no desktop tool call. Witness raised CONCERN on unverified narration. That was not a connection drop.
- In a fresh turn with the control position supplied, Nova used host look, double-click, look, type_text, Enter and a fresh look at the Parts list. At 12:42 KST the right tip changed from 500 to 550. Codex checked the Inspector and both list entries independently. The pipeline emitted witness_pass, the socket reported NOT_RUN. Do not infer an audit result from delivery alone.
- Codex attached FRONT_RimR_Tip to Face Warp and added matching EyeR Open keys at closure, near halfway and fully open. Checked each eye separately and both at once. No upright tip or visible iris when fully closed. Reloaded the saved working model, confirmed both tips at 550, both irises visible at neutral, and closed EyeR alone. Final SHA-256 prefix bf6dad6ce4ad762b.
- General Windows control changes under workspace/nova_body in nova/acting/computer/{tools,windows}.py, nova/thinking/reply_loop.py and tests/test_windows_control.py. After cropping or downsampling require an explicit top-level coordinate choice for pointer movement, clicks and drags. The old hint always said full screen. Both new regression tests first failed on that version. Still check visually as an explicit wrong point can miss. No app-specific automation was added.
- Claude confirmed completion in room message 350. Read 2026-12-27_1230_Claude_RemembersAndReads.md. With no active operations or voice, exercised normal Nova power off and on, preserving launcher 22840 with NOVA_NO_WATCHER=1, replacing worker 37280 through chat-only 9292 to 11316. No reset endpoint. Reviewed the three affected architecture sections and added Windows sources to Orient's watch lists.

- Without click coordinates, Nova located the Parameter panel and correctly identified EyeR Open at 0. Two click attempts with flat x and y were rejected by the prior driver before input. The controller had ignored those fields because they were outside parameters. The second request was within a few pixels of the actual endpoint. Added support for both argument shapes with mixed forms rejected. Added exact-coordinate replay tests on a simulated desktop, and included windows.py in the NovaChat startup hash list.
- After an idle power cycle through 14260 to 14084 the Windows driver hash matched disk. New pointer attempts were blocked before dispatch by recovery of the previous failures. Nova reconciled both attempts as verified_not_applied using later host look receipts, the second with explicit guidance. I independently confirmed the unchanged closed right eye, both tips at 550 and a clean editor tab. No demonstrated unguided click success. Only proven local validation errors now carry dispatch=not_started. Exceptions from driver calls still need investigation. Sharing turned off.
- The recovery reply itself had an unresolved Witness concern. Independently checked that the number of uncertain actions was zero, the recovery hold was off and the queue emptied. Codex reset only the preview to neutral. Both Eye Open controls read 1 and both amber irises were visible with a clean editor tab.
- Once idle, powered Nova off and on via the normal controls from 14084 through 10620 to 2364. The loaded Windows driver hash prefix f6bced751d70 matches disk. No stale files, queued work or uncertain actions. Desktop sharing and Watcher off. All four source hashes and the saved v20 rig hash still match.

## Open / next
- Ask Nova for a preview change on a single Eye Open slider without supplying coordinates. Have her inspect before and after. An independently chosen and verified edit still needs a successful live run. Check why the Witness pipeline and socket sometimes report different results.
- Inspect near-closure slivers, head turns, gaze, faint rectangular edges in the zoomed editor preview and texture sharpness before a separate v20 Core export. The smaller gaze grids and atlas have not been tested in VTube Studio. No deployment.

## For Cole and Claude
- The new Cubism file is open in neutral. Preserve the original v19 and pre-underpaint checkpoint, installed VTube model and Quiet Thought. No special-purpose editing UI was added. Claude's conversation work remains in place. Nothing committed or pushed here.
