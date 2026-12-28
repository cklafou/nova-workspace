# Last updated: 2026-12-29 03:36:17
# @nova: Check trial speech against the selected recordings, with separate local transcription, acoustic and audio review passes.
from pathlib import Path
import argparse, hashlib, json, os, time
import numpy as np
import soundfile as sf

WS=next(p for p in Path(__file__).resolve().parents if (p/'nova_body/nova_paths.py').exists())
LIB=WS/'nova_body/SELF/Avatar/Voice Samples'
OUT=WS/'Temp/voice_callbacks_1204'

def save(p,data):
    pending=p.with_suffix('.tmp')
    pending.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf8')
    for attempt in range(8):
        try:
            os.replace(pending,p)
            break
        except PermissionError:
            if attempt==7:
                raise
            time.sleep(.05 * (attempt+1))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('mode',choices=['asr','match','listen','delivery'])
    ap.add_argument('--device',default='cuda:1')
    ap.add_argument('--include',default='*')
    args=ap.parse_args()
    refs={k:next((LIB/'Earlier').glob(k+'_*.wav')) for k in 'MNPRTU'}
    paths=[*refs.values(),*sorted(OUT.glob(args.include+'.wav'))]
    target=OUT/(args.mode+'.json')
    report=json.loads(target.read_text('utf8')) if target.exists() else {}
    if args.mode=='asr':
        from faster_whisper import WhisperModel
        asr=WhisperModel(str(WS/'general_tools/voice_gateway/.venv/share/nova_voice/whisper-large-v3-turbo'),
                         device='cpu',compute_type='int8',cpu_threads=5)
    elif args.mode=='match':
        import librosa,torch
        from qwen_tts import Qwen3TTSModel
        model=Qwen3TTSModel.from_pretrained(str(WS/'models/Qwen3-TTS-1.7B-Base'),device_map=args.device,
              dtype=torch.bfloat16,attn_implementation='sdpa')
        def embedding(p):
            x,sr=sf.read(p,dtype='float32')
            v=model.create_voice_clone_prompt(ref_audio=(x,sr),x_vector_only_mode=True)[0].ref_spk_embedding
            a=v.float().detach().cpu().numpy().flatten()
            return a/np.linalg.norm(a)
        vectors={k:embedding(p) for k,p in refs.items()}
    else:
        import torch,librosa
        from transformers import Qwen2_5OmniProcessor,Qwen2_5OmniConfig,Qwen2_5OmniThinkerForConditionalGeneration
        root=WS/'models/Qwen2.5-Omni-3B'
        proc=Qwen2_5OmniProcessor.from_pretrained(root)
        cfg=Qwen2_5OmniConfig.from_pretrained(root).thinker_config
        model,info=Qwen2_5OmniThinkerForConditionalGeneration.from_pretrained(root,config=cfg,device_map=args.device,
              dtype=torch.bfloat16,attn_implementation='sdpa',output_loading_info=True)
        if info['missing_keys'] or info['mismatched_keys']:
            raise RuntimeError(f"Audio reviewer loading error {info['missing_keys'][:3]} {info['mismatched_keys'][:3]}")
        model.eval()
    for p in paths:
        key=p.stem
        sha=hashlib.sha256(p.read_bytes()).hexdigest()
        if report.get(key,{}).get('sha')==sha:
            continue
        x,sr=sf.read(p,dtype='float32')
        assert sr==24000 and x.ndim==1 and np.isfinite(x).all() and .01<abs(x).max()<.999
        r=dict(sha=sha,seconds=round(len(x)/sr,2))
        if args.mode=='asr':
            a=np.interp(np.arange(int(len(x)*16000/sr))*sr/16000,np.arange(len(x)),x).astype('float32')
            segs,_=asr.transcribe(a,language='en',beam_size=4,condition_on_previous_text=False,word_timestamps=True)
            words=[w for s in segs for w in s.words]
            r.update(transcript=''.join(w.word for w in words).strip(),pauses=[(w.word.strip(),round(b.start-w.end,2)) for w,b in zip(words,words[1:]) if b.start-w.end>.3])
        elif args.mode=='match':
            a=librosa.resample(x,orig_sr=sr,target_sr=16000)
            f,v,q=librosa.pyin(a,sr=16000,fmin=75,fmax=550,frame_length=2048,hop_length=256,resolution=.2,n_thresholds=50)
            a=f[v & (q>=.35) & np.isfinite(f)]
            z=embedding(p)
            r.update(pitch=np.round(np.percentile(a,[10,50,90])).astype(int).tolist() if len(a) else [],
                     similarity={k:round(float(z@emb),3) for k,emb in vectors.items()})
        else:
            prompt='Describe the actual sound of this English speaking voice for a casting director. In three short sentences describe pitch, resonance, energy, emotional delivery and any unnatural phrasing or artifacts you can hear. Be specific and avoid guessing identity or intent.'
            if args.mode=='delivery':
                prompt='First transcribe the words you hear. Then identify the most emphasized word or phrase and describe how the voice changes from the beginning to the end. Does it sound shouted, high and animated, flat, hushed or conversational? Name any specific awkward sounds. Keep it brief.'
            msgs=[dict(role='system',content=[dict(type='text',text='You are Qwen, a virtual human developed by the Qwen Team, Alibaba Group, capable of perceiving auditory and visual inputs, as well as generating text and speech.')]),dict(role='user',content=[dict(type='audio',audio=str(p)),dict(type='text',text=prompt)])]
            text=proc.apply_chat_template(msgs,tokenize=False,add_generation_prompt=True)
            a=librosa.resample(x,orig_sr=sr,target_sr=16000)
            inputs=proc(text=[text],audio=[a],sampling_rate=16000,return_tensors='pt',padding=True)
            inputs={k:t.to(device=args.device,dtype=torch.bfloat16 if t.is_floating_point() else t.dtype) for k,t in inputs.items()}
            with torch.inference_mode():
                out=model.generate(**inputs,max_new_tokens=125,do_sample=False,
                                   eos_token_id=proc.tokenizer.convert_tokens_to_ids('<|im_end|>'))
            r['impression']=proc.batch_decode(out[:,inputs['input_ids'].shape[1]:],skip_special_tokens=True)[0].split('\nHuman:')[0]
        report[key]=r
        save(target,report)
        print(key,{k:v for k,v in r.items() if k!='sha'},flush=True)
if __name__=='__main__':
    main()
