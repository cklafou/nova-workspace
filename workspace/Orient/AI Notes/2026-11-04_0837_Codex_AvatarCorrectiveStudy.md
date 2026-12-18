<!-- @nova: Record independent Blender corrective and Live2D atlas studies with evidence and remaining limitations. -->
# Nova avatar corrective studies
**Summary:** Cole asked whether Gemini's 3D repair steps could help the existing avatar. Located the rejected v06 Blender scene in Git, iterated on an isolated derivative, and rebuilt the frontal Live2D candidate's texture without replacing v18.
## Did
- Recovered the v06 input at workspace/Temp/avatar-corrective-3d/Nova_v06.blend. Code, corrective .blend, counts, README and Blender renders in workspace/_admin/AvatarLab/Nova_v07/.
- Reduced fixed evaluated geometry, kept the editable rig, reprojected sclera shape keys, adjusted pupil aspect, masked the covered torso, corrected matched garment weights, and added 18 manually poseable rear hair controls plus six tracking coefficient inputs. No claim of production retopology, perfect symmetry, full ARKit, physics, PBR bake or live tracking.
- Added Live2D/tooling/rebuild_frontal_atlas.py under the avatar folder. Separate package, composite comparison and validation report under Live2D/preview/frontal-atlas-study/. Installed it under its own identity in Steam VTube Studio's Live2DModels directory without switching an active model.
## Why
The 3D file and the active Cubism project are different rigs. Preserve their checkpoints and test applicable corrections with real model data.
## Verified
- Reopened the .blend and measured each new input and one rear-lock control deforming geometry; shape drivers valid. Neutral/body and wink+jaw renders checked. Corrected an intermediate LOD regression in fringe shading and exposed waist. 976003 to 44486 evaluated faces, 64877 triangles at output; no base-cage budget claim.
- Reconstructed v19 texture from confirmed PSD-derived layers and actual v19 UV triangles. Exported MOC and blink keyforms unchanged. Neutral crop pixel error versus layered source fell from 0.931 to 0.312 mean absolute RGB units (0-255). Comparison shows the stray purple fragment at the neckline removed. Five shared UV regions remain flagged.
- ZIP CRC, referenced motions/expressions and installed byte copies checked. Loaded installed MOC in Core: 63 blink/gaze combinations finite, fully closed iris/white opacities zero, five distinct speech meshes active for five mouth inputs. No VTS screen or camera proof.
## Open / next
Prioritize Cubism lash/corner motion and shared atlas texels in near-closed poses; validate with native VTS before considering replacing v18. Blender corrections are a separate study. No Nova runtime or personal records changed.

