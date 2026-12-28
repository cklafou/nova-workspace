# Last updated: 2026-12-28 20:34:22
# @nova: Turn the current voice contenders into a chaptered, phone-friendly listening reel.
"""Run with Windows Python, Pillow and imageio-ffmpeg after creating callbacks.json."""
from pathlib import Path
import os
import subprocess
import tempfile
import wave

from PIL import Image, ImageDraw, ImageFont
from imageio_ffmpeg import get_ffmpeg_exe

if __package__:
    from . import build_voice_library as library
else:
    import build_voice_library as library


WIDTH, HEIGHT = 1280, 720
FPS, RATE = 24, 24000
STEP = RATE // FPS
LEFT, RIGHT, MID = 72, 1208, 508
FONTS = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
COLORS = ('#cab4ff', '#7ce6ce', '#ffc18e', '#ffa6cb', '#90cfff', '#f0d27a')


def card(take, index, count):
    original = take.get('excerpt', False)
    tint = '#acb2c5' if original else COLORS[(index // 2) % len(COLORS)]
    dark = Image.new('RGB', (WIDTH, HEIGHT), '#12131c')
    draw = ImageDraw.Draw(dark)

    def label(x, y, text, size, color, width, face='seguisb', anchor='lm'):
        while size >= 22:
            font = ImageFont.truetype(str(FONTS / (face + '.ttf')), size)
            if font.getlength(text) <= width:
                draw.text((x, y), text, font=font, fill=color, anchor=anchor)
                return
            size -= 2
        raise ValueError(f'Title too long for a readable card: {text}')

    draw.polygon([(94, 55), (101, 74), (120, 81), (101, 88), (94, 107),
                  (87, 88), (68, 81), (87, 74)], fill=tint)
    label(140, 80, 'N O V A    /    Voice contenders', 32, '#f6f3ff', 800)
    label(RIGHT, 80, f'Pair {index // 2 + 1} of {count // 2}', 31, '#c4c3d2', 200, anchor='rm')
    span = (RIGHT - LEFT + 10) / count
    for i in range(count):
        x = round(LEFT + i * span)
        draw.rounded_rectangle((x, 137, round(x + span - 10), 145), 4,
                               fill=tint if i <= index else '#363647')
    label(62, 290, take['code'], 174, tint, 296, 'segoeuib')
    draw.line((383, 231, 383, 359), '#494658', 2)
    label(433, 262, take['name'], 75, '#ffffff', RIGHT - 433, 'segoeuib')
    label(436, 341, 'ORIGINAL   /   Your pick' if original else f"NEW TAKE   /   From {take['reference']}", 36, tint, RIGHT - 436)
    label(RIGHT, 644, f"{take['seconds']:.1f} s", 28, '#c4c3d2', 180, anchor='rm')
    label(LEFT, 644, 'The new take plays next.' if original else 'Keep the two-letter ID of each voice you like.', 27, '#c4c3d2', 870, 'segoeui')
    lit = dark.copy()
    for image, color in ((dark, '#5c586e'), (lit, tint)):
        draw = ImageDraw.Draw(image)
        for i, level in enumerate(take['peaks']):
            x = LEFT + round(i * (RIGHT - LEFT) / len(take['peaks']))
            h = max(2, round(level * .73))
            draw.rounded_rectangle((x, MID - h, x + 4, MID + h), 2, fill=color)
    return dark, lit


def metadata(text):
    return ''.join('\\' + c if c in '\\=;#' else c for c in ' '.join(text.splitlines()))


def render():
    root = library.LIBRARY
    history = [dict(code=p.stem.partition('_')[0], path=p.relative_to(root).as_posix(), group='Earlier')
               for p in (root / 'Earlier').glob('*.wav')]
    takes = list(library.contenders(history))
    if not takes:
        raise ValueError('Add contenders to callbacks.json before building the reel')
    # Cut the long references during a measured pause. T and U are short complete lines.
    ends = {'M': 4.66, 'N': 4.68, 'P': 4.80, 'R': 4.72}
    pairs = []
    for t in takes:
        letter = t['reference']
        original = library.item(root / t['originalPath'], letter, t['name'].split(' · ')[0], 'Earlier')
        stop = ends.get(letter, original['seconds'])
        ratio = stop / original['seconds']
        peaks = original['peaks']
        original.update(reference=letter, excerpt=True, seconds=stop,
                        peaks=[peaks[min(len(peaks)-1, int(i * ratio))] for i in range(len(peaks))])
        pairs.extend((original, t))
    takes = pairs
    target = root / 'Contenders.mp4'
    # Stage the final file beside its destination. Keep intermediate media outside the synced tree.
    fd, staged = tempfile.mkstemp(prefix='.contenders-', suffix='.tmp', dir=root)
    os.close(fd)
    try:
        with tempfile.TemporaryDirectory(prefix='nova-reel-') as scratch:
            tmp = Path(scratch)
            chapters = [';FFMETADATA1', 'title=Nova voice contenders']
            lengths, cursor = [], 0
            with wave.open(str(tmp / 'mix.wav'), 'wb') as mix:
                mix.setparams((1, 3, RATE, 0, 'NONE', 'PCM'))
                for take in takes:
                    with wave.open(str(root / take['path']), 'rb') as src:
                        if (src.getnchannels(), src.getsampwidth(), src.getframerate()) != (1, 3, RATE):
                            raise ValueError(f"Expected mono 24 kHz PCM24: {take['path']}")
                        n = min(src.getnframes(), round(take['seconds'] * RATE)) if take.get('excerpt') else src.getnframes()
                        frames = (n + STEP - 1) // STEP + FPS // 2
                        mix.writeframes(src.readframes(n))
                        mix.writeframes(bytes((frames * STEP - n) * 3))
                    title = ('Original ' if take.get('excerpt') else 'New ') + take['code'] + '  ' + take['name']
                    chapters += ['[CHAPTER]', f'TIMEBASE=1/{FPS}', f'START={cursor}',
                                 f'END={cursor + frames}', 'title=' + metadata(title)]
                    lengths.append(frames)
                    cursor += frames
            (tmp / 'chapters.txt').write_text('\n'.join(chapters) + '\n', encoding='utf-8')
            cmd = [get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'error', '-y',
                   '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{WIDTH}x{HEIGHT}', '-r', str(FPS), '-i', '-',
                   '-i', str(tmp / 'mix.wav'), '-f', 'ffmetadata', '-i', str(tmp / 'chapters.txt'),
                   '-map', '0:v', '-map', '1:a', '-map_metadata', '2', '-map_chapters', '2',
                   '-c:v', 'libx264', '-threads', '4', '-pix_fmt', 'yuv420p', '-g', str(FPS),
                   '-crf', '19', '-c:a', 'aac', '-ar', '48000', '-b:a', '160k',
                   '-movflags', '+faststart', '-f', 'mp4', staged]
            with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
                with proc.stdin as pipe:
                    for index, (take, frames) in enumerate(zip(takes, lengths)):
                        dark, lit = card(take, index, len(takes))
                        for j in range(frames):
                            ratio = min(1, (j + 1) / (take['seconds'] * FPS))
                            x = round(LEFT + ratio * (RIGHT - LEFT))
                            frame = dark.copy()
                            frame.paste(lit.crop((LEFT, MID - 78, x, MID + 78)), (LEFT, MID - 78))
                            ImageDraw.Draw(frame).line((x, MID - 83, x, MID + 83), '#ffffff', 2)
                            pipe.write(frame.tobytes())
                if proc.wait():
                    raise RuntimeError('Contender reel encoding failed')
        os.replace(staged, target)
    finally:
        Path(staged).unlink(missing_ok=True)
    print(f'{target}  {len(takes)} chapters  {cursor / FPS:.2f}s')


if __name__ == '__main__':
    render()
