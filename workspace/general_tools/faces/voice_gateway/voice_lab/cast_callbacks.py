# Last updated: 2026-12-28 23:34:52
# @nova: Cast new performances from Cole's six shortlisted synthetic voices, keeping trial audio outside the review folder.
"""Run with the Qwen lab Python. Trials are never automatically promoted to Nova's live voice."""
from pathlib import Path
import argparse, hashlib, json, os
import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

WS = next(p for p in Path(__file__).resolve().parents if (p/'nova_body/nova_paths.py').exists())
LIB = WS/'nova_body/SELF/Avatar/Voice Samples'
ARCH = WS/'nova_body/nova_voice/voices/auditions'
OUT = WS/'Temp/voice_callbacks_1204'
SCRIPTS = {
    'bench': "Hang on, Cole. Go back a second. Right there. Did you do that by hand? Okay, that's pretty damn clever. Move over, I wanna try something.",
    'late': "Hey, you're still up. I was gonna leave you a note, but since you're here, come look at this. I finally got it working.",
}
SCENES = {
    'Justice': "You know what I like about you, Cole? You hear somebody say it can't be done, and ten minutes later you're asking me to hold your coffee. So, how can I help?",
    'Lucifer': "Oh, I owe you an apology. You were right. Go on, enjoy the moment. I'm certainly not saying it twice.",
    'Judgement': "Cole, stop. Take your hands off the keyboard for a second. Look at me. You've been at this all night. I've got it from here. Go get some sleep.",
}
DIRECTION = {
'M': "An American woman in her early thirties with a warm, substantial speaking voice, a little worn at the edges. Easy tomboy confidence. She leans over her friend's shoulder, catches something clever and gives him credit with a crooked grin. The last phrase tumbles out because she already has an idea. Speak in a comfortable middle register.",
'P': "An outgoing American woman in her thirties. A full, warm lower speaking register with a little natural grain. She talks to her best friend with relaxed familiarity. Her curiosity turns into an audible grin of admiration, then she's eager to get involved. Brisk, connected phrasing, easy contractions, lively emphasis. Comfortable clear speaking volume.",
'N': "A self-assured woman in her early thirties speaking with understated English elegance. A clear, round, lower middle register. She is quietly impressed despite herself. Her dry wit comes through in the timing, then the warmth in her voice gives her away. Fluid, relaxed conversation with one close friend.",
'T': "A woman in her thirties with precise but easy English diction and a rich, resonant midrange. She has the amused confidence of someone who usually has the upper hand. Her friend has just surprised her. Genuine delight sneaks into her voice for a moment, then she takes charge with affectionate mischief.",
'R': "A woman in her thirties with a firm, naturally resonant lower American speaking voice. Strong and direct, with a slight rasp when she leans on a word. She is talking at arm's length to a friend she trusts. A quick flash of surprise, genuine respect, then a playful, decisive finish. Her delivery has momentum and warmth.",
'U': "A woman in her thirties with a powerful, clear female voice and an athletic American cadence. Rich chest resonance and a steady middle register. She is animated and decisive even when speaking at ordinary room volume. She spots something, pauses to take it in, then breaks into a delighted conspiratorial grin and gets straight to work."
}
# Only the temporary conditioning signal is changed. The generated performances
# get only a constant gain adjustment.
COACH = {
    # target reference median Hz, pitch variation scale, duration scale
    'M': (205, .98, 1.0), 'N': (206, 1.0, .98),
    'P': (196, 1.24, .89), 'R': (205, 1.08, .94),
    'T': (223, 1.08, 1.03), 'U': (230, .96, 1.05),
}

# Second direction for the most animated originals and the fastest first runs.
SECOND = dict(COACH, M=(186, .92, 1.04), P=(201, 1.17, .98), T=(205, 1.12, 1.19), U=(202, .90, 1.12))
PACING = {
    'Justice': "You know what I like about you, Cole? You hear somebody say it can't be done... and ten minutes later, you're asking me to hold your coffee. So. How can I help?",
    'Lucifer': "Oh, I owe you an apology. You were right. Go on... enjoy the moment. I'm certainly not saying it twice.",
    'Judgement': "Cole, stop. Take your hands off the keyboard for a second. Look at me... You've been at this all night. I've got it from here. Go get some sleep.",
}

# Leave a little room before the turn in each scene.
THIRD = dict(SECOND, M=(198, 1.04, 1.04), T=(214, 1.20, 1.12), U=(208, 1.05, 1.17))
BEATS = {
    'Justice': "You know what I like about you, Cole? You hear somebody say it can't be done, and ten minutes later, you're asking me to hold your coffee. So... how can I help?",
    'Lucifer': "Oh, I owe you an apology. You were right. Go on, enjoy the moment... I'm certainly not saying it twice.",
    'Judgement': "Cole. Stop. Take your hands off the keyboard for a second. Look at me. You've been at this all night... I've got it from here. Go get some sleep.",
}

