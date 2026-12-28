# Last updated: 2026-12-28 22:34:42
# @nova: Generate portable original Nova voice auditions locally without starting Nova or opening audio devices.
"""Run in voice_lab/.venv; checkpoints live in workspace/models, auditions in nova_body."""
from __future__ import annotations
_NOVA_WORKSPACE_ROOT = next((_p for _p in __import__("pathlib").Path(__file__).resolve().parents if (_p / "nova_body" / "nova_paths.py").is_file()), __import__("pathlib").Path(__file__).resolve().parents[4])

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import time

ROOT = _NOVA_WORKSPACE_ROOT
MODEL_ID = "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign"
REVISION = "5ecdb67327fd37bb2e042aab12ff7391903235d3"
TEXT = (
    "Hey, Cole. I'm here. Take your time; we can work through this together. "
    "All right, let's try it. Nice! That's what I wanted to see. "
    "You can take the credit, but I'm absolutely keeping the bragging rights."
)
COMMON = (
    "An adult woman speaking natural American English in a close, conversational voice. "
    "Clearly feminine, tomboyish and confidently relaxed. Calm and comforting with real energy "
    "behind her words. Natural connected phrasing, clear pronunciation and varied human intonation. "
    "A clean studio recording of one person speaking directly to a friend. "
)
VOICES = [
    {"id": "A", "name": "Grounded", "file": "A_Grounded.wav", "seed": 701,
     "description": "Warm mid-low register; relaxed, steady confidence.",
     "direction": "A warm, rounded female mezzo voice in her comfortable middle-low register. "
        "Smooth clear resonance with gentle chest warmth, grounded confidence and an easy half-smile. "
        "Unhurried but engaged delivery. Her last sentence carries understated dry humor."},
    {"id": "B", "name": "Ember", "file": "B_Ember.wav", "seed": 702,
     "description": "A little husk and texture; calm with more edge.",
     "direction": "A mature young woman's warm, lightly husky alto-mezzo voice with a fine grain "
        "of rasp and clear feminine resonance. Effortlessly assured and casually athletic. "
        "Soft rounded vowels, firm articulate consonants, understated strength and playful dry wit. "
        "Conversational volume and relaxed natural pacing."},
    {"id": "C", "name": "Spark", "file": "C_Spark.wav", "seed": 703,
     "description": "Clearer and brighter; easygoing, playful confidence.",
     "direction": "A clear, warm female midrange voice with a slightly bright forward resonance. "
        "Easygoing tomboy energy, a confident friendly grin and a touch of mischievous humor. "
        "She begins calmly, adds a genuine small lift of excitement on Nice, and settles into "
        "an amused, relaxed finish. Fluid expressive conversational rhythm."},
    {"id": "D", "name": "Steel", "file": "D_Steel.wav", "seed": 704,
     "description": "Smooth, composed and assured; stronger vocal presence.",
     "direction": "A smooth, full-bodied female mezzo voice with clear feminine midrange resonance. "
        "Composed, reassuring and quietly commanding. Grounded breath support gives her words weight. "
        "Precise relaxed articulation, measured natural pacing and confident downward cadences, "
        "with a subtle teasing smile at the end. Warm everyday conversation."},
]


def atomic_text(path: Path, text: str) -> None:
    pending = path.with_name(path.name + ".tmp")
    pending.write_text(text, encoding="utf-8")
    os.replace(pending, path)


