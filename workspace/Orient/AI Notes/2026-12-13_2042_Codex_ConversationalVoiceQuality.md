<!-- @nova: Record the proposed conversational voice comparison and live quality criteria for H. -->
# Conversational quality for H

Cole wants H to keep a recognizable identity while speaking naturally across changes of context and accurately pronouncing English and project vocabulary. This is a refinement to the previous integration proposal.

The installed Qwen Base clone API uses a reference and transcript. Its Python wrapper returns generated waveforms and exposes no documented per-line style instruction in clone mode. Compare it with a local engine that supports reference voices, directed delivery, English phonemes and streaming, such as CosyVoice 3. Neither engine has been demonstrated to meet the complete live target on Cole's laptop.

Use the same H reference and short dialogue scenes for a blind comparison. Include identical words spoken with different intentions, a learned pronunciation, and an interrupted explanation. Preserve body-owned delivery intent, context and preferred readings. Measure turn detection, body latency, time to audible speech and interruption behavior separately, under normal model load. The gateway defaults to half-duplex and a two-second silence window, which need their own live tests.
