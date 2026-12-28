# Last updated: 2026-12-28 22:34:42
# @nova: Gather historical audition WAVs and rebuild the offline Avatar listening library.
"""Run from any directory with Python 3.12 or later. Only copies playable audition takes."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
from urllib.parse import quote
import wave

LAB = Path(__file__).resolve().parent
WORKSPACE = next(p for p in LAB.parents if (p / 'nova_body/nova_paths.py').is_file())
ARCHIVE = WORKSPACE / 'nova_body/nova_voice/voices/auditions'
LIBRARY = WORKSPACE / 'nova_body/SELF/Avatar/Voice Samples'


def publish(target, data):
    """Skip unchanged bytes so rebuilding does not trigger unnecessary uploads."""
    if target.exists() and target.read_bytes() == data:
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, pending = tempfile.mkstemp(prefix='.' + target.name + '.', suffix='.tmp', dir=target.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
        os.replace(pending, target)
    finally:
        Path(pending).unlink(missing_ok=True)


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def earlier():
    """One audition per take. Level-matched versions are the ones intended for listening."""
    seen = set()
    for draft in (False, True):
        pattern = '*/Temp/**/*.wav' if draft else '*/*.wav'
        for wav in sorted(ARCHIVE.glob(pattern)):
            if 'originals' in wav.parts or wav.name.startswith('original_'):
                continue
            data = wav.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            if digest in seen:
                continue
            manifest = next((wav.parent / f for f in ('auditions.json', 'recipe.json')
                             if (wav.parent / f).is_file()), None)
            details = read_json(manifest) if manifest else {}
            voice = next((v for v in details.get('voices', []) if v['file'] == wav.name), {})
            if voice.get('sha256', digest) != digest:
                raise ValueError(f'Archive hash differs from its manifest: {wav}')
            code, _, title = wav.stem.partition('_')
            name = voice.get('name', title.replace('_', ' '))
            tag = 'Earlier'
            target = LIBRARY / tag / wav.name
            if draft:
                tag = 'Drafts'
                take = wav.parent.name.split('_pass_')[0]
                code += '-' + take
                target = target.parent / tag / (wav.stem + '_' + take + '.wav')
            if target.exists() and target.read_bytes() != data:
                raise FileExistsError(f'Different recording already present: {target}')
            publish(target, data)
            seen.add(digest)
            yield item(target, code, name, tag, voice.get('text', details.get('text', '')),
                       voice.get('description', ''))


def item(path, code, name, group, words='', description=''):
    # Use peak magnitudes from the real recording. The waveform timeline includes silence.
    bins = 128
    with wave.open(str(path), 'rb') as audio:
        frames = audio.getnframes()
        seconds = frames / audio.getframerate()
        width = audio.getsampwidth()
        stride = width * audio.getnchannels()
        if frames < bins or width not in (2, 3, 4):
            raise ValueError(f'Expected a complete 16/24/32-bit signed PCM WAV: {path}')
        levels = []
        for i in range(bins):
            count = (i + 1) * frames // bins - i * frames // bins
            block = audio.readframes(count)
            if len(block) != count * stride:
                raise ValueError(f'Truncated WAV: {path}')
            # A signed high word preserves the waveform outline for 24/32-bit PCM.
            levels.append(max(abs(int.from_bytes(block[j:j+2], 'little', signed=True))
                              for j in range(width - 2, len(block), stride * 4)))
        peak = max(levels)
        if not peak:
            raise ValueError(f'Silent WAV: {path}')
    return dict(code=code, name=name, group=group, words=words, description=description,
                path=path.relative_to(LIBRARY).as_posix(), seconds=round(seconds, 3),
                peaks=[round(100 * (v / peak) ** .6) for v in levels])


def latest(manifest):
    entries = read_json(manifest)['voices'] if manifest.exists() else []
    by_file = {v['file']: v for v in entries}
    if len(by_file) != len(entries):
        raise ValueError(f'Duplicate filenames in {manifest}')
    paths = sorted((LIBRARY / 'New').glob('*.wav'))
    missing = set(by_file) - {p.name for p in paths}
    if missing:
        raise FileNotFoundError(f'New recordings absent from disk: {sorted(missing)}')
    for path in paths:
        voice = by_file.get(path.name, {})
        code, _, title = path.stem.partition('_')
        yield item(path, str(voice.get('id', code)), voice.get('name', title.replace('_', ' ') or code),
                   'New', voice.get('text', ''), voice.get('description', ''))


def auditions(history):
    return paired(history, 'auditions50.json', 'Earlier/Callbacks/Auditions 50', 'Auditions')


def contenders(history):
    return paired(history, 'callbacks.json', 'Earlier/Callbacks', 'Contenders')


def paired(history, source, folder, group):
    """Match a performance to its original lettered take, excluding similarly named drafts."""
    manifest = LIBRARY / source
    if not manifest.is_file():
        return
    originals = {t['code']: t for t in history if t['group'] == 'Earlier'}
    seen = set()
    for voice in read_json(manifest)['voices']:
        code, filename = str(voice['id']), voice['file']
        reference = str(voice['reference']).strip().upper()
        if code in seen:
            raise ValueError(f'Duplicate {group} ID {code}')
        seen.add(code)
        if Path(filename).name != filename or Path(filename).suffix.lower() != '.wav':
            raise ValueError(f'Expected a WAV basename for {group} take {code}')
        original = originals.get(reference)
        if original is None:
            raise ValueError(f'Unknown original {reference} for {group} take {code}')
        path = LIBRARY / folder / filename
        track = item(path, code, voice['name'], group,
                     voice.get('text', ''), voice.get('description', ''))
        if group == 'Auditions':
            track['character'] = voice['character']
        track.update(reference=reference, originalPath=original['path'])
        yield track


def paired_links(tracks):
    for t in tracks:
        name = ' \u00b7 '.join(filter(None, (t['code'], t.get('character'), t['name'])))
        yield (f"- [{name}]({quote(t['path'])}) ({t['seconds']:.1f}s) / "
               f"[Original {t['reference']}]({quote(t['originalPath'])})")


def readme(tracks):
    newest = [t for t in tracks if t['group'] == 'Auditions']
    callbacks = [t for t in tracks if t['group'] == 'Contenders']
    intro = []
    if newest:
        intro += [
            '## Latest auditions', '',
            *(['[Play the full audition reel](Auditions%2050.mp4)', '']
              if (LIBRARY / 'Auditions 50.mp4').is_file() else []),
            'Open **Auditions** in the player to filter by character or original voice. '
            'Share the B number on the take you like.',
            'The individual WAVs are in **Earlier/Callbacks/Auditions 50**.', '',
        ]
    if newest or callbacks:
        intro += [
            'In [Listen.html](Listen.html), choose **Play original** to hear the earlier take, '
            'then use the return button to replay the new performance.',
            'Each recording keeps its own star and notes. Comparing ends the playback queue.',
            'For offline playback, download and extract the whole folder before opening the player.', '',
        ]
    if newest:
        intro += [*paired_links(newest), '']
    if callbacks:
        intro += [
            '## Contenders and originals', '',
            *(['[Compare all six](Contenders.mp4). Each original excerpt plays immediately before the new performance.', '']
              if (LIBRARY / 'Contenders.mp4').is_file() else []),
            'Open **Contenders** in the player or **Earlier/Callbacks** for individual recordings.', '',
            *paired_links(callbacks), '',
        ]
    if newest or callbacks:
        intro += ['## Earlier numbered recordings', '']
    counts = {g: sum(t['group'] == g for t in tracks) for g in ('New', 'Earlier', 'Drafts')}
    lines = [
        '<!-- @nova: Help Cole audition the numbered voices and compare earlier takes. -->',
        '# Nova voice samples', '',
        *intro,
        f"Open **New** for the {counts['New']} numbered samples. Use the number when you share a pick.",
        '',
        *(['On Drive, open **Play all 50.mp4** to listen straight through with each number on screen.', '']
          if (LIBRARY / 'Play all 50.mp4').is_file() else []),
        'For individual recordings, open **New**, sort by name and tap a WAV to hear it.',
        'For the full player, download this whole folder, extract it and open **Listen.html** in a browser.',
        'Keep the audio folders next to the player. Google Drive preview may show only the HTML source.',
        '',
        '## Making a shortlist', '',
        '- Select a recording to play it. **Play all** follows the visible list from the beginning.',
        '- Use the star beside any name to save it. Add a note to capture what you liked or disliked.',
        '- Choose **Favorites** to compare your picks across rounds. **Save picks** downloads a text file with starred takes and notes.',
        '- Picks stay in this browser when local storage is available. Save a copy before switching devices or moving the folder.',
        '',
        f"**Earlier** holds {counts['Earlier']} previous auditions under their original letter names.",
        f"**Earlier/Drafts** holds {counts['Drafts']} other takes. The original recording sessions remain in the voice archive.",
        'Playing or starring a sample leaves Nova’s live voice unchanged.',
        '',
        '## Files in New', '',
    ]
    lines += [f"- [{t['code']} · {t['name']}]({quote(t['path'])}) ({t['seconds']:.1f}s)"
              for t in tracks if t['group'] == 'New']
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, default=LIBRARY / 'collection.json',
                        help='Optional metadata for the WAV files in New/')
    args = parser.parse_args()
    rebuild(args.manifest)


def rebuild(manifest=LIBRARY / "collection.json"):
    history = list(earlier())
    tracks = [*auditions(history), *contenders(history), *latest(manifest), *history]
    if not tracks or len({t['path'] for t in tracks}) != len(tracks):
        raise ValueError('The library needs unique recording paths')
    payload = json.dumps(tracks, ensure_ascii=True, separators=(',', ':')).replace('<', r'\u003c')
    template = (LAB / 'voice_library.html').read_text(encoding='utf-8')
    if template.count('__RECORDINGS__') != 1:
        raise ValueError('Invalid library template')
    publish(LIBRARY / 'README.md', readme(tracks).encode())
    publish(LIBRARY / 'Listen.html', template.replace('__RECORDINGS__', payload).encode())
    print(f"{len(tracks)} takes, {sum(t['seconds'] for t in tracks):.1f}s total")
    print(LIBRARY / 'Listen.html')


if __name__ == '__main__':
    main()
