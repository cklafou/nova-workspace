<!-- @nova: Record the canon-dialogue voice audition round and the limits of its verification. -->
# Canon voice excerpts
**Summary:** Cole rejected P/Q/R as too sultry, bored and low energy and explicitly requested actual canon dialogue. Generated three new short takes S/T/U from sourced game excerpts with lively, scene-specific performance directions. No live voice chosen.

## Did
- Added `workspace/nova_body/nova_voice/voices/auditions/2026-10-17_HelltakerCanon/`: recipe with exact user feedback and dialogue source URLs/contexts, three WAVs and originals, metadata, ASR/signal checks, README and listening page.
- Checked Justice and Judgement against their quoted dialogue in the Helltaker Wiki and the game transcript in a community PuzzleScript adaptation. Lucifer's excerpt is the Chapter VIII success response in that adaptation. These are community transcriptions of game dialogue, not official voice recordings. Short excerpts total 25 spoken words.
- Removed the preceding slow/velvet/quiet vocal directions. Justice reacts with open enthusiasm, Lucifer gives an amused concession, and Judgement projects a forceful command. Adult feminine vocal support remains an intention, not certified performance quality.
- `generate_auditions.py` now supports recipe `min_audio_seconds` for short excerpts (1 second here; default stays 5, ceiling 65) and records it and `script_description` in provenance. `package_auditions.py` uses that description so canon lines are not described as original fan-written scenes. Existing scripts and earlier audio remain available.
- Updated lab README with the explicit P/Q/R rejection and canon-round recipe options.

## Verified
- Final audio: S Justice 3.44s; T Lucifer 2.32s; U Judgement 4.32s. 24 kHz mono PCM24; originals retained, manifest hashes checked, finite output and peaks below full scale.
- Whisper recovered every expected word for each final clip. Actual generation and checks exercised short duration validation and per-character scripts. Modified Python files parsed successfully.
- Listening page contains the correct scripts, resolves local WAVs, does not call them original scenes and has no autoplay. No human listening claimed. No numeric pitch ranking used for this round: Cole's latest criticism is acting and energy, which a pitch median cannot certify.
- No Nova startup, live configuration, personal records, microphone/speaker activation, paid provider, new model or dependency changes. No pitch or speed effects; level matching only.

## Open / next
Cole must judge these new interpretations. Local TTS has repeatedly missed the intended performance; transcription success must not be represented as quality success. Reference cloning/live latency remain deferred. Earlier rejections are recorded in lab history and should guide future work.
