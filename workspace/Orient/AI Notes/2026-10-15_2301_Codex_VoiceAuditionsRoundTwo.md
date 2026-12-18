<!-- @nova: Record the second Nova voice audition round, Cole's C/D feedback and completed audio checks. -->
# Nova voice auditions - round two
**Summary:** Created four new original candidates E-H following Cole's feedback on A-D. He prefers a midpoint between C's playful character and D's enunciation: lower than C, more expressive than D. No live voice was selected or installed.

## Did
- Preserved the original October 7 A-D recordings unchanged (hash-verified).
- Added `workspace/nova_body/nova_voice/voices/auditions/2026-10-15/`: exact feedback and prompts in recipe.json, E-H WAVs and originals, provenance/checks, README and Listen.html. Same passage as round one.
- Generalized the existing lab generator to accept a recipe, the checker to accept new IDs, and the page packager to read the round date/IDs/brief. Updated its README. Added measure_pitch.py for optional acoustic comparison.
- Reused the existing pinned local model and environment. No downloads, paid services, Nova startup, microphone capture, speaker playback or personal-state edits.

## Why
Correct words do not prove natural diction or expression. The first round's perfect ASR transcripts did not contradict Cole's perceptual complaints. Directions now focus on mature lower-register female speech, connected natural articulation and meaning-driven inflection. No character/actor imitation was requested or generated from reference recordings.

## Verified
- Four final local 24 kHz, 24-bit mono WAVs: E Balance 16.40s; F LowSpark 14.96s; G WarmAuthority 14.88s; H EasyMischief 13.52s.
- Actual generation completed on RTX 3090. Each final take took roughly 22-28s to synthesize in this run; this is offline casting evidence, not live conversation certification.
- All final clips match their file hashes, contain finite non-clipped samples and reproduce all scripted words in local Whisper ASR after case/punctuation normalization.
- Approximate confident voiced-frame pYIN medians: old C 278.4 Hz; old D 212.2 Hz; E 193.5; F 189.0; G 219.7; H 232.7. All final takes are lower than C by this diagnostic; G/H are between C and D, E/F explore a deeper option. Pitch measurements cannot certify perceived monotony, natural enunciation, gender, timbre or preference.
- Initial F/G stayed almost as high as C and were replaced with lower-register retakes. First-pass audio and provenance are retained under the round's ignored Temp/first_pass_FG/. Final recipe and manifest match the retakes.
- Listening-page sources/IDs/date and absence of autoplay checked. Original C/D links included. No rendered browser interaction or human listening claimed.

## Open / next
Cole listens and chooses/refines. Avoid claiming that ASR or pitch metrics settle voice quality. Live gateway integration, voice-reference consistency and conversational latency remain separate work after selection. The original October 7 round remains available.
