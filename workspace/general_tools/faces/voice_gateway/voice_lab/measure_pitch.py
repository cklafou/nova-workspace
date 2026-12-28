# Last updated: 2026-12-29 01:35:45
# @nova: Compare approximate voiced pitch in Nova audition files without changing their sound or claiming perceptual quality.
"""Use the lab environment for librosa; pitch is a diagnostic, not a human listening score."""
import argparse
import json
import os
from pathlib import Path


def main():
    import librosa
    import numpy as np
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reference", nargs="*", type=Path, default=[])
    args = parser.parse_args()
    metadata = json.loads((args.output / "auditions.json").read_text("utf-8"))
    files = [("reference_" + p.stem, p) for p in args.reference]
    files += [(v["id"], args.output / v["file"]) for v in metadata["voices"]]
    results = []
    for label, path in files:
        samples, sr = librosa.load(path, sr=16000, mono=True)
        f0, voiced, probability = librosa.pyin(samples, sr=sr, fmin=70, fmax=450,
            frame_length=1024, hop_length=256, resolution=0.2, n_thresholds=50)
        accepted = f0[voiced & (probability >= 0.7) & np.isfinite(f0)]
        if len(accepted) < 30:
            raise RuntimeError(f"Too few confident pitch frames for {label}")
        p10, median, p90 = np.percentile(accepted, [10, 50, 90])
        item = {"id": label, "file": str(path), "median_hz": round(float(median), 1),
            "p10_hz": round(float(p10), 1), "p90_hz": round(float(p90), 1),
            "p10_p90_semitones": round(float(12 * np.log2(p90 / p10)), 2),
            "confident_voiced_frames": len(accepted)}
        results.append(item)
        target = args.output / "pitch_checks.json"
        pending = target.with_name(target.name + ".tmp")
        pending.write_text(json.dumps({"method": "librosa.pyin, 16 kHz, voiced probability >= 0.7",
            "limitation": "Approximate voiced-pitch comparison only; does not certify timbre, diction, expressiveness or preference.",
            "results": results}, indent=2) + "\n", encoding="utf-8")
        os.replace(pending, target)
        print(json.dumps(item), flush=True)


if __name__ == "__main__":
    main()
