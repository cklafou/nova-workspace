# Last updated: 2026-12-28 23:34:52
# @nova: Screen B auditions for script errors, signal faults, pace, pitch excursions and predicted speech quality.
import argparse, hashlib, json, os, re, sys, time
from pathlib import Path
import numpy as np
import soundfile as sf
import onnxruntime as ort
from scipy.signal import resample_poly
from faster_whisper import WhisperModel

WS=next(p for p in Path(__file__).resolve().parents if (p/'nova_body/nova_paths.py').exists())
ROOT=WS/'Temp/voice_cast_b'
sys.path.insert(0,str(WS/'Temp/voice_callbacks_1204/praat'))
import parselmouth as pm

def words(s):
    s=s.lower().replace('’',"'")
    for a,b in [('wanna','want to'),('gonna','going to'),('all right','alright'),('five','5'),('ten','10'),('two','2'),('three','3'),('one','1')]:
        s=re.sub(r'\b'+a+r'\b',b,s)
    return re.findall('[a-z0-9]+',s.replace("'",""))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--idle',type=int,default=0,help='Keep checking newly rendered files for this many idle seconds')
    ap.add_argument('--gpu',type=int,help='Optional CUDA device for Whisper')
    args=ap.parse_args()
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=3
    opts.inter_op_num_threads=1
    mos=ort.InferenceSession(str(WS/'models/UTMOS22/utmos22_strong.onnx'),opts,providers=['CPUExecutionProvider'])
    asr=WhisperModel(str(WS/'general_tools/voice_gateway/.venv/share/nova_voice/whisper-large-v3-turbo'),
                     device='cpu' if args.gpu is None else 'cuda',device_index=args.gpu or 0,
                     compute_type='int8' if args.gpu is None else 'float16',cpu_threads=5)
    checks=ROOT/'checks'
    checks.mkdir(exist_ok=True)
    last=time.monotonic()
    while True:
        ran=False
        for meta in sorted(ROOT.glob('B??-*.json'),reverse=args.gpu is not None):
            v=json.loads(meta.read_text('utf8'))
            target=checks/meta.name
            if target.exists() and json.loads(target.read_text('utf8'))['sha']==v['sha256']:
                continue
            wav=meta.with_suffix('.wav')
            assert hashlib.sha256(wav.read_bytes()).hexdigest()==v['sha256']
            x,sr=sf.read(wav,dtype='float32')
            assert sr==24000 and x.ndim==1 and np.isfinite(x).all() and .01<abs(x).max()<.99
            a=resample_poly(x,2,3).astype('float32')
            score=float(mos.run(None,{'wave':a[None,:]})[0].reshape(-1)[0])
            pitch=pm.Sound(x,sampling_frequency=sr).to_pitch(pitch_floor=78,pitch_ceiling=570)
            voiced=pitch.selected_array['frequency']
            voiced=voiced[voiced>0]
            f=np.percentile(voiced,[10,50,90,98]).round().astype(int).tolist() if len(voiced) else [0]*4
            segs,_=asr.transcribe(a,language='en',beam_size=3,condition_on_previous_text=False,word_timestamps=True)
            w=[word for seg in segs for word in seg.words]
            transcript=''.join(z.word for z in w).strip()
            match=words(transcript)==words(v['text'])
            energy=np.sqrt((x[:len(x)//240*240].reshape(-1,240)**2).mean(1))
            active=np.flatnonzero(energy>.006)
            lead=active[0]/100
            tail=(len(energy)-active[-1]-1)/100
            speed=60*len(words(v['text']))/max(.1,len(x)/sr-lead-tail)
            r=dict(sha=v['sha256'],asr_device='cpu' if args.gpu is None else 'cuda',transcript=transcript,match=match,mos=round(score,3),pitch=f,
                   wpm=round(speed),lead=float(lead),tail=float(tail),gap=round(max([0.]+[b.start-a.end for a,b in zip(w,w[1:])]),2),
                   confidence=round(float(np.mean([z.probability for z in w])) if w else 0.,3))
            pending=target.with_suffix(f'.{os.getpid()}.tmp')
            pending.write_text(json.dumps(r,indent=2)+'\n',encoding='utf8')
            os.replace(pending,target)
            print(meta.stem,r['mos'],f,r['wpm'],'ok' if match else transcript,flush=True)
            ran=True
            last=time.monotonic()
        if not ran:
            if time.monotonic()-last>=args.idle or (ROOT/'finish_checks.flag').exists():
                return
            time.sleep(3)

if __name__=='__main__':
    main()
