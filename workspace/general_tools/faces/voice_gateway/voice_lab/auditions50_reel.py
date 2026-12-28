# Last updated: 2026-12-29 04:36:41
# @nova: Render and verify the chaptered B01–B50 audition video from the selected Avatar recordings.
"""Run with system Python, Pillow, NumPy and imageio-ffmpeg. An optional argument selects the gallery."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np
from imageio_ffmpeg import get_ffmpeg_exe
from PIL import Image, ImageColor, ImageDraw, ImageFont

SIZE, LEFT, RIGHT, MID = 960, 64, 896, 668
FPS, RATE = 20, 24000
STEP = RATE // FPS
GAP = 10  # Half a second of breathing space, outside the source WAV.
BARS = 104
FONT_DIR = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
PALETTES = {
    'Justice': ('#75e7d1', '#136567'),
    'Lucifer': ('#ffbd87', '#873842'),
    'Judgement': ('#c9acff', '#523891'),
}
WHITE = '#fcfafc'
SOFT = '#c8c8d6'


@lru_cache(maxsize=64)
def font(face, size):
    return ImageFont.truetype(str(FONT_DIR / (face + '.ttf')), size)


def label(draw, xy, text, size, width, color=WHITE, face='seguisb', anchor='lm'):
    text = ' '.join(text.split())
    while size >= 24:
        f = font(face, size)
        left, _, right, _ = draw.textbbox((0, 0), text, font=f, anchor=anchor)
        if right - left <= width:
            draw.text(xy, text, font=f, fill=color, anchor=anchor)
            return
        size -= 2
    raise ValueError(f'Use a shorter display title for {text!r}')


def star(draw, x, y, radius, color, vertical=1.15):
    # Four concave sides give Nova's mark its tapered tips.
    angle = np.linspace(0, 2*np.pi, 100)
    points = zip(x + radius*np.cos(angle)**3, y + radius*vertical*np.sin(angle)**3)
    draw.polygon(list(points), fill=color)


@lru_cache(maxsize=3)
def backdrop(character):
    tint, shade = PALETTES[character]
    rgb = np.array(ImageColor.getrgb(shade))
    y, x = np.ogrid[:SIZE, :SIZE]
    glow = np.exp(-((x-749)/290)**2 - ((y-268)/208)**2)
    core = np.exp(-((x-749)/50)**2 - ((y-268)/50)**2)
    rgb_image = np.array([15, 15, 25]) + glow[..., None]*rgb*.88 + core[..., None]*[83, 88, 99]
    image = Image.fromarray(rgb_image.clip(0, 255).astype('uint8'))
    # Supersample the orbit illustration once per character. Its shape is distinct
    # even when the listener cannot distinguish the accent colors.
    scale = 3
    overlay = Image.new('RGBA', (SIZE*scale, SIZE*scale))
    d = ImageDraw.Draw(overlay)
    accent = ImageColor.getrgb(tint)
    angle = np.linspace(0, 2*np.pi, 240)
    rotation = {'Justice': -29, 'Lucifer': 16, 'Judgement': -60}[character]
    for i in range(12):
        turn = np.deg2rad(rotation + i*6)
        a, b = 150 - i*5.4, 34 + i*3.7
        px = a*np.cos(angle)
        py = b*np.sin(angle)
        xx = 749 + px*np.cos(turn) - py*np.sin(turn)
        yy = 268 + px*np.sin(turn) + py*np.cos(turn)
        d.line(list(zip(scale*xx, scale*yy)), fill=(*accent, 152-i*7), width=3)
        if i in (0, 4, 9):
            j = (12 + 67*i) % 240
            star(d, xx[j]*scale, yy[j]*scale, (10-i*.45)*scale, WHITE)
    star(d, 749*scale, 268*scale, 57*scale, tint, 1.35)
    star(d, 749*scale, 268*scale, 38*scale, WHITE, 1.4)
    star(d, 83*scale, 71*scale, 20*scale, tint)
    overlay = overlay.resize(image.size, Image.Resampling.LANCZOS)
    image.paste(overlay, mask=overlay.getchannel('A'))
    return image


def samples(raw):
    packed = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
    signed = (packed[:, 0] | packed[:, 1] << 8 | packed[:, 2] << 16) << 8
    return signed.astype(np.float32) / 2**31


def waveform(raw):
    values = np.abs(samples(raw))
    if len(values) < BARS or values.max() < .005:
        raise ValueError('Missing or silent audition')
    peaks = np.maximum.reduceat(values, np.arange(BARS)*len(values)//BARS)
    return (peaks/peaks.max())**.66


def card(take, index, following):
    tint = PALETTES[take['character']][0]
    image = backdrop(take['character']).copy()
    draw = ImageDraw.Draw(image)
    label(draw, (123, 69), 'N O V A    /    Voice auditions', 35, 600)
    label(draw, (RIGHT, 69), f'{index+1:02} / 50', 34, 160, SOFT, 'consola', 'rm')
    for i in range(50):
        x = LEFT + round(i*(RIGHT-LEFT+4)/50)
        draw.rounded_rectangle((x, 122, x+11, 127), 2, tint if i<=index else '#393746')
    label(draw, (LEFT-9, 264), take['id'], 211, 495, WHITE, 'segoeuib')
    label(draw, (LEFT, 434), take['name'], 69, RIGHT-LEFT-10, WHITE, 'georgiai')
    label(draw, (LEFT, 520), f"{take['character']}    /    Reference {take['reference']}", 40, RIGHT-LEFT, tint)
    draw.line((LEFT, 792, RIGHT, 792), '#3b3948', width=2)
    next_text = f"Next    {following['id']}   ·   {following['character']}" if following else 'Final audition'
    label(draw, (LEFT, 852), next_text, 35, 560, SOFT)
    lit = image.copy()
    for layer, color in ((image, '#696777'), (lit, tint)):
        d = ImageDraw.Draw(layer)
        for i, amp in enumerate(take['peaks']):
            x = LEFT + i*8 + 1
            h = max(2, round(amp*82))
            d.rounded_rectangle((x, MID-h, x+4, MID+h), 2, color)
    return image, lit


def clock(seconds):
    minutes, seconds = divmod(int(seconds), 60)
    return f'{minutes}:{seconds:02}'


def frames(take, index, following):
    base, lit = card(take, index, following)
    duration = take['samples']/RATE
    for frame in range(take['frames']):
        elapsed = min(duration, (frame+.5)/FPS)
        x = round(LEFT + (RIGHT-LEFT)*elapsed/duration)
        image = base.copy()
        image.paste(lit.crop((LEFT, MID-85, x, MID+85)), (LEFT, MID-85))
        d = ImageDraw.Draw(image)
        d.line((x, MID-90, x, MID+90), WHITE, width=3)
        d.ellipse((x-5, MID-94, x+5, MID-84), WHITE)
        label(d, (RIGHT, 852), f'{clock(elapsed)} / {clock(duration)}', 34, 255, SOFT, 'consola', 'rm')
        yield image.tobytes()


def escaped(s):
    return ''.join('\\'+c if c in '\\=;#' else c for c in ' '.join(s.split()))


def prepare(root, tmp):
    takes = json.loads((root/'auditions50.json').read_text('utf8'))['voices']
    if [v['id'] for v in takes] != [f'B{i:02}' for i in range(1, 51)]:
        raise ValueError('Expected exactly B01 through B50, in order')
    chapters = [';FFMETADATA1', 'title=Nova voice auditions · B01–B50']
    cursor, hashes = 0, set()
    with wave.open(str(tmp/'mix.wav'), 'wb') as mix:
        mix.setparams((1, 3, RATE, 0, 'NONE', 'PCM'))
        for t in takes:
            if Path(t['file']).name != t['file'] or not t['file'].lower().endswith('.wav'):
                raise ValueError(t['file'])
            p = root/'Earlier/Callbacks/Auditions 50'/t['file']
            with wave.open(str(p)) as src:
                if (src.getnchannels(), src.getsampwidth(), src.getframerate()) != (1, 3, RATE):
                    raise ValueError(f'Expected mono 24 kHz PCM24 in {p}')
                n = src.getnframes()
                raw = src.readframes(n)
            digest = hashlib.sha256(raw).digest()
            if len(raw) != n*3 or digest in hashes:
                raise ValueError(f'Truncated or repeated audio in {p}')
            hashes.add(digest)
            length = (n+STEP-1)//STEP + GAP
            t.update(samples=n, frames=length, start=cursor, peaks=waveform(raw))
            mix.writeframes(raw)
            mix.writeframes(bytes(3*(length*STEP-n)))
            title = f"{t['id']}   {t['name']}   /   {t['character']} {t['reference']}"
            chapters += ['[CHAPTER]', f'TIMEBASE=1/{FPS}', f'START={cursor}',
                         f'END={cursor+length}', 'title='+escaped(title)]
            cursor += length
    (tmp/'chapters.txt').write_text('\n'.join(chapters)+'\n', encoding='utf8')
    return takes


def verify(movie, mix_path, takes):
    """Check actual encoded chapter IDs, boundaries and decoded speech before replacement."""
    ff = get_ffmpeg_exe()
    result = subprocess.run([ff, '-hide_banner', '-i', str(movie), '-map', '0:a:0', '-map_chapters', '-1',
                             '-ar', str(RATE), '-f', 'f32le', '-'], capture_output=True, check=True)
    info = result.stderr.decode('utf8', errors='replace')
    chapters = re.findall(r'Chapter #0:\d+: start ([\d.]+), end ([\d.]+)\s+Metadata:\s+title\s*:\s*(B\d+)', info)
    if len(chapters) != len(takes):
        raise ValueError(f'Expected {len(takes)} chapters, found {len(chapters)}')
    audio = np.frombuffer(result.stdout, dtype='<f4')
    scores = []
    with wave.open(str(mix_path)) as mix:
        for t, (start, end, code) in zip(takes, chapters):
            if (code, round(float(start)*FPS), round(float(end)*FPS)) != (t['id'], t['start'], t['start']+t['frames']):
                raise ValueError(f'Incorrect chapter at {t["id"]}')
            offset = t['start']*STEP
            mix.setpos(offset)
            original = samples(mix.readframes(t['samples']))
            decoded = audio[offset:offset+t['samples']]
            score = float(np.corrcoef(original, decoded)[0, 1])
            if not score > .97:
                raise ValueError(f'Check audio at {code}, correlation {score}')
            scores.append(score)
    subprocess.run([ff, '-v', 'error', '-xerror', '-i', str(movie), '-f', 'null', '-'], check=True)
    print(f'{len(chapters)} chapters verified, minimum audio correlation {min(scores):.4f}', flush=True)


def render(root):
    root = Path(root)
    target = root/'Auditions 50.mp4'
    ff = get_ffmpeg_exe()
    with tempfile.TemporaryDirectory(prefix='nova-b50-') as scratch:
        tmp = Path(scratch)
        takes = prepare(root, tmp)
        fd, staged = tempfile.mkstemp(prefix='.auditions50-', suffix='.tmp', dir=root)
        os.close(fd)
        try:
            cmd = [ff, '-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo',
                   '-pix_fmt', 'rgb24', '-s', f'{SIZE}x{SIZE}', '-r', str(FPS), '-i', '-',
                   '-i', str(tmp/'mix.wav'), '-f', 'ffmetadata', '-i', str(tmp/'chapters.txt'),
                   '-map', '0:v', '-map', '1:a', '-map_metadata', '2', '-map_chapters', '2',
                   '-c:v', 'libx264', '-threads', '4', '-pix_fmt', 'yuv420p', '-g', str(FPS*2),
                   '-crf', '18', '-c:a', 'aac', '-ar', '48000', '-b:a', '160k',
                   '-movflags', '+faststart', '-f', 'mp4', staged]
            with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
                with proc.stdin as pipe:
                    for i, take in enumerate(takes):
                        if i % 10 == 0:
                            print(f"Rendering {take['id']}", flush=True)
                        following = takes[i+1] if i+1 < len(takes) else None
                        for frame in frames(take, i, following):
                            pipe.write(frame)
                if proc.wait():
                    raise RuntimeError('Video encoding failed')
            verify(Path(staged), tmp/'mix.wav', takes)
            os.replace(staged, target)
        finally:
            Path(staged).unlink(missing_ok=True)
    seconds = sum(t['frames'] for t in takes)/FPS
    print(f'{target}  {seconds:.2f}s')
    return target


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, nargs='?')
    args = parser.parse_args()
    if args.root is None:
        if __package__:
            from .build_voice_library import LIBRARY
        else:
            from build_voice_library import LIBRARY
        args.root = LIBRARY
    render(args.root)
