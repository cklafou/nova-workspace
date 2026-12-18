<!-- @nova: Record four original Nova voice auditions, their local provenance, verification and pending user selection. -->
# Nova voice auditions
**Summary:** Created four original female-voice auditions for Cole's requested calm, confident, tomboyish direction. The candidates and listening page are ready; no favorite selected and no live voice backend changed.

## Did
- Added `workspace/general_tools/voice_gateway/voice_lab/`: reusable generation, signal/ASR checking, packaging scripts and usage README.
- Downloaded pinned Qwen3-TTS-12Hz-1.7B-VoiceDesign revision 5ecdb67327fd37bb2e042aab12ff7391903235d3 into `workspace/models/Qwen3-TTS-1.7B-VoiceDesign/`. Upstream README remains unchanged; NOVA_USAGE.md identifies it as a speech-design dependency.
- Created four original candidates under `workspace/nova_body/nova_voice/voices/auditions/2026-10-07/`: A Grounded (warm/steady), B Ember (light husk), C Spark (bright/playful), D Steel (composed/present). These labels are requested generation directions, not perceptually certified results.
- Saved level-matched 24-bit WAVs, unprocessed originals, exact transcript/prompts/seeds/model revision/settings/package versions/timings/hashes, a README and standalone Listen.html with native audio controls and sequential playback.

## Why
Cole asked for auditions using the AI-only voice-design workflow. The selected reference can travel with her body; the speech checkpoint is a separate dependency. This is voice casting before live integration or fine-tuning.

## Verified
- Actual local generation on RTX 3090: A 14.00s, B 14.88s, C 13.04s, D 13.20s, all 24 kHz mono. Generation took approximately 91, 104, 94 and 94 seconds respectively in the unoptimized BF16/SDPA offline path. These timings are not acceptable evidence of a ready conversational backend; runtime speed work is separate.
- Local Whisper large-v3-turbo CPU int8 reproduced every audition word exactly after case/punctuation normalization (word-sequence similarity 1.0 each). All samples finite and below full scale; saved file hashes match their manifest. This is intelligibility evidence, not human listening or timbre approval.
- Four listening-page audio sources point to existing candidates with no autoplay; script syntax checked. No rendered browser/UI playback or speaker listening was performed.
- CUDA synthesis exited and freed its model memory. Nova was not started, no audio devices opened, and live voice settings/personal records were not edited.

## Dependencies / findings
- Lab venv is a local overlay using Python 3.12 system-site-packages to reuse already installed CUDA torch 2.6.0+cu124; Qwen dependencies installed into that venv, not global Python or the live gateway venv. It is not fully self-contained.
- Qwen import warns about optional missing FlashAttention and SoX. The successfully used path is SDPA plus waveform output.
- Existing gateway PyAV rejects the metadata_errors keyword when offline Whisper is handed a filename. The lab checker instead uses decoded waveform input and resamples only its ASR copy; no live gateway packages/code modified. This finding does not prove a fault in live microphone recognition, which has a different input path.

## Open / next
Cole chooses A/B/C/D or a combination of qualities to refine. Preserve the reference originals and exact transcript. Only after selection, evaluate identity stability with Qwen Base cloning and integrate/benchmark a suitable live speech backend. No fine-tuning or provider spending occurred.
