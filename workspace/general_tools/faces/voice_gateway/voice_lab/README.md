_Last updated: 2026-12-28 22:35:19_
<!-- @nova: Explain the offline voice audition tools and their separate local dependency environment. -->
# Nova voice audition lab

Cole chose **H — Easy Mischief** from the October 15 E–H round. Listen to the master in the Avatar gallery at `workspace/nova_body/SELF/Avatar/Voice Samples/Earlier/Top contenders/H_EasyMischief.wav`. The gallery's `Listen.html` opens that recording. Voice playback in Nova Chat is configured separately.

## Recover a previous round

The audition archive is `workspace/_admin/Trash/VoiceAuditions_2026-12-13/`. It keeps the earlier masters, trials, comparison reels and generation records. Use the archive inventory to locate a file by its old path. Recover a copy to a separate working folder for review.

The round descriptions and command examples below document the casting process. Their input and output paths describe the workspace **during casting**. To reproduce a full round, restore its inputs at the corresponding paths in a separate workspace. The publication scripts can overwrite the listening page and recreate retired takes in the workspace where they run. Watcher publishes the active gallery from those same paths.

## B01–B50 auditions

The B round produced 50 variations of six shortlisted synthetic voices using original English dialogue. Its archived reel is `Auditions 50.mp4`. Individual masters were published under `Earlier/Callbacks/Auditions 50/`. The archived player can filter by character or letter and play the paired original when restored with those files.

The archived `Avatar/Voice Workshop/2026-12-04 B/` folder holds the unmastered trials, including rejected takes, along with their exact settings. The published manifest `auditions50.json` records each selected transcript, source, batch, seed and level adjustment. It identifies any extra same-character example from the preceding callbacks. The B IDs must stay stable for saved picks.

### Reproduce the B round

Run from the repository root. The Python environments are described below. Use the scripts under `workspace/general_tools/faces/voice_gateway/voice_lab/`.