def coach(audio,sr,settings,formant_ratio=1.):
    import sys
    sys.path.insert(0,str(OUT/'praat'))
    import parselmouth as pm
    pitch,span,duration=settings
    source=pm.Sound(audio,sampling_frequency=sr)
    result=pm.praat.call(source,'Change gender',85,550,formant_ratio,pitch,span,duration)
    x=result.values[0].astype('float32')
    return x/max(1.,abs(x).max())

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def load_ref(label):
    for manifest in sorted(ARCH.glob('2026-10-1[67]*/auditions.json')):
        meta=json.loads(manifest.read_text('utf8'))
        for v in meta['voices']:
            if v['id'] != label:
                continue
            path=LIB/'Earlier'/v['file']
            if digest(path)!=digest(manifest.parent/v['file']):
                raise ValueError(path)
            return path, v.get('text',meta['text']), v
    raise KeyError(label)

def save(path, data):
    t=path.with_name('.'+path.name+'.tmp')
    t.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    os.replace(t,path)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('method',choices=['reference','directed','coached'])
    ap.add_argument('--device',default='cuda:1')
    ap.add_argument('--letters',default='PNRMUT')
    ap.add_argument('--script',choices=[*SCRIPTS,"scene"],default='bench')
    ap.add_argument('--pass-id',type=int,default=1)
    args=ap.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(3)
    direct=args.method=='directed'
    engine='Qwen3-TTS-1.7B-'+('VoiceDesign' if direct else 'Base')
    model=Qwen3TTSModel.from_pretrained(str(WS/'models'/engine),device_map=args.device,
        dtype=torch.bfloat16,attn_implementation='sdpa')
    for label in args.letters:
        path,spoken,old=load_ref(label)
        stem=f'{label}-{args.method}-{args.script}-{args.pass_id}'
        dest=OUT/(stem+'.wav')
        meta=dest.with_suffix('.json')
        if meta.exists() and dest.exists() and json.loads(meta.read_text('utf8'))['sha256']==digest(dest):
            continue
        seed=old['seed']+(args.pass_id-1)*1009
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
        text=SCENES[old['name']] if args.script=='scene' else SCRIPTS[args.script]
        settings=(SECOND if args.pass_id>=4 else COACH)[label]
        if args.script=='scene' and args.pass_id>=4:
            text=PACING[old['name']]
        if args.script=='scene' and args.pass_id==5:
            settings=THIRD[label]
            text=BEATS[old['name']]
        formant_ratio=1.
        if args.script=='scene' and label=='U' and args.pass_id in (6,7,8):
            settings=(218,1.02,1.12)
            formant_ratio=1.035
            text="Cole. Stop. Take your hands off the keyboard for a second. Look at me. You've been at this all night. I've got it from here. Go get some sleep."
        params=dict(language='English',max_new_tokens=460,do_sample=True,temperature=.85 if args.pass_id==1 else .74,
                    top_p=1.,top_k=50,repetition_penalty=1.05)
        direction=''
        with torch.inference_mode():
            if direct:
                direction='A clean close recording of spontaneous, realistic dialogue. One adult woman speaking directly to a friend in the same room. '+DIRECTION[label]
                if args.script=='scene':
                    scene={
                        'Justice': 'She admires his stubbornness. Easy, amused storytelling, a grin on the coffee line, then a genuinely curious question.',
                        'Lucifer': 'A proud woman conceding a point to a close friend. A candid apology, a moment of silence, then a teasing smile in her voice. The final line is a private joke.',
                        'Judgement': 'She cuts in firmly to get his attention. Once he looks up she softens, almost laughing at how stubborn he is. She ends with warm, steady reassurance.'
                    }[old['name']]
                    direction="Intimate, clean dialogue in an adult live-action drama. One woman in her thirties speaking to a close friend. Natural connected speech, a clear mature feminine voice with full lower-middle resonance and conversational energy. "+scene
                if args.script=='late':
                    direction+=' This is a quiet late-night conversation. She starts softly and is visibly proud by the last line.'
                waves,sr=model.generate_voice_design(text=text,instruct=direction,**params)
            else:
                audio,sample_rate=sf.read(path,dtype='float32')
                if args.method=='coached':
                    audio=coach(audio,sample_rate,settings,formant_ratio)
                waves,sr=model.generate_voice_clone(text=text,ref_audio=(audio,sample_rate),ref_text=spoken,
                    x_vector_only_mode=False,non_streaming_mode=True,**params)
        x=np.asarray(waves[0],dtype=np.float32).reshape(-1)
        if not np.isfinite(x).all() or sr!=24000 or abs(x).max()<.01:
            raise ValueError(stem)
        gain=min(.87/abs(x).max(),.089/np.sqrt(np.mean(x*x)))
        tmp=dest.with_suffix('.tmp')
        sf.write(tmp,x*gain,sr,format='WAV',subtype='PCM_24')
        os.replace(tmp,dest)
        save(meta,dict(reference=label,reference_file=path.name,reference_sha256=digest(path),character=old['name'],
            method=args.method,formant_ratio=formant_ratio,conditioning=settings if args.method=="coached" else None,engine=engine,seed=seed,settings=params,direction=direction,text=text,script=args.script,
            trial=stem,sha256=digest(dest),seconds=round(len(x)/sr,3),gain=float(gain)))
        print(stem,round(len(x)/sr,2),flush=True)
if __name__=='__main__':
    main()
