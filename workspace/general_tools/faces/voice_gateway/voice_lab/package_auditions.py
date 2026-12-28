# Last updated: 2026-12-29 01:35:45
_NOVA_WORKSPACE_ROOT = next((_p for _p in __import__("pathlib").Path(__file__).resolve().parents if (_p / "nova_body" / "nova_paths.py").is_file()), __import__("pathlib").Path(__file__).resolve().parents[4])
# @nova: Package Nova's completed voice auditions into a portable listening page and an explanatory README.
from pathlib import Path
from html import escape
import json
import os
import argparse

ROOT = _NOVA_WORKSPACE_ROOT
OUT = ROOT / "nova_body/nova_voice/voices/auditions/2026-10-07"


def write(name, text):
    target = OUT / name
    pending = target.with_name(target.name + ".tmp")
    pending.write_text(text, encoding="utf-8")
    os.replace(pending, target)


def main():
    global OUT
    parser = argparse.ArgumentParser(description="Package a completed original voice audition round")
    parser.add_argument("output", nargs="?", type=Path, default=OUT)
    OUT = parser.parse_args().output
    data = json.loads((OUT / "auditions.json").read_text("utf-8"))
    date = data.get("audition_date", OUT.name)
    round_number = data.get("round", "01")
    brief = data.get("brief", "Tomboyish and confident; a calm, relaxing female voice with some oomph.")
    checks = json.loads((OUT / "audio_checks.json").read_text("utf-8"))
    ids = [v["id"] for v in data["voices"]]
    if not ids or len(ids) != len(set(ids)) or set(ids) != {c["id"] for c in checks["results"]}:
        raise RuntimeError("Every delivered audition must have a unique ID and a completed audio check")
    for v in data["voices"]:
        if not (OUT / v["file"]).is_file():
            raise FileNotFoundError(v["file"])
    voice_texts = [v.get("text", data["text"]) for v in data["voices"]]
    shared_script = len(set(voice_texts)) == 1
    script_html = ("<blockquote>" + escape(voice_texts[0]) + "</blockquote>" if shared_script else
        "".join(f'<h3>{escape(v["name"])}</h3><blockquote>{escape(t)}</blockquote>'
            for v, t in zip(data["voices"], voice_texts)))
    script_markdown = (voice_texts[0] if shared_script else
        "\n\n".join(f'### {v["name"]}\n{t}' for v, t in zip(data["voices"], voice_texts)))
    comparison_note = ("The same words in each take, so you can compare them directly." if shared_script else
        "Each character has a different original audition scene, written for their personality.")
    comparison_note = data.get("script_description") or comparison_note
    cards = "\n".join(
        f'<article class="card"><div class="top"><span class="letter">{v["id"]}</span>'
        f'<span class="duration">{v["seconds"]:.0f} seconds</span></div>'
        f'<h2>{escape(v["name"])}</h2><p>{escape(v["description"])}</p>'
        f'<audio controls preload="metadata" aria-label="Audition {v["id"]}: {escape(v["name"])}" '
        f'src="{v["file"]}"></audio><a class="download" href="{v["file"]}" download>Save audio &#8599;</a></article>'
        for v in data["voices"])
    html = '''<!-- @nova: Offer a standalone, private listening room for original Nova voice auditions. -->
<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Nova / Voice auditions</title>
<style>
:root{color-scheme:dark;font-family:Inter,"Segoe UI",sans-serif;background:#0c0e17;color:#f0eff8}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 15% 0%,#29203988,transparent 60%);min-height:100vh}
main{max-width:1080px;margin:auto;padding:52px 32px}header{display:flex;gap:12px;align-items:center;color:#c4b7e8;font-size:13px;letter-spacing:.13em;text-transform:uppercase}
.mark{border:1px solid #706186;background:#292335;width:36px;height:36px;border-radius:12px;display:grid;place-items:center;font-size:20px}
h1{font-size:clamp(32px,5vw,54px);font-weight:600;line-height:1.12;letter-spacing:-.04em;margin:32px 0 16px}
.intro{color:#bab8ca;font-size:17px;line-height:1.6;max-width:640px;margin:0 0 26px}
.toolbar{display:flex;align-items:center;gap:12px;margin-bottom:28px;flex-wrap:wrap}button{font:inherit;font-weight:600;cursor:pointer;border-radius:12px;min-height:44px;padding:10px 18px;background:#c7b6ef;color:#20172e;border:1px solid #d7c8f4}
button.secondary{background:#191925;border-color:#3b374d;color:#e8e1f5}button:disabled{opacity:.4;cursor:default}button:focus-visible,a:focus-visible{outline:3px solid #cfb5ff;outline-offset:4px}
#status{color:#a8a4b6;font-size:13px;margin-left:4px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:18px}.card{border:1px solid #353042;border-radius:18px;padding:25px;background:linear-gradient(145deg,#201d2a,#151822);transition:border-color .2s}
.card.playing{border-color:#baa3e6;box-shadow:0 0 0 1px #baa3e633}.top{display:flex;align-items:center;justify-content:space-between}.letter{height:36px;width:36px;border-radius:11px;background:#383042;color:#e3d1ff;display:grid;place-items:center;font-weight:700}
.duration{color:#aaa4b8;font-size:12px}h2{font-size:24px;font-weight:550;margin:20px 0 9px}.card p{color:#b6b2c4;margin:0 0 22px;line-height:1.5;min-height:45px}audio{display:block;width:100%;height:45px}.download{display:inline-block;margin-top:15px;color:#bcb1d3;font-size:12px;text-decoration:none;padding:4px 0}
details{margin-top:30px;background:#12151e;border:1px solid #2c2b3b;border-radius:14px;padding:20px;color:#b9b5c7}summary{cursor:pointer;color:#e0dbe9}blockquote{font-size:16px;line-height:1.8;margin:18px 0 0;max-width:820px}footer{margin-top:25px;font-size:12px;line-height:1.7;color:#898598}footer a{color:#bcb1d3}
@media(max-width:650px){main{padding:28px 18px}.grid{grid-template-columns:1fr}.card{padding:22px}.card p{min-height:0}}
</style></head><body><main>
<header><span class="mark">&#10022;</span>Nova / Voice auditions / __ROUND__</header>
<h1>Finding Nova’s voice.</h1>
<p class="intro">__BRIEF__ __COMPARISON__</p>
<div class="toolbar"><button id="playAll">Play all</button><button id="stop" class="secondary" disabled>Stop</button><span id="status" aria-live="polite">Ready when you are</span></div>
<section class="grid" aria-label="Voice candidates">__CARDS__</section>
<details><summary>Audition scripts</summary>__SCRIPTS__</details>
<footer>Original AI-generated voice auditions · Qwen3-TTS VoiceDesign · Created locally on __DATE__<br>
Levels adjusted for comparison. Your live Nova voice hasn't been changed. <a href="README.md">Files and generation details</a></footer>
</main><script>
const players=[...document.querySelectorAll('audio')];let sequence=false;
const status=document.getElementById('status'),stop=document.getElementById('stop');
function reset(){sequence=false;players.forEach(a=>{a.pause();a.currentTime=0;a.closest('.card').classList.remove('playing')});stop.disabled=true;status.textContent='Ready when you are'}
players.forEach((a,i)=>{a.addEventListener('play',()=>{players.forEach(other=>{if(other!==a)other.pause()});a.closest('.card').classList.add('playing');stop.disabled=false;status.textContent='Playing '+a.closest('.card').querySelector('.letter').textContent+' — '+a.closest('.card').querySelector('h2').textContent});
a.addEventListener('pause',()=>{a.closest('.card').classList.remove('playing')});
a.addEventListener('ended',()=>{a.closest('.card').classList.remove('playing');if(sequence&&i+1<players.length){players[i+1].currentTime=0;players[i+1].play().catch(()=>{sequence=false;status.textContent='Press play to continue'})}else{sequence=false;status.textContent='Which one feels like Nova?';stop.disabled=true}})});
document.getElementById('playAll').addEventListener('click',()=>{reset();sequence=true;players[0].play().catch(()=>{sequence=false;status.textContent='Press a player to start'})});stop.addEventListener('click',reset);
</script></body></html>
'''.replace("__CARDS__", cards).replace("__SCRIPTS__", script_html).replace("__COMPARISON__", escape(comparison_note)).replace("__ROUND__", escape(str(round_number))).replace("__BRIEF__", escape(brief)).replace("__DATE__", escape(date))
    recipe_path = OUT / "recipe.json"
    recipe = json.loads(recipe_path.read_text("utf-8")) if recipe_path.exists() else {}
    reference_items = recipe.get("references", [])
    if not reference_items and round_number == "02":
        reference_items = [{"label": "C / Spark", "path": "../2026-10-07/C_Spark.wav"},
                           {"label": "D / Steel", "path": "../2026-10-07/D_Steel.wav"}]
    if reference_items:
        links = ' &middot; '.join('<a style="color:#c7b6ef" href="' + escape(r["path"], quote=True) + '">' + escape(r["label"]) + '</a>' for r in reference_items)
        references = '<p style="color:#b9b5c7;font-size:14px">Compare the earlier takes: ' + links + '</p>'
        html = html.replace('<details><summary>', references + '<details><summary>')
    write("Listen.html", html)
    rows = "\n".join(f'| {v["id"]} | [{v["name"]}]({v["file"]}) | {v["description"]} | {v["seconds"]:.1f}s |' for v in data["voices"])
    write("README.md", f'''<!-- @nova: Explain the portable Nova audition files, generation provenance and selection status. -->
# Nova voice auditions - {date}, round {round_number}

Cole's direction: {brief}

Open **Listen.html** for {len(data["voices"])} audio players and a Play all button. No server, microphone or Nova startup is needed. Nothing plays automatically. No voice has been selected or installed as Nova's live voice.

| Candidate | Audio | Intended character | Length |
|---|---|---|---|
{rows}

The names describe the generation directions, not a claim that a human listener has verified each style.

## What each file is for
- The named candidate WAV files: 24-bit WAV auditions with level matching for comparison, no pitch or speed changes.
- `originals/`: unprocessed model output saved as 24-bit WAV. Retain the chosen original as the future voice reference.
- `recipe.json` (when present): the round's directions and listening feedback.
- `auditions.json`: exact prompts, seeds, transcript, model revision, package versions, generation times, volume gains and audition checksums.
- `audio_checks.json`: local Whisper transcripts and signal checks; these check intelligibility, not whether the voice suits Nova.
- `pitch_checks.json` (when present): approximate voiced-pitch measurements; these do not certify perceived tone or expression.
- `Listen.html`: standalone listening page; local files only, no external assets or telemetry.

## Audition scripts
{script_markdown}

## Reproducing or refining
Model: `{data["model"]}`, revision `{data["revision"]}`. Weights live in `workspace/models/Qwen3-TTS-1.7B-VoiceDesign/` as a separate dependency. Sources/scripts live in `workspace/general_tools/voice_gateway/voice_lab/`.

Generation used BF16 with PyTorch SDPA on the RTX 3090, seed per candidate, temperature 0.85, top-p 1.0, top-k 50, repetition penalty 1.05 and a 1,024-token ceiling; remaining sampling defaults come from the checkpoint's `generation_config.json`. Fixed seeds improve reproducibility but do not guarantee identical samples across different runtimes.

These are original generated voices, not imitations of a named person. The next step is Cole selecting a favorite or describing the direction to refine. Then test identity consistency through Qwen Base reference cloning and measure the actual live speech path. These offline generation times are not a live-conversation latency benchmark.

Official generation workflow: https://github.com/QwenLM/Qwen3-TTS#voice-design-then-clone
''')
    print(OUT / "Listen.html")


if __name__ == "__main__":
    main()
