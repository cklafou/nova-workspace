<!-- @nova: Record the recast Helltaker auditions, character-specific script support and objective screening limits. -->
# Helltaker character scenes
**Summary:** Cole rejected all October 16 character auditions (0/10), with Justice and Judgement sounding like Tristana. Generated P/Q/R with original character-specific scenes and lower-register female directions; none selected as the live voice.

## Did
- Added `workspace/nova_body/nova_voice/voices/auditions/2026-10-17_Helltaker/`: recipe/feedback, final WAVs plus originals, manifest, ASR and pitch diagnostics, README and listening page. These are original character lines, not game quotations or canonical voices.
- Extended `workspace/general_tools/voice_gateway/voice_lab/generate_auditions.py` to use optional per-voice text, validate nonempty speech, and record the exact script and script mode.
- Updated `check_auditions.py` to compare against each voice's actual text and retain expected text. Updated `package_auditions.py` to show separate scripts and stop claiming shared wording when different lines are used. Existing shared-script recipes retain their fallback.
- Updated lab README with the explicit rejection of M/N/O, this round and per-voice recipe support. Preserved earlier auditions. Two unsuccessful P/R screening rounds and their provenance are under this round's ignored Temp folder.

## Why
The prior generic passage did not test character acting well. The new scenes give Justice casual reassurance, Lucifer terms of entry, and Judgement a stern challenge. Lower-register directions address Cole's specific high/chirpy complaint. VoiceDesign responded inconsistently; later P/R recasts used the successful low-register wording/seed pattern from Q. Same seeds do not establish speaker identity.

## Verified
- Final 24 kHz mono PCM24: P Justice 13.76s; Q Lucifer 14.96s; R Judgement 12.64s. All final hashes match provenance and recipe settings, expected scripts align across recipe/manifest/checker, signals finite, peaks below full scale, originals retained.
- Local Whisper recovered every scripted word in all final takes. Actual generation on the RTX 3090 exercised per-character text; old shared-script packaging was additionally checked in memory without altering old files. Modified source parsed successfully.
- pYIN confident-frame medians: prior M/N/O 300.1/264.3/267.4 Hz; final P/Q/R 186.9/172.4/219.7 Hz. Different passages and partial voiced frames limit comparison. Lower measured pitch is not proof of good character fit, pleasant timbre, femininity or emotional coherence.
- Listening page includes the correct three distinct scripts and resolves all local WAVs, without autoplay. No human listening or browser playback claimed. No pitch/speed effects; level matching only.
- No Nova startup, microphone or speakers, paid provider, live configuration, new model or environment changes, or edits to Nova's personal records.

## Open / next
Cole judges the three clips. The local model's subjective voice quality is still unproven for Cole's target. Do not equate clean transcription or lower pitch with user acceptance. Base reference cloning and live latency remain deferred.

**Correction (2026-10-17 0811):** R's final duration is 12.64 seconds, corrected from a transcription error in this note; the audio manifest and checks already contain the correct value.
