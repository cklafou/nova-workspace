<!-- @nova: Record the matched before-after avatar comparison shown inline to Cole. -->
# Avatar comparison
**Summary:** Added an inline comparison of actual Live2D before/after renders and existing Blender portrait/body renders. Presentation only; no model, source-art, or runtime changes.
## Did
- Saved nova-before-after.html in the thread's authorized .codex/visualizations/2026/09/20/01a0bc93-e290-7b10-aec0-24e6027be47a folder.
- Matched scale and pose; side-by-side, wipe slider, eyes/neck/waist crops, optional layered source. Live2D after texture read from the installed separately named study; its MOC bytes match the existing v19 MOC.
## Verified
- Headless browser interaction checks and desktop/mobile layout. No JavaScript errors or mobile horizontal overflow.
- An initial comparison-render bug released the prior ctypes Cubism allocation while retaining its drawable pointers. Fixed by keeping the original allocation, verifying the installed MOC is identical, and changing only the texture for comparison.
- Viewed final browser screenshots: eyes present in both views; the neckline fragment differs as expected. Original inputs untouched.
## Open
Comparison is offline evidence, not live VTube Studio tracking certification. Existing blink/lash limitations remain.
