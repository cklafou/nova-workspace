# Last updated: 2026-12-28 23:34:52
# @nova: Check every numbered audition against its script and publish the verified collection for the avatar player.
if __package__:
    from .cast_library import LIB, WORK, ROOT, TEXT, SOURCE, save, sha
else:
    from cast_library import LIB, WORK, ROOT, TEXT, SOURCE, save, sha
from faster_whisper import WhisperModel
import numpy as np
import soundfile as sf
import json, re, time

def words(s):
    return re.findall('[a-z]+',s.lower().replace('you do not',"you don\'t").replace('i would',"i\'d").replace('that is',"that\'s"))

def main():
    model=WhisperModel(str(ROOT/'general_tools/voice_gateway/.venv/share/nova_voice/whisper-large-v3-turbo'),
                       device='cpu',compute_type='int8',cpu_threads=6)
    rows=[]
    for i in range(1,51):
        meta=WORK/f'{i:02}.json'
        deadline=time.monotonic()+480
        while not meta.exists():
            if time.monotonic()>deadline: raise RuntimeError(f'Missing {meta}')
            time.sleep(2)
        v=json.loads(meta.read_text('utf8'))
        path=LIB/'New'/v['file']
        if sha(path)!=v['sha256']: raise ValueError(f'Changed file {path}')
        check=WORK/f'check-{i:02}.json'
        result=json.loads(check.read_text('utf8')) if check.exists() else {}
        if result.get('sha256')!=v['sha256']:
            x,sr=sf.read(path,dtype='float32')
            if sr!=24000 or x.ndim!=1 or not np.isfinite(x).all() or not .01<abs(x).max()<.99:
                raise ValueError(f'Bad waveform {path}')
            audio=np.interp(np.arange(int(len(x)*16000/sr))*sr/16000,np.arange(len(x)),x).astype('float32')
            segments,_=model.transcribe(audio,language='en',beam_size=3,condition_on_previous_text=False)
            transcript=' '.join(s.text.strip() for s in segments)
            result=dict(sha256=v['sha256'],transcript=transcript,match=words(transcript)==words(TEXT),peak=float(abs(x).max()))
            save(check,result)
        print(i,'ok' if result['match'] else result['transcript'],flush=True)
        v['check']=result
        rows.append(v)
    if len(set(v['sha256'] for v in rows))!=50: raise ValueError('Duplicate output')
    batch=dict(purpose='Nova voice auditions, December 2026',text=TEXT,source_url=SOURCE,
        context='Two Justice lines from chapter VII, with the player response omitted. Synthetic performances.',
        checks='Local Whisper transcription and waveform checks. Similar voices can still sound alike.',
        models={'Kokoro':'kokoro-onnx 0.6.1, model-files-v1.0','Qwen Base':'fd4b254389122332181a7c3db7f27e918eec64e3'},
        voices=rows)
    save(WORK/'selected.json',batch)
    save(LIB/'collection.json',batch)
    if __package__:
        from .build_voice_library import rebuild
    else:
        from build_voice_library import rebuild
    rebuild()
    print('Unique WAVs',len(rows),'matching transcripts',sum(v['check']['match'] for v in rows))
if __name__=='__main__': main()
