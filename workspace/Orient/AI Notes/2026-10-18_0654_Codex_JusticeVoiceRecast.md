<!-- @nova: Record Justice-only voice recasts while preserving the latest provisional Lucifer and Judgement references. -->
# Justice voice recast
**Summary:** Cole says Lucifer T and Judgement U are a bit better but still imperfect; Justice S is a squeaker. Generated two Justice-only variations V/W on the same canon greeting, aiming for fuller adult tone and lively delivery. No final voice selected.

## Did
- Added `workspace/nova_body/nova_voice/voices/auditions/2026-10-18_Justice/`: recipe with exact feedback, two WAVs plus originals, provenance, ASR/signal checks, README and listening page linking S/T/U.
- V directs a clear fuller alto with an animated grin; W directs a heartier lower-mezzo with a little texture and brisk enthusiasm. Avoided the earlier slow/velvety performance directions. These are casting intentions, not human-certified results.
- Updated lab README to record T/U as partial improvements, S as rejected and V/W as the current focused comparison. T/U were preserved rather than regenerated.

## Verified
- Final duration: V 4.16s; W 3.2s. 24 kHz mono PCM24, finite samples and peaks below full scale. Exact expected words recovered by local Whisper for both. Audition hashes match manifests and original model outputs are retained.
- Prior S/T/U file hashes are unchanged. Source words are the already verified short Justice greeting from the linked character article; not new fan-written dialogue.
- Listening page contains the shared canon script, both local WAVs and prior comparison links, with no autoplay.
- Attempted the existing pYIN pitch comparison; it failed its confidence requirement on the short S reference (fewer than 30 confident voiced frames). No supported relative-pitch measurement is available. Did not lower that threshold to manufacture a numerical result. Subjective tone, energy and maturity remain unverified by a listener.
- No runtime source changes, Nova startup, microphone/speaker use, live voice changes, model installs, paid services or personal-state edits. No pitch or speed processing; level matching only.

## Open / next
Cole compares V/W. T/U are provisional progress, not approved final voices or necessarily preferred to all historical candidates. Once a voice is selected, reference cloning and longer conversational consistency still need testing.
