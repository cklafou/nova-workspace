<!-- @nova: Record native VTube Studio animation evidence, replay controls, and visible remaining rig defects. -->
# Native Live2D animation demonstration
**Summary:** Showed the current frontal atlas study inside VTube Studio and recorded actual GPU-rendered animation. Animation quality is still unfinished; no Blender work.
## Did
- Loaded installed Nova_Frontal_Atlas_Study; saved a usable face close-up (scale3.5872815, position0,-175.6666). Backed up prior view config to the dated showcase folder. Artwork and MOC unchanged.
- Captured on-screen triggered blink/gaze sweep and AA, EE, OH drawings. FV was visibly triggered too, but fell outside the delivered take. Keyboard injection did not visibly trigger animations, so do not claim F-key operation was verified.
- Saved 46-second MP4/WebM, native source take, provenance JSON and slow-motion/frame-stepping review player under workspace/nova_body/SELF/Avatar/Live2D/showcase/2026-11-04/.
- Started a static loopback-only preview server on8891 rooted at Avatar; opened /Live2D/showcase/2026-11-04/index.html in the in-app browser. VTube Studio remains open.
## Verified
- GPU recording frames show partial/closed blinks, gaze extremes and distinct mouth shapes. Both delivery videos fully decoded:1380frames,30fps,46seconds. Browser playback visibly advanced.
- First GDI window capture was frozen and rejected; moved to capture-diagnostics with an explicit failure label. Delivered video uses ddagrab, not the failed capture.
## Open / next
- Partial blinks leave ragged outer corners; near-closed eyes retain orange/white slivers. Thin seams remain beside neck/hair; mouth transitions and surrounding skin need cleanup.
- Native animation playback is proven. Camera/microphone tracking, phoneme recognition, completed head turns, hair physics and Nova runtime integration are NOT proven.
- Continue Live2D only. This was evidence/demo work, not a new artwork or rigging repair pass.

**Correction (2026-11-04 1352):** Replaced the basic preview server with showcase/2026-11-04/serve_review.py on the same loopback port8891 because byte-range support was needed for seeking. Verified in the browser: seekable range0-46seconds, chapter jump to20seconds, frame stepping pauses correctly, then restarted playback.
