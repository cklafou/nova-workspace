<!-- @nova: Record the researched AI-only custom voice recommendation and its untested integration requirements. -->
# Original custom voice for Nova
**Summary:** Cole prioritized an original voice and asked the best AI-only method. Recommend auditioning Qwen3-TTS VoiceDesign candidates, then reusing the selected generated reference through the Base cloning model. This is a recommendation, not a measured quality winner or completed integration.

## Did
- Read Orient and checked for notes since this chat's latest note; none newer from another AI.
- Inspected voice_gateway/config.py, tts.py and README.md. There is an existing reference-audio Chatterbox adapter; no Qwen TTS adapter was found in those files. The desktop worker's documented Windows speech is a placeholder, not a custom voice.
- Checked official Qwen3-TTS, ElevenLabs Voice Design and Chatterbox-Flash documentation.

## Why
Qwen officially documents a Voice Design then Clone workflow using generated audio, its transcript and reusable clone prompts. It permits original synthetic voice creation without a recorded actor or initial fine-tuning. Local inference is a good candidate for a portable Nova voice; suitability depends on actual listening and latency tests.

## Verified
- https://github.com/QwenLM/Qwen3-TTS documents 1.7B VoiceDesign and 1.7B/0.6B Base reference cloning, reusable prompt features and local model paths.
- https://elevenlabs.io/docs/eleven-creative/voices/voice-design offers a managed text-description audition alternative.
- https://github.com/resemble-ai/chatterbox-flash is a separate newer inference package; the current Nova Chatterbox import does not demonstrate Flash integration.
- No model installed or downloaded; no auditions generated or heard; no live GPU latency, speaker, microphone or Nova runtime tests performed. No Nova-owned state modified.

## Open / next
Proposed sequence: agree on the vocal direction, audition several generated references across normal conversation and different emotions, retain the chosen canonical WAV/transcript/recipe as portable body assets, integrate and benchmark the speech worker with Nova running. Keep model weights in the normal models location. Benchmark 1.7B Base first and compare 0.6B only if resource or latency pressure warrants it. Fine-tune only if repeatable shortcomings justify it. Voice quality work does not itself resolve Nova's previously measured reasoning/context latency.

## For Cole / Claude
Suggested starting direction, not a final selection: natural adult female English, warm clear midrange, relaxed conversational rhythm, subtle playful expression. User listening should choose the final voice. Preserve existing continuation, Stop and voice segment behavior when integrating.
