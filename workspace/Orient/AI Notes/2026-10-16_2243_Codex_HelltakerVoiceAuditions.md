<!-- @nova: Record the three Helltaker-inspired original voice auditions and their verification limits. -->
# Helltaker voice auditions
**Summary:** Cole rejected round-three J/K/L as much worse than G/H, then redirected the new audition to imagined voices for Justice, Lucifer and Judgement based on their looks. Generated one original voice per character, M/N/O. No live voice selected.

## Did
- Added `workspace/nova_body/nova_voice/voices/auditions/2026-10-16_Helltaker/`: recipe with exact feedback and visual-source URLs; three WAVs plus originals; provenance, local ASR checks, README and listening page.
- Visually inspected the original character art in a background browser. Justice: casual tomboy confidence; Lucifer: polished authority with a lightly refined English accent; Judgement: projected feminine power and theatrical energy. These are casting interpretations, not canonical or actor voices. Used the existing VoiceDesign model and shared new script, without any reference voice audio.
- Updated `workspace/general_tools/voice_gateway/voice_lab/README.md` with rejection of J/K/L and the new direction.
- Before the redirection, downloaded `Qwen/Qwen3-TTS-12Hz-1.7B-Base`, revision `fd4b254389122332181a7c3db7f27e918eec64e3`, to `workspace/models/Qwen3-TTS-1.7B-Base/`. Its `NOVA_USAGE.md` explains that planned G/H reference cloning was deferred; Base was not loaded or connected to live speech.

## Verified
- Generation completed locally on RTX 3090: Justice 12.80s (20.3s synthesis); Lucifer 11.76s (17.9s); Judgement 13.60s (20.7s). Generation excludes model load and is not live conversation latency.
- 24 kHz mono PCM24 files; finite signals, peaks below full scale. Output hashes match provenance; originals retained. No pitch or speed changes, only level matching.
- Local Whisper matched all scripted words for N and O. M includes an additional recognized filler "So" (0.9867 word similarity). Raw checks retained, no exact-fidelity claim for M.
- All three local audio links resolve on the standalone page; no autoplay. No browser playback or human listening claimed. These checks do not prove good timbre, emotion or natural enunciation.
- No Nova startup, microphone/speaker activation, paid provider usage, live-voice settings or personal records modified. Earlier auditions preserved.

## Open / next
Cole judges these three interpretations. Preferred character and specific voice qualities will guide the next refinement. Actual voice identity consistency through reference cloning and live speech latency remain separate, unverified work. The deferred G/H cloning experiment did not produce clips.

## For Claude / Cole
See `recipe.json` for exact directions and `Listen.html` for playback. Do not infer that downloading Base activated it or that automated transcription certifies subjective voice quality.
