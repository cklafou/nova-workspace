# Last updated: 2026-12-29 01:35:45
# @nova: Render reproducible Nova auditions from Kokoro voice mixtures and earlier synthetic references with Qwen Base.
from pathlib import Path
from dataclasses import replace
import argparse, hashlib, json, os, re
import numpy as np
import soundfile as sf

ROOT = next(p for p in Path(__file__).resolve().parents if (p/'nova_body/nova_paths.py').exists())
OLD = ROOT/'nova_body/nova_voice/voices/auditions'
LIB = ROOT/'nova_body/SELF/Avatar/Voice Samples'
WORK = ROOT/'Temp/voice50'
TEXT = "Yo, did you just solve that puzzle? That's awesome! You don't have to ask me. I'd never miss a party."
SOURCE = 'https://gist.github.com/kietietv/63e420bd2b613989553cb1517852b781'
def save(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name+'.tmp')
    tmp.write_text(json.dumps(value,indent=2)+'\n',encoding='utf8')
    os.replace(tmp,p)
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def emit(i,name,desc,wav,sr,**settings):
    x=np.asarray(wav,dtype=np.float32).flatten()
    assert sr==24000 and 3<len(x)/sr<18 and np.isfinite(x).all()
    rms=float(np.sqrt(np.mean(x*x)))
    assert rms>.001
    gain=min(.84/float(abs(x).max()),.089/rms)
    file=f'{i:02}_'+re.sub('[^A-Za-z0-9]+','_',name).strip('_')+'.wav'
    p=LIB/'New'/file
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_name(file+'.tmp')
    sf.write(tmp,x*gain,sr,format='WAV',subtype='PCM_24')
    os.replace(tmp,p)
    save(WORK/f'{i:02}.json',dict(id=f'{i:02}',name=name,file=file,description=desc,
        seconds=round(len(x)/sr,3),text=TEXT,source_url=SOURCE,sha256=sha(p),gain=gain,**settings))
    print(file,round(len(x)/sr,2),flush=True)

def kokoro(only):
    from kokoro_onnx import Kokoro
    import onnxruntime as ort
    folder=ROOT/'models/Kokoro-82M'
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=4
    session=ort.InferenceSession(str(folder/'kokoro-v1.0.onnx'),opts,providers=['CPUExecutionProvider'])
    model=Kokoro.from_session(session,str(folder/'voices-v1.0.bin'))
    names='af_kore af_river af_jessica af_aoede af_sarah af_alloy af_heart af_nova af_bella af_sky af_nicole bf_emma bf_alice bf_isabella bf_lily'.split()
    pairs=[(0,1),(2,3),(4,0),(1,5),(0,6),(2,7),(3,8),(1,9),(4,10),(5,2),
           (0,11),(1,12),(2,13),(3,14),(11,12),(13,14),(11,4),(12,5),(13,6),(14,7),
           (5,8),(3,9),(2,10),(7,0),(6,1)]
    casts=[{k:1.} for k in names]+[{names[a]:.6,names[b]:.4} for a,b in pairs]
    for i,mix in enumerate(casts,1):
        if only and i not in only: continue
        style=sum(model.get_voice_style(k)*v for k,v in mix.items())
        lang='en-gb' if next(iter(mix)).startswith('bf') else 'en-us'
        name=' + '.join(k[3:].title() for k in mix)
        wav,sr=model.create(TEXT,voice=style,speed=1.02,lang=lang)
        emit(i,name,'Kokoro '+('blend' if len(mix)>1 else 'single voice')+' · '+lang,
             wav,sr,engine='Kokoro 1.0',mix=mix,language=lang,speed=1.02)

def qwen(only,seed_offset):
    import torch
    from qwen_tts import Qwen3TTSModel
    torch.set_num_threads(4)
    model=Qwen3TTSModel.from_pretrained(str(ROOT/'models/Qwen3-TTS-1.7B-Base'),device_map='cuda:1',
        dtype=torch.bfloat16,attn_implementation='sdpa')
    refs={}
    for label in 'GHTU':
        d=OLD/('2026-10-15' if label in 'GH' else '2026-10-17_HelltakerCanon')
        data=json.loads((d/'auditions.json').read_text('utf8'))
        v=next(v for v in data['voices'] if v['id']==label)
        p=d/'originals'/v['file']
        x,sr=sf.read(p,dtype='float32')
        prompt=model.create_voice_clone_prompt(ref_audio=(x,sr),ref_text=v.get('text',data['text']))[0]
        refs[label]=(prompt,sha(p))
    for i,labels in enumerate(['G','H','T','U','GH','GT','GU','HT','HU','TU'],41):
        if only and i not in only: continue
        base=refs[labels[0]][0]
        if len(labels)>1:
            # Interpolate only speaker vectors. Remove the exemplar codes and transcript
            # so neither source's spoken content is treated as the mixture's performance.
            emb=sum(refs[k][0].ref_spk_embedding.float() for k in labels)/len(labels)
            emb=torch.nn.functional.normalize(emb,dim=-1)*base.ref_spk_embedding.float().norm()
            base=replace(base,ref_spk_embedding=emb.to(base.ref_spk_embedding),ref_code=None,
                         ref_text=None,x_vector_only_mode=True,icl_mode=False)
        seed=120300+i+seed_offset
        torch.manual_seed(seed)
        with torch.inference_mode():
            wavs,sr=model.generate_voice_clone(text=TEXT,language='English',voice_clone_prompt=[base],
              non_streaming_mode=True,max_new_tokens=320,temperature=.8,top_p=1.,top_k=50,repetition_penalty=1.05)
        emit(i,'Reference '+' + '.join(labels),'Qwen Base · '+('experimental speaker blend' if len(labels)>1 else 'audio reference'),
             wavs[0],sr,engine='Qwen3-TTS 1.7B Base',references={k:refs[k][1] for k in labels},seed=seed)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('engine',choices=['kokoro','qwen'])
    parser.add_argument('--only',nargs='+',type=int)
    parser.add_argument('--seed-offset',type=int,default=0)
    args=parser.parse_args()
    if args.engine=='kokoro': kokoro(args.only)
    else: qwen(args.only,args.seed_offset)
