# Last updated: 2026-12-29 04:36:41
# @nova: Publish hand-selected performances with their exact source references and preserve all other trials locally.
"""Pass six trial stems in playback order, one for each shortlisted letter."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import string
from build_voice_library import LIBRARY, WORKSPACE, publish, rebuild
from callback_reel import render

OUT = WORKSPACE / 'Temp/voice_callbacks_1204'
STUDIO = LIBRARY.parent / 'Voice Workshop/2026-12-04'
DESCRIPTIONS = {
    'reference': 'Uses the complete original recording and its dialogue as a spoken reference.',
    'coached': 'Uses the original performance with changes to the reference delivery before synthesis. The finished voice has no pitch effect.',
    'directed': 'A new casting from the original seed with revised acting direction. The original recording is here for comparison.',
}

INTENT = {
    'M': 'Justice notices a familiar habit and offers to help. The aim was to keep the grin while easing the high notes.',
    'P': 'The same joke at a quicker pace, giving the coffee line more lift than the original P.',
    'N': 'Lucifer admits she was wrong, then takes back the last word. Listen for the pause before the punchline.',
    'T': 'The same apology with a lower speaking register. The aim was to keep the amusement in T’s short pancake line.',
    'R': 'Judgement interrupts Cole, then tries to get him to rest. Listen for the change after “look at me.”',
    'U': 'The same scene with U’s projected voice brought down to conversation. The opening command still has room for emphasis.',
}

def read(p):
    return json.loads(p.read_text(encoding='utf8'))


def encode(obj):
    return (json.dumps(obj,indent=2,ensure_ascii=False)+'\n').encode('utf8')


def words(text):
    return re.findall('[a-z]+',text.lower().replace('10','ten').replace('’',"'").replace('wanna','want to').replace('gonna','going to'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('stems',nargs=6)
    args=ap.parse_args()
    if any(Path(s).name!=s or not re.fullmatch('[A-Za-z0-9-]+',s) for s in args.stems):
        raise ValueError('Supply trial basenames without extensions')
    transcripts=read(OUT/'asr.json')
    matches=read(OUT/'match.json')
    voices=[]
    for i,stem in enumerate(args.stems):
        v=read(OUT/(stem+'.json'))
        source=OUT/(stem+'.wav')
        old=LIBRARY/'Earlier'/v['reference_file']
        if digest(old)!=v['reference_sha256'] or digest(source)!=v['sha256']:
            raise ValueError(f'Audio changed for {stem}')
        if any(r[stem]['sha']!=v['sha256'] for r in (transcripts,matches)):
            raise ValueError(f'Stale review for {stem}')
        transcript=transcripts[stem]['transcript']
        if words(transcript)!=words(v['text']):
            raise ValueError(f'Check the transcript for {stem}: {transcript}')
        code='A'+string.ascii_uppercase[i]
        filename=code+'_'+v['character']+'_from_'+v['reference']+'.wav'
        target=LIBRARY/'Earlier/Callbacks'/filename
        if target.exists() and digest(target)!=v['sha256']:
            raise FileExistsError(f'Keep existing picks valid by using a new ID for {target.name}')
        voices.append(dict(**v,id=code,file=filename,name=v['character']+' · '+v['reference'],
                           description=INTENT[v['reference']]+' '+DESCRIPTIONS[v['method']],transcript=transcript))
    if {v['reference'] for v in voices}!=set('MNPRTU'):
        raise ValueError('Expected one performance per reference')
    existing=LIBRARY/'callbacks.json'
    if existing.exists() and [v['sha256'] for v in read(existing)['voices']]!=[v['sha256'] for v in voices]:
        raise FileExistsError('Preserve the published round and its favorites')
    for v in voices:
        publish(LIBRARY/'Earlier/Callbacks'/v['file'],(OUT/(v['trial']+'.wav')).read_bytes())
    manifest=dict(purpose='December 4 callbacks from Cole’s six shortlisted synthetic voices.',
                  dialogue='Original English scenes written for these auditions.',voices=voices)
    publish(existing,encode(manifest))
    render()
    rebuild()
    picks={v['trial']:v['id'] for v in voices}
    lines=['<!-- @nova: Keep casting tests and source settings together outside the Drive review folder. -->',
           '# December 4 studio takes','',
           'For the shortlist and original comparisons, open `../../Voice Samples/Listen.html`. '
           'These are the working recordings, including experiments that missed the brief. '
           'Each WAV has a matching JSON file with its source, seed and settings.','',
           'The reference trials use the full source recording. Coached trials change the temporary reference delivery. '
           'Directed trials use a new performance prompt and the earlier seed.','']
    for p in sorted(OUT.glob('*.wav')):
        meta=p.with_suffix('.json')
        if not meta.exists() or digest(p)!=read(meta)['sha256']:
            raise ValueError(f'Incomplete studio take {p}')
        publish(STUDIO/p.name,p.read_bytes())
        publish(STUDIO/meta.name,meta.read_bytes())
        lines.append(f"- [{p.stem}]({p.name})  {picks.get(p.stem,'')}".rstrip())
    publish(STUDIO/'README.md', ('\n'.join(lines)+'\n').encode('utf8'))


if __name__=='__main__':
    main()
