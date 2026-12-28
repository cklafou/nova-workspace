# Last updated: 2026-12-29 00:35:18
# @nova: Check generated voice audition audio and transcribe it locally without microphone capture or speaker playback.
"""Run with the existing voice_gateway/.venv Python (faster-whisper CPU)."""
_NOVA_WORKSPACE_ROOT = next((_p for _p in __import__("pathlib").Path(__file__).resolve().parents if (_p / "nova_body" / "nova_paths.py").is_file()), __import__("pathlib").Path(__file__).resolve().parents[4])
from pathlib import Path
import difflib
import json
import os
import re
import argparse


def main():
    import numpy as np
    import soundfile as sf
    from faster_whisper import WhisperModel
    root = _NOVA_WORKSPACE_ROOT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, default=root / "nova_body/nova_voice/voices/auditions/2026-10-07")
    parser.add_argument("--only", help="Check one candidate ID from the manifest")
    args = parser.parse_args()
    out = args.output
    metadata = json.loads((out / "auditions.json").read_text("utf-8"))
    model_path = root / "general_tools/voice_gateway/.venv/share/nova_voice/whisper-large-v3-turbo"
    model = WhisperModel(str(model_path), device="cpu", compute_type="int8", cpu_threads=4)
    previous = out / "audio_checks.json"
    results = json.loads(previous.read_text("utf-8"))["results"] if args.only and previous.exists() else []
    words = lambda text: re.findall(r"[a-z]+", text.lower())
    for voice in metadata["voices"]:
        if args.only and voice["id"] != args.only:
            continue
        path = out / voice["file"]
        samples, rate = sf.read(path, dtype="float32")
        audio_for_asr = np.interp(np.arange(int(len(samples) * 16000 / rate)) * rate / 16000,
            np.arange(len(samples)), samples).astype(np.float32)
        segments, info = model.transcribe(audio_for_asr, language="en", beam_size=3,
            condition_on_previous_text=False, vad_filter=False)
        transcript = " ".join(segment.text.strip() for segment in segments)
        expected_text = voice.get("text", metadata["text"])
        ratio = difflib.SequenceMatcher(None, words(expected_text), words(transcript)).ratio()
        item = {"id": voice["id"], "file": voice["file"], "transcript": transcript, "expected_text": expected_text,
            "word_sequence_similarity": round(ratio, 4),
            "sample_rate": rate, "seconds": round(len(samples) / rate, 3),
            "peak": float(np.max(np.abs(samples))), "finite": bool(np.isfinite(samples).all()),
            "interpretation": "Automated intelligibility check only; not a listening or vocal-style judgment."}
        results = [x for x in results if x["id"] != voice["id"]] + [item]
        results.sort(key=lambda x: x["id"])
        pending = out / "audio_checks.json.tmp"
        pending.write_text(json.dumps({"asr": "faster-whisper large-v3-turbo CPU int8", "results": results}, indent=2) + "\n", encoding="utf-8")
        os.replace(pending, out / "audio_checks.json")
        print(json.dumps(item), flush=True)


if __name__ == "__main__":
    main()