1. In the Qwen lab environment run `cast_b.py --ids 1 2 --attempts 0 1` for the first two scenes, for example. For each published take repeat its numeric ID and the complete ordered batch from the manifest. Keep the original synthetic reference files. The generator varies the conditioning audio with Praat, then synthesizes new speech with Qwen Base. GPU and library differences can affect the result.
2. In the gateway environment run `screen_b.py`. This needs ONNX Runtime, SciPy, the local Whisper model, the Praat package used below and [UTMOS22 strong](https://huggingface.co/TigreGotico/utmos-onnx) at `workspace/models/UTMOS22/utmos22_strong.onnx`, revision `ff41b8f440cb12ecda18261f9ff7326d058275ce`. Use `--gpu 1` when the CUDA libraries are on PATH. In the lab environment `compare_b.py` checks relative speaker similarity. These measures flag problems for review. They cannot judge the acting.
3. Review takes before choosing one per scene. `b_selection.json` records the delivered choices. Run `publish_b.py` in system Python with NumPy, Pillow and imageio-ffmpeg. It applies a constant listening gain with peak headroom, tidies edge silence, stages and checks the chaptered video, rebuilds the library and archives the trials. Watcher publishes the review collection. It leaves workshop files local.

## December 4 callbacks

Cole chose M and P (Justice), N and T (Lucifer), and R and U (Judgement) in his Drive folder. The files matched the local recordings byte for byte. He rejected the December 3 numbered set, including the Kokoro presets and speaker blends. The December 3 set is archived with the rest of the casting history.

Use **Contenders** in the archived `Listen.html` to switch between a new recording and the full original. `Contenders.mp4` plays an excerpt of each original followed by the new take. Each character has a different original English scene. The two readings of that scene are meant to be compared. The script and source for each take are in `callbacks.json`.

- `cast_callbacks.py` generates trials in `workspace/Temp/voice_callbacks_1204/`. Use the Qwen lab interpreter below. The reference path uses the complete recorded speech and transcript. The coached path uses a temporary reference with adjusted pitch contour and timing, preserving formants except for two additional U trials with a small resonance adjustment. Install `praat-parselmouth==0.4.7` into that scratch folder's `praat/` subfolder with `pip install --target ... --no-deps`. Directed trials use VoiceDesign and the earlier seed. Only constant gain is applied to the generated audio.
- `review_callbacks.py asr` runs with the gateway interpreter. `match` runs with the Qwen lab interpreter and compares speaker embeddings and voiced pitch distributions. Embedding scores are relative diagnostics. Several of these voices have similar embeddings. The optional `listen` pass uses the local Qwen2.5-Omni-3B audio model for a second opinion. None of these tests establishes listener preference.
- `publish_callbacks.py` runs with system Python, Pillow and imageio-ffmpeg. Pass six selected trial stems in listening order. It checks the original and candidate hashes and transcriptions, calls `callback_reel.py`, rebuilds the player and preserves all trials with their recipes under `Avatar/Voice Workshop/2026-12-04/` locally. The review library goes to Drive through Watcher. Preserve published IDs and paths so earlier favorites remain valid.

Run `python check_callbacks.py` with system Python after publication. It checks player pairings, chapter timing and correlation between each encoded segment and the intended source recording. The optional audio reviewer sometimes produced generic or unrelated comments. Do not use its labels as an acceptance test.

The December 4 trial commands use the script in this folder. Run each once for the full set.

```text
cast_callbacks.py reference --script bench
cast_callbacks.py directed --script bench
cast_callbacks.py reference --script scene --pass-id 2
cast_callbacks.py directed --script scene
cast_callbacks.py coached --script bench --pass-id 3
cast_callbacks.py coached --script scene --pass-id 3
cast_callbacks.py coached --script scene --pass-id 4 --letters MPUT
cast_callbacks.py coached --script scene --pass-id 5 --letters MTU
cast_callbacks.py coached --script scene --pass-id 6 --letters U
cast_callbacks.py coached --script scene --pass-id 7 --letters U
```

## December 3 listening library

The archived player used `New/` for numbered takes and `Earlier/` for prior rounds and drafts. Its browser-local stars and comments could be exported for use in another browser.

Cole rejected the repeated squeaky Justice results, including the V/W direction. The December batch switches to Kokoro and Qwen Base. All 50 perform the same two [Justice lines](https://gist.github.com/kietietv/63e420bd2b613989553cb1517852b781) with the player's response omitted. Numbers 01–15 use individual English female Kokoro presets, 16–40 mix two presets, 41–44 use G/H/T/U as synthetic audio references, and 45–50 interpolate pairs of their speaker embeddings. Similarity between blends is possible. The collection manifest records the source settings and transcript checks. Nova's live voice remains a separate choice.

Run the following from the repository root to reproduce the December set. The two Kokoro assets from the [v1.0 release](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) belong in `workspace/models/Kokoro-82M/` as `kokoro-v1.0.onnx` and `voices-v1.0.bin`. Install `kokoro-onnx==0.6.1` and `soundfile` in the isolated Kokoro environment. The existing lab and gateway Python environments remain in their original locations after migration.

```powershell
workspace/Temp/voice50/.venv/Scripts/python.exe workspace/general_tools/faces/voice_gateway/voice_lab/cast_library.py kokoro
workspace/general_tools/voice_gateway/voice_lab/.venv/Scripts/python.exe workspace/general_tools/faces/voice_gateway/voice_lab/cast_library.py qwen
workspace/general_tools/voice_gateway/.venv/Scripts/python.exe workspace/general_tools/faces/voice_gateway/voice_lab/check_cast.py
```

To recreate the chaptered video on Windows, install Pillow and imageio-ffmpeg in the Python environment used for rendering. Run `python workspace/general_tools/faces/voice_gateway/voice_lab/audition_reel.py` after the audio checks. The reel uses the 50 numbered December WAVs and adds a half-second gap between them.

These commands replace the corresponding numbered takes. Checks use the temporary per-take records created during generation. The archived library includes the final manifest. To refresh a restored historical player in a separate workspace, run `python workspace/general_tools/faces/voice_gateway/voice_lab/build_voice_library.py`. The older generator now also refreshes the Avatar library when a standard archive round completes. Keep distinct filenames for new archive rounds.

## Files
- `generate_auditions.py`: four directed, seeded Qwen3-TTS voices; saves original and level-matched WAVs atomically with provenance. Completed candidates are retained on rerun.
- `check_auditions.py`: CPU Whisper intelligibility check on the generated files. Uses waveform input to avoid the existing PyAV file-decoder incompatibility. Audio is resampled only for ASR, never for the delivered clips. Word similarity is an automated diagnostic, not a perceptual voice-quality score.
- `package_auditions.py`: standalone listening page and explanatory README after every delivered candidate has checks. Accepts the round folder as a positional argument.
- `measure_pitch.py`: optional pYIN pitch comparison against prior references; an acoustic diagnostic, not a perceptual quality or expressiveness score.
- `.venv/`: local dependency overlay created with Python 3.12 `--system-site-packages`, reusing the already installed CUDA PyTorch 2.6.0+cu124. Qwen-specific dependencies live here; the global Python and live gateway environment were not modified. This overlay is not a completely self-contained environment.

## Audition rounds
- `workspace/nova_body/nova_voice/voices/auditions/2026-10-07/`: original A-D candidates.
- `workspace/nova_body/nova_voice/voices/auditions/2026-10-15/`: E-H, pursuing C/D's midpoint after Cole requested lower pitch, D's enunciation and more expression. The portable `recipe.json` retains this feedback and the final directions.
- `workspace/nova_body/nova_voice/voices/auditions/2026-10-15_round3/`: J-L (I omitted after screening). Cole rejected these as substantially worse than G/H on October 16. Retained for provenance, not a preferred direction.
- `workspace/nova_body/nova_voice/voices/auditions/2026-10-16_Helltaker/`: M Justice, N Lucifer and O Judgement. Original voice interpretations based on visually inspected character sprites, at Cole's request. Uses one shared new passage; no character dub or performer recording was used. Cole rejected all three (0/10); Justice and Judgement sounded too high and chirpy, like Tristana.
- `workspace/nova_body/nova_voice/voices/auditions/2026-10-17_Helltaker/`: P/Q/R, using distinct original character scenes and explicitly low adult contralto directions. Character scripts are original writing, not game quotations. Cole subsequently rejected all three as too sultry, bored and low energy.
- `workspace/nova_body/nova_voice/voices/auditions/2026-10-17_HelltakerCanon/`: S/T/U, short canon excerpts with source links and new performance directions. Emphasis is lively confidence, amused authority and projected force, without the prior slow/velvety instructions. Cole called Lucifer T and Judgement U a bit better but still imperfect; Justice S was rejected as squeaky.
- `workspace/nova_body/nova_voice/voices/auditions/2026-10-18_Justice/`: V/W, two Justice-only casting variations on the same canon greeting, aiming for fuller adult resonance with lively delivery. T and U served as provisional references for later casting.

The archived rounds contain portable audio, descriptions and generation records. H from October 15 is Cole's final pick. Voice-design weights are a separate dependency under `workspace/models/Qwen3-TTS-1.7B-VoiceDesign/`. The Base checkpoint was also downloaded under `workspace/models/Qwen3-TTS-1.7B-Base/` at revision `fd4b254389122332181a7c3db7f27e918eec64e3` for a proposed G/H reference-cloning experiment. December takes 41–50 now use the Base checkpoint for reference and blend trials; downloading Base does not activate a live voice or verify cloning.

The original reference plus exact transcript is the portable source for a later clone prompt. Audition generation and a live low-latency speech engine are different work; do not make the lab generator the live speech backend by merely changing a setting.

## Reproduce (from repository root, PowerShell)
```powershell
python -m venv --system-site-packages workspace/general_tools/voice_gateway/voice_lab/.venv
& workspace/general_tools/voice_gateway/voice_lab/.venv/Scripts/python.exe -m pip install qwen-tts==0.1.1 torchaudio==2.6.0 soundfile==0.14.0
python -c "from huggingface_hub import snapshot_download; snapshot_download('Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign',revision='5ecdb67327fd37bb2e042aab12ff7391903235d3',local_dir='workspace/models/Qwen3-TTS-1.7B-VoiceDesign')"
& workspace/general_tools/voice_gateway/voice_lab/.venv/Scripts/python.exe workspace/general_tools/faces/voice_gateway/voice_lab/generate_auditions.py
& workspace/general_tools/voice_gateway/.venv/Scripts/python.exe workspace/general_tools/faces/voice_gateway/voice_lab/check_auditions.py
python workspace/general_tools/faces/voice_gateway/voice_lab/package_auditions.py
```

Use `--output <new-folder>` for a new synthesis set rather than overwriting candidates. `--only A` selects a single voice. The default GPU is `cuda:1` (RTX 3090 on the machine used for these auditions); choose the appropriate device after relocating. Source versions, seeds and synthesis settings are recorded in the audition folder. Exact samples can vary with runtime changes.

Qwen's optional FlashAttention and SoX import warnings occurred on this Windows setup. The audition path uses PyTorch SDPA and direct waveform output; successful generation is separate from those optional features. Original upstream model and license information: https://github.com/QwenLM/Qwen3-TTS.

## Refining from a saved recipe
The generator accepts `--recipe <recipe.json> --output <new-folder>`. A recipe provides `text`, `common`, `voices` (ID/name/file/seed/description/direction), plus optional `date`, `round` and `brief`. Each voice may provide its own `text`; generation, ASR checking and the listening page all use that override. Without it, the shared recipe text remains the fallback. The manifest records each exact spoken script and whether the recipe uses per-voice text. Optional `script_description` gives the listening page an accurate explanation for canon excerpts. Optional `min_audio_seconds` permits brief lines (this round uses 1 second); the default remains 5 seconds and the upper bound remains 65 seconds. This is an output-duration check, not a naturalness score. E-H use the exact same passage as A-D for comparison.

```powershell
& workspace/general_tools/voice_gateway/voice_lab/.venv/Scripts/python.exe workspace/general_tools/faces/voice_gateway/voice_lab/generate_auditions.py --recipe workspace/nova_body/nova_voice/voices/auditions/2026-10-15/recipe.json --output workspace/nova_body/nova_voice/voices/auditions/2026-10-15
& workspace/general_tools/voice_gateway/.venv/Scripts/python.exe workspace/general_tools/faces/voice_gateway/voice_lab/check_auditions.py workspace/nova_body/nova_voice/voices/auditions/2026-10-15
python workspace/general_tools/faces/voice_gateway/voice_lab/package_auditions.py workspace/nova_body/nova_voice/voices/auditions/2026-10-15
```

A completed candidate is retained on rerun. For a changed direction, use a new output folder; do not silently overwrite a candidate. Draft takes replaced during a round may be preserved under its ignored `Temp/` folder with their provenance. The current live voice is unchanged by these scripts.