def atomic_wav(path, samples, rate):
    import soundfile as sf
    pending = path.with_name(path.name + ".tmp")
    sf.write(pending, samples, rate, format="WAV", subtype="PCM_24")
    os.replace(pending, path)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--device", default="cuda:1")
    p.add_argument("--only", help="Generate one candidate ID from the selected recipe")
    p.add_argument("--recipe", type=Path, help="JSON voice directions for a new audition round")
    p.add_argument("--output", type=Path, default=ROOT / "nova_body/nova_voice/voices/auditions/2026-10-07")
    args = p.parse_args()
    recipe = json.loads(args.recipe.read_text(encoding="utf-8")) if args.recipe else {}
    voices = recipe.get("voices", VOICES)
    common = recipe.get("common", COMMON)
    text = recipe.get("text", TEXT)
    if args.only and args.only not in {v["id"] for v in voices}:
        p.error("Unknown candidate ID for this recipe")
    import numpy as np
    import torch
    from qwen_tts import Qwen3TTSModel

    torch.set_num_threads(4)
    checkpoint = ROOT / "models/Qwen3-TTS-1.7B-VoiceDesign"
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    (out / "originals").mkdir(exist_ok=True)
    print(f"Loading {checkpoint.name} on {args.device}", flush=True)
    model = Qwen3TTSModel.from_pretrained(str(checkpoint), device_map=args.device,
        dtype=torch.bfloat16, attn_implementation="sdpa")
    metadata_path = out / "auditions.json"
    metadata = json.loads(metadata_path.read_text("utf-8")) if metadata_path.exists() else {
        "purpose": "Original AI-generated audition candidates; none selected as Nova's live voice.",
        "model": MODEL_ID, "revision": REVISION, "text": text,
        "script_mode": "per_voice" if any("text" in v for v in voices) else "shared",
        "script_description": recipe.get("script_description", ""),
        "min_audio_seconds": float(recipe.get("min_audio_seconds", 5)),
        "audition_date": recipe.get("date", "2026-10-07"),
        "round": recipe.get("round", "01"),
        "brief": recipe.get("brief", "Calm, confident, tomboyish female voice"),
        "device": args.device, "torch": torch.__version__,
        "generation": {"dtype": "bfloat16", "attention": "sdpa", "max_new_tokens": 1024,
            "do_sample": True, "temperature": 0.85, "top_p": 1.0, "top_k": 50,
            "repetition_penalty": 1.05, "remaining_settings": "checkpoint generation_config.json"},
        "packages": {x: importlib.metadata.version(x) for x in
            ["qwen-tts", "transformers", "accelerate", "numpy", "soundfile"]},
        "voices": []}
    for voice in voices:
        if args.only and voice["id"] != args.only:
            continue
        if any(x["id"] == voice["id"] for x in metadata["voices"]) and (out / voice["file"]).exists():
            print(f"Keeping completed {voice['id']}", flush=True)
            continue
        torch.manual_seed(voice["seed"])
        torch.cuda.manual_seed_all(voice["seed"])
        started = time.perf_counter()
        prompt = common + voice["direction"]
        voice_text = voice.get("text", text)
        if not isinstance(voice_text, str) or not voice_text.strip():
            raise ValueError(f"Missing spoken text for {voice['id']}")
        print(f"Generating {voice['id']}: {voice['name']}", flush=True)
        with torch.inference_mode():
            wavs, rate = model.generate_voice_design(text=voice_text, language="English",
                instruct=prompt, max_new_tokens=1024, do_sample=True,
                temperature=0.85, top_p=1.0, top_k=50, repetition_penalty=1.05)
        raw = np.asarray(wavs[0], dtype=np.float32).reshape(-1)
        seconds = len(raw) / rate
        if not np.isfinite(raw).all() or not float(recipe.get("min_audio_seconds", 5)) < seconds < 65:
            raise RuntimeError(f"Invalid {voice['id']} audio: {seconds:.2f}s")
        peak = float(np.max(np.abs(raw)))
        rms = float(np.sqrt(np.mean(raw ** 2)))
        if rms < 0.001:
            raise RuntimeError(f"Near-silent {voice['id']} audio")
        # Match average levels for comparison while retaining peak headroom; no pitch/time effects.
        gain = min(10 ** (-21 / 20) / rms, 10 ** (-1.5 / 20) / max(peak, 1e-9))
        atomic_wav(out / "originals" / voice["file"], raw, rate)
        atomic_wav(out / voice["file"], raw * gain, rate)
        item = dict(voice, text=voice_text, prompt=prompt, sample_rate=rate, seconds=round(seconds, 3),
            generation_seconds=round(time.perf_counter() - started, 3),
            original_peak=peak, original_rms=rms, audition_gain_db=round(20 * np.log10(gain), 3),
            sha256=hashlib.sha256((out / voice["file"]).read_bytes()).hexdigest())
        metadata["voices"].append(item)
        metadata["voices"].sort(key=lambda x: x["id"])
        atomic_text(metadata_path, json.dumps(metadata, indent=2) + "\n")
        print(f"Saved {voice['file']}: {seconds:.1f}s audio, {item['generation_seconds']:.1f}s generation", flush=True)
    if out.resolve().parent == (ROOT / "nova_body/nova_voice/voices/auditions").resolve():
        if __package__:
            from .build_voice_library import rebuild
        else:
            from build_voice_library import rebuild
        rebuild()
    print(f"Auditions ready: {out}", flush=True)


if __name__ == "__main__":
    main()
