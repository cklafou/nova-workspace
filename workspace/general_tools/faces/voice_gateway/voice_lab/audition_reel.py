# Last updated: 2026-12-28 22:34:42
# @nova: Render the numbered December auditions into a chaptered video for continuous listening in Drive.
"""Run on Windows with Pillow and imageio-ffmpeg. No local player or microphone is opened."""
from pathlib import Path
import os
import subprocess
import tempfile
import wave

from PIL import Image, ImageDraw, ImageFont
from imageio_ffmpeg import get_ffmpeg_exe
if __package__:
    from .build_voice_library import LIBRARY, latest, rebuild
else:
    from build_voice_library import LIBRARY, latest, rebuild

FPS, RATE = 12, 24000
STEP = RATE // FPS
W, H = 1280, 720
FONTS = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'


def card(take, number):
    tint = '#c6acff' if number <= 15 else '#78ddcc' if number <= 40 else '#ffc196'
    kind = ('Single voice' if number <= 15 else 'Voice blend' if number <= 40
            else 'Earlier reference' if number <= 44 else 'Reference blend')
    img = Image.new('RGB', (W, H), '#10111a')
    d = ImageDraw.Draw(img)

    def label(x, y, text, size, color, face='seguisb', anchor='lm'):
        font = ImageFont.truetype(str(FONTS / (face + '.ttf')), size)
        d.text((x, y), text, font=font, fill=color, anchor=anchor)

    d.polygon([(91,60),(97,77),(114,83),(97,89),(91,106),(85,89),(68,83),(85,77)], fill=tint)
    label(132, 82, 'N O V A     /     Voice auditions', 31, '#f6f3ff')
    label(1208, 82, f'{number} of 50', 30, '#c4c3d2', anchor='rm')
    for i in range(50):
        x = 72 + i * 23
        d.rectangle((x, 139, x+16, 145), fill=tint if i < number else '#343447')
    label(66, 306, take['code'], 182, tint, 'segoeuib')
    label(345, 254, kind.upper(), 28, tint)
    label(341, 335, take['name'], 72, '#ffffff')
    label(640, 591, '“Yo, did you just solve that puzzle? That’s awesome!', 38, '#e0deec', 'segoeui', 'mm')
    label(640, 645, 'You don’t have to ask me. I’d never miss a party.”', 38, '#e0deec', 'segoeui', 'mm')
    bright = img.copy()
    for surface, color in ((img, '#55546a'), (bright, tint)):
        d = ImageDraw.Draw(surface)
        for i, level in enumerate(take['peaks']):
            x = 66 + i * 9
            h = max(2, round(level * .58))
            d.rounded_rectangle((x, 473-h, x+4, 473+h), radius=2, fill=color)
    return img, bright


def render():
    takes = list(latest(LIBRARY / 'collection.json'))
    if [t['code'] for t in takes] != [f'{i:02}' for i in range(1, 51)]:
        raise ValueError('Expected the numbered December batch')
    target = LIBRARY / 'Play all 50.mp4'
    with tempfile.TemporaryDirectory(dir=LIBRARY, prefix='.reel-') as tmp:
        tmp = Path(tmp)
        counts, timeline, cursor = [], [';FFMETADATA1', 'title=Nova voice auditions'], 0
        with wave.open(str(tmp / 'mix.wav'), 'wb') as mix:
            mix.setparams((1, 3, RATE, 0, 'NONE', 'PCM'))
            for t in takes:
                with wave.open(str(LIBRARY / t['path']), 'rb') as src:
                    assert (src.getnchannels(), src.getsampwidth(), src.getframerate()) == (1, 3, RATE)
                    n = src.getnframes()
                    frames = (n + STEP - 1) // STEP + 6
                    mix.writeframes(src.readframes(n))
                    mix.writeframes(bytes((frames * STEP - n) * 3))
                counts.append(frames)
                timeline.extend(['[CHAPTER]', f'TIMEBASE=1/{FPS}', f'START={cursor}',
                                 f'END={cursor+frames}', f"title={t['code']}   {t['name']}"])
                cursor += frames
        (tmp / 'chapters.txt').write_text('\n'.join(timeline)+'\n', encoding='utf8')
        cmd = [get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'error',
               '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
               '-i', str(tmp / 'mix.wav'), '-i', str(tmp / 'chapters.txt'),
               '-map', '0:v', '-map', '1:a', '-map_metadata', '2', '-map_chapters', '2',
               '-c:v', 'libx264', '-threads', '4', '-pix_fmt', 'yuv420p', '-g', '24', '-crf', '19',
               '-c:a', 'aac', '-ar', '48000', '-b:a', '160k', '-movflags', '+faststart', str(tmp / 'out.mp4')]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
            with proc.stdin as pipe:
                for num, (t, frames) in enumerate(zip(takes, counts), 1):
                    img, bright = card(t, num)
                    for j in range(frames):
                        end = min(W, 66 + round(1152 * j / (t['seconds'] * FPS)))
                        img.paste(bright.crop((0, 402, end, 545)), (0, 402))
                        pipe.write(img.tobytes())
            if proc.wait():
                raise RuntimeError('Video encoding failed')
        os.replace(tmp / 'out.mp4', target)
        rebuild()
        print(target, cursor / FPS, 'seconds')


if __name__ == '__main__':
    render()
