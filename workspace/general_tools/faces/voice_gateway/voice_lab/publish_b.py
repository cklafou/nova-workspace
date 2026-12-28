# Last updated: 2026-12-28 20:34:22
# @nova: Assemble the 50 selected B performances, match listening levels and preserve all original renders under Avatar.
"""Run with system Python. Only explicitly selected takes are eligible for publication."""
from pathlib import Path
import argparse, hashlib, io, json, math, re, subprocess, tempfile, wave
import numpy as np
from imageio_ffmpeg import get_ffmpeg_exe
from build_voice_library import LIBRARY, WORKSPACE, publish, rebuild
from auditions50_reel import render

TRIALS=WORKSPACE/'Temp/voice_cast_b'
ARCHIVE=LIBRARY.parent/'Voice Workshop/2026-12-04 B'
REL=Path('Earlier/Callbacks/Auditions 50')
RATE=24000

def read(p):
    return json.loads(p.read_text('utf8'))


def encoded(obj):
    return (json.dumps(obj,indent=2,ensure_ascii=False)+'\n').encode('utf8')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def level(raw):
    """One gain for the whole performance. Leave dynamics alone and preserve quiet endings."""
    info=subprocess.run([get_ffmpeg_exe(),'-hide_banner','-i','pipe:0','-af',
                         'loudnorm=I=-19:TP=-1.5:LRA=18:print_format=json','-f','null','-'],
                         input=raw,capture_output=True,check=True).stderr.decode('utf8',errors='replace')
    measurement=json.loads(re.search(r'\{\s*"input_i".*?\}',info,re.S)[0])
    loudness=float(measurement['input_i'])
    peak=float(measurement['input_tp'])
    gain=min(-19-loudness,-1.5-peak)
    if not math.isfinite(gain) or abs(gain)>15:
        raise ValueError('Invalid gain')
    with wave.open(io.BytesIO(raw)) as w:
        assert (w.getnchannels(),w.getsampwidth(),w.getframerate())==(1,3,RATE)
        a=np.frombuffer(w.readframes(w.getnframes()),dtype=np.uint8).reshape(-1,3).astype(np.int32)
    x=((a[:,0]|a[:,1]<<8|a[:,2]<<16)<<8).astype(float)/2**31
    active=np.flatnonzero(abs(x)>.002)
    start=max(0,int(active[0]) - int(.16*RATE))
    end=min(len(x),int(active[-1])+int(.24*RATE))
    x=x[start:end]*10**(gain/20)
    x[:48]*=np.linspace(0,1,48)
    x[-96:]*=np.linspace(1,0,96)
    x=np.pad(x,(max(0,int(.10*RATE)-int(active[0])+start),max(0,int(.16*RATE)-end+int(active[-1]))))
    if abs(x).max()>=.999:
        raise ValueError('Clipped audio')
    pcm=np.round(x*2**23).astype('<i4').view(np.uint8).reshape(-1,4)[:,:3].tobytes()
    buf=io.BytesIO()
    with wave.open(buf,'wb') as w:
        w.setparams((1,3,RATE,0,'NONE','PCM'))
        w.writeframes(pcm)
    return buf.getvalue(),dict(gain_db=round(gain,3),estimated_lufs=round(loudness+gain,2),
                               estimated_true_peak_db=round(peak+gain,2),seconds=round(len(x)/RATE,3))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--selection',type=Path,default=Path(__file__).with_name('b_selection.json'))
    args=ap.parse_args()
    selected=read(args.selection)['attempts']
    if len(selected)!=50:
        raise ValueError('Choose one attempt for each B number')
    final=[]
    files={}
    for i,a in enumerate(selected,1):
        key=f'B{i:02}-{a}'
        v=read(TRIALS/(key+'.json'))
        r=read(TRIALS/'checks'/(key+'.json'))
        raw=(TRIALS/(key+'.wav')).read_bytes()
        if v['id']!=f'B{i:02}' or sha(raw)!=v['sha256'] or r['sha']!=v['sha256']:
            raise ValueError('Changed trial '+key)
        if not r['match'] or key=='B08-1':
            raise ValueError('Review script or reference alignment for '+key)
        original=LIBRARY/'Earlier'/v['reference_file']
        if sha(original.read_bytes())!=v['reference_sha256']:
            raise ValueError('Changed original '+key)
        audio,levels=level(raw)
        filename=f"{v['id']}_{v['character']}_{v['reference']}_"+re.sub('[^A-Za-z0-9]+','_',v['name']).strip('_')+'.wav'
        files[filename]=audio
        v['trial_sha256']=v.pop('sha256')
        v.update(file=filename,sha256=sha(audio),seconds=levels['seconds'],mastering=levels,check=r,
                 description=(f"{v['character']}  ·  Original {v['reference']}"+
                     (' and the earlier callback' if v.get('additional_reference') else '')))
        final.append(v)
    if len({v['sha256'] for v in final})!=50:
        raise ValueError('Duplicate master')
    manifest=dict(purpose='Fifty B auditions from six shortlisted synthetic voices. Original English dialogue.',
                  method='Qwen Base with spoken references. Reference pitch, resonance, timing and sampling vary by take. The final masters use constant gain, short edge fades and silence padding.',
                  screening='Local Whisper, pitch measurements and UTMOS22 estimates help flag problems. These are not listener ratings.',
                  voices=final)
    existing=LIBRARY/'auditions50.json'
    if existing.exists() and [v['sha256'] for v in read(existing)['voices']]!=[v['sha256'] for v in final]:
        raise FileExistsError('Keep existing B numbers stable for saved picks')
    # Build and verify the video off the watched path before publishing the group.
    with tempfile.TemporaryDirectory(dir=TRIALS) as tmp:
        stage=Path(tmp)
        publish(stage/'auditions50.json',encoded(manifest))
        for name,data in files.items():
            publish(stage/REL/name,data)
        render(stage)
        for name,data in files.items():
            publish(LIBRARY/REL/name,data)
        publish(existing,encoded(manifest))
        publish(LIBRARY/'Auditions 50.mp4',(stage/'Auditions 50.mp4').read_bytes())
    rebuild()
    picks={f"{v['id']}-{v['attempt']}" for v in final}
    lines=['<!-- @nova: Locate every B casting trial and the corresponding selected recording. -->',
           '# B audition workshop','',
           'Open [the listening library](../../Voice%20Samples/Listen.html) for the selected takes. '
           'This folder keeps every unmastered trial, including rushed, high or inaccurate readings. '
           'The final digit after the dash identifies an attempt. The JSON beside each WAV records its source and settings.',
           '', 'B08-1 has a partial reference phrase and was excluded.','']
    for p in sorted(TRIALS.glob('B??-*.wav')):
        meta=p.with_suffix('.json')
        if sha(p.read_bytes())!=read(meta)['sha256']:
            raise ValueError(p)
        publish(ARCHIVE/p.name,p.read_bytes())
        publish(ARCHIVE/meta.name,meta.read_bytes())
        if (TRIALS/'checks'/meta.name).exists():
            publish(ARCHIVE/'checks'/meta.name,(TRIALS/'checks'/meta.name).read_bytes())
        lines.append(f"- [{p.stem}]({p.name})"+('  **Selected**' if p.stem in picks else ''))
    if (TRIALS/'similarity.json').exists():
        publish(ARCHIVE/'checks/speaker_comparisons.json',(TRIALS/'similarity.json').read_bytes())
    publish(ARCHIVE/'README.md', ('\n'.join(lines)+'\n').encode('utf8'))


if __name__=='__main__':
    main()
