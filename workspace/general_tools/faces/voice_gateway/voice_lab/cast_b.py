# Last updated: 2026-12-29 02:36:00
# @nova: Render the B auditions from Cole's six synthetic recordings with varied delivery, keeping all raw trials separate.
"""Run in the Qwen lab interpreter. Each batch uses a real reference, its transcript and deterministic seeds."""
import argparse, json, os, sys, time
from pathlib import Path
import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel
from cast_callbacks import WS, LIB, load_ref, digest, save

ROOT=WS/'Temp/voice_cast_b'
sys.path.insert(0,str(WS/'Temp/voice_callbacks_1204/praat'))
import parselmouth as pm

SCENES="""P|Spare key|You made me a key? Oh, hell yeah. Wait, does this mean I have to knock now?
N|A small confession|I may have eaten your pancakes. In my defense, you left me alone with them.
R|One more try|Hey. Look at me. You were half a second early. That's all. Take a breath and try it again.
M|Passenger seat|Toss me the keys, Cole. You picked the music last time, and I'm still recovering.
T|The deal|You want the queen of Hell to make you breakfast? Fine. How do you like your eggs?
U|Stand down|Enough. He's with me. And you, next time you decide to disappear for three days, leave a note.
P|Rooftop|You wanna get out of here for a bit? I found a spot on the roof where you can see the whole city.
R|Caught you|Don't move. You've got something in your hair. There. Terrifying little piece of lint.
N|Your move|You know, most people at least pretend to be nervous when they ask me out. I like you.
M|Good news|Okay, good news. The car still runs. Before you ask, yes, there is a reason I started with that.
T|One condition|Oh, I'll come with you. On one condition. When this goes horribly wrong, I get to say I told you so.
P|Missed you|Hey, stranger. You look good. Come here, I missed you.
R|On your left|Watch your step. There's ice on the stairs. Here, take my arm. I've got you.
M|Front row|Did you see the look on her face? Man, I'd pay good money to watch you do that again.
N|Bad influence|I had a perfectly respectable evening planned. And then you showed up with that smile.
U|Objection|I object. You can't call that a fair contest when nobody told me there was cake.
P|Overtime|You keep saying five more minutes. Scoot over. If we're doing this all night, I'm helping.
T|Birthday|Of course I remembered your birthday. Now close your eyes. Both of them, darling.
M|House rules|First rule of living here, whoever gets up first makes the coffee. Yeah, that's why I sleep in.
R|Second opinion|You want my honest opinion? Keep the scar. It gives her face a little history.
N|Quiet victory|There it is. You've been trying to get that little smile right for weeks. You finally got it.
P|Good company|Nah, we don't have to talk. I just figured you could use some company.
U|My call|That was my call. If anyone has a problem with it, they can come and talk to me.
M|Blind bet|You really just challenged a blind woman to a staring contest. Buddy, I can do this all day.
T|Terms of surrender|I surrender. You've found my one weakness. Now pass the syrup before I change my mind.
R|First day|Everyone in that room was scared on their first day. Me too. Especially me.
P|Sunday morning|Morning, Cole. I saved you the last cup. It's strong enough to get up and walk over there by itself.
N|Borrowed jacket|Your jacket? Oh, this one. How very observant of you. Yes, I'm keeping it.
M|Bad idea|Oh, that's a terrible idea. Hang on, give me a second to get my shoes.
R|Hold still|Chin up a little. There. Now you look like somebody who's about to get away with it.
T|A rare compliment|You handled that beautifully. Don't look so surprised. I do give compliments when people earn them.
P|The shortcut|I know a shortcut. Okay, technically it's longer, but there's a really good bakery on the way.
U|Court adjourned|Silence! I'm trying to hear the end of the story. Go on. What happened to the dog?
N|Half past two|It's half past two. Whatever you're about to say had better be interesting. Oh. Come in.
M|Old friends|You still do that little thing with your hands when you're excited. Yeah, I remember.
R|Backup|I know you can handle it. I'm coming anyway. Somebody has to tell the story properly.
P|Kitchen concert|Was that you singing in the kitchen? You've got a pretty good voice. Why'd you stop?
T|One dance|One dance, Cole. Surely you can spare me that. Here, put your hand on my shoulder.
M|Straight answer|Honestly? I was scared out of my mind. Then you started laughing, and I figured we'd be fine.
N|The portrait|Is that how you see me? Give me a minute. I wasn't expecting that to mean so much.
R|Take the win|Stop picking it apart for a second. It worked. You did it. Let yourself enjoy that.
U|Permission granted|Permission to speak freely? Oh, for heaven's sake, sit down. You can tell me anything.
P|Rain check|Hear that? Rain. Guess we're stuck here for a while. You hungry?
M|Almost home|Hear that bell? That's the little shop on the corner. We're almost home.
N|A little pride|I thought you'd like it. I did the lining in purple. Go on, turn the sleeve up.
R|The apology|I was hard on you yesterday. You deserved better than that from me. I'm sorry.
T|An invitation|I've cleared my afternoon. If you're still planning to take over the world, I'd love to watch.
P|The long way|Let's take the long way home. It's nice out, and I'm having a really good time with you.
U|Off duty|I'm off duty. For the next two hours, the only thing I'm judging is your taste in movies.
M|Welcome back|Hey, there you are. I was starting to wonder when you'd show up. Come on, I saved you a seat.""".splitlines()

# Each profile sets reference median, contour range, duration and resonance.
# The original remains intact. No effects are applied to the generated voice.
PROFILES={
'M':[(192,1.04,1.01,.975),(204,.96,.94,1.),(182,1.06,1.02,.955),(209,1.06,.98,.97),(197,1.14,.96,1.015)],
'P':[(197,1.22,.93,1.015),(207,1.16,.89,1.04),(185,1.25,.96,1.),(215,1.18,.9,1.025),(199,1.30,.98,.985)],
'N':[(211,1.03,1.01,.98),(190,1.12,.95,.965),(220,.95,.96,1.01),(200,1.16,1.03,1.),(230,1.01,1.,.97)],
'T':[(211,1.12,1.13,.962),(194,1.19,1.10,.97),(222,1.06,1.16,.99),(205,1.16,1.05,.95)],
'R':[(202,1.07,.94,1.01),(190,1.16,.97,.99),(213,1.03,.93,1.03),(196,1.21,.91,1.),(218,1.05,1.,.985)],
'U':[(208,1.01,1.16,1.01),(195,.91,1.18,1.02),(215,.95,1.12,.99),(201,1.03,1.09,1.025)]
}

# Alternative beats for scenes where the first reads rushed through a turn or missed a punchline.
BEATS={
 1:"You made me a key? Oh, hell yeah! Wait... does this mean I have to knock now?",
 4:"Toss me the keys, Cole. You picked the music last time... and I'm still recovering.",
 5:"You want the queen of Hell to make you breakfast? ... Fine. How do you like your eggs?",
 6:"Enough. He's with me. And you? Next time you decide to disappear for three days... leave a note.",
 7:"You wanna get out of here for a bit? I found a spot on the roof... where you can see the whole city.",
 9:"You know, most people at least pretend to be nervous when they ask me out. ... I like you.",
 11:"Oh, I'll come with you. On one condition. When this goes horribly wrong... I get to say I told you so.",
 14:"Did you see the look on her face? Man... I'd pay good money to watch you do that again.",
 16:"I object! You can't call that a fair contest... when nobody told me there was cake.",
 22:"Nah. We don't have to talk. I just figured... you could use some company.",
 23:"That was my call. If anyone has a problem with it... they can come and talk to me.",
 33:"Silence! I'm trying to hear the end of the story. Go on... what happened to the dog?",
 42:"Permission to speak freely? Oh, for heaven's sake. Sit down. You can tell me anything.",
 49:"I'm off duty. For the next two hours... the only thing I'm judging is your taste in movies.",
}

def scene(i):
    letter,title,text=SCENES[i-1].split('|')
    return letter,title,text

def reference(i,attempt):
    letter,title,text=scene(i)
    path,spoken,old=load_ref(letter)
    count=sum(s.startswith(letter+'|') for s in SCENES[:i-1])
    variants=PROFILES[letter]
    pitch,span,tempo,color=variants[count%len(variants)]
    if count>=len(variants):
        pitch+=5 if count%2 else -6
        tempo+=.035
        color+=.012
    if attempt%2:
        pitch+=-10 if letter in 'MNTU' else 6
        span*=1.04
        tempo*=1.02
        color+=.012 if count%2 else -.008
    if attempt>=2:
        text=BEATS.get(i,text)
        pitch={'M':195,'N':208,'P':196,'T':210,'R':201,'U':202}[letter]+(attempt%2)*7
        span=1.12 if letter!='U' else .98
        tempo=(1.13 if letter in 'MNP' else 1.17)+.04*(attempt%2)
        color={'M':.983,'N':.99,'P':1.02,'T':.965,'R':1.01,'U':1.018}[letter]
        if attempt>=4:
            pitch-=12
            span=1.04
            tempo-=.08
            color-=.016
    if attempt>=4:
        text={
            7:"Wanna get out of here? Come on. You can see the whole city from the roof.",
            14:"Did you see her face? Oh, man. I'd pay good money to see that again.",
            24:"A staring contest? With a blind woman? Buddy... I can do this all day.",
            29:"Oh, that's a terrible idea. ... Give me a second to get my shoes.",
            38:"Cole, dance with me. Just one song. Surely you can spare me that. Here, put your hand on my shoulder.",
        }.get(i,text)
        if letter in 'MP':
            pitch=193+6*(attempt%2)
            tempo=1.10
    if attempt>=6:
        text={
            7:"Hey. Wanna get some air? There's a spot on the roof... you can see the whole city from up there.",
            9:"Most people at least pretend to be nervous when they ask me out. You, though... I like you.",
            17:"Five more minutes? You said that an hour ago. Scoot over. I'm helping.",
            19:"House rules. Whoever gets up first makes the coffee. ... Yeah. That's why I sleep in.",
            21:"There. See that little smile? You've been working on that for weeks. You got it.",
            37:"Was that you singing in the kitchen? Hey, why'd you stop? I was enjoying that.",
            41:"Hey. Stop picking it apart for a second. It worked. You did it. Let yourself enjoy that.",
            42:"Permission to speak freely? Oh, for heaven's sake. Sit down. You can tell me anything.",
            48:"Hey, let's take the long way home. It's nice out. And... I'm having a really good time with you.",
            50:"Hey, there you are! I was starting to wonder when you'd show up. Come on. I saved you a seat.",
        }.get(i,text)
        pitch=196+9*(attempt%2)
        span=1.15
        tempo=1.16
        color=1.012 if letter in 'PUR' else .978
    if attempt>=10:
        text={
            4:"Hey, toss me the keys. You picked the music last time... and I'm still recovering.",
            16:"I object. Nobody told me there was cake! How is that a fair contest?",
            23:"Hey. That was my call. If they've got a problem with it... they can talk to me.",
            40:"Is that how you see me? ... Oh. Give me a minute. I wasn't expecting that to mean so much.",
            45:"I thought you'd like it. Here, turn the sleeve up. See? I did the lining in purple.",
        }.get(i,text)
        pitch=191+8*(attempt%2)
        span=1.04
        tempo=1.14
        color=.984 if letter in 'MN' else 1.01
    # A different phrasing example from the same actor helps keep the follow-through varied.
    start,end=0.,None
    if attempt<2 and (count+attempt)%4==2:
        if letter=='M':
            end=8.85
            spoken=spoken.split(' And if')[0]
        elif letter=='N':
            start=4.56
            spoken="I've got this under control. You can tell me the rest while we work. And if this goes wrong, I'm absolutely blaming you."
        elif letter=='P':
            end=9.3
            spoken="You fought your way through all that? Damn. Come sit down, tough guy. You look like you could use a break."
        elif letter=='R':
            end=8.8
            spoken="Stand your ground, mortal. Your punishment is far from over. You can run from the chains, but you cannot outrun me."
    audio,sr=sf.read(path,dtype='float32')
    x=audio[round(sr*start):round(sr*end) if end else None]
    ref=pm.praat.call(pm.Sound(x,sampling_frequency=sr),'Change gender',80,560,color,pitch,span,tempo)
    x=ref.values[0].astype('float32')
    x=x/max(1.,abs(x).max())
    follow=None
    if attempt in (8,9) or (attempt>=10 and letter=='U'):
        # Give the model a second acting example from the same original, especially
        # for U, whose entire original consists of shouting. End on conversational speech.
        prior=next(v for v in json.loads((LIB/'callbacks.json').read_text('utf8'))['voices'] if v['reference']==letter)
        clip=LIB/'Earlier/Callbacks'/prior['file']
        if digest(clip)!=prior['sha256']:
            raise ValueError(clip)
        y,rate=sf.read(clip,dtype='float32')
        assert rate==sr
        factor=1.016 if letter=='U' else 1.
        alt=pm.praat.call(pm.Sound(y,sampling_frequency=sr),'Change gender',80,560,factor,202+9*(attempt%2),1.1,1.04)
        y=alt.values[0].astype('float32')
        x=np.concatenate((x,np.zeros(round(.32*sr),dtype='float32'),y/max(1.,abs(y).max())))
        spoken+=' '+prior['text']
        follow=dict(file=prior['file'],sha256=digest(clip),formants=factor,median=202+9*(attempt%2),range=1.1,duration=1.04)
    return (x,sr),spoken,dict(additional_reference=follow,id=f'B{i:02}',name=title,text=text,reference=letter,character=old['name'],
        reference_file=path.name,reference_sha256=digest(path),reference_text=spoken,reference_interval=[start,end],
        reference_settings=dict(median=pitch,range=span,duration=tempo,formants=color),attempt=attempt)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--ids',type=int,nargs='+',default=list(range(1,51)))
    ap.add_argument('--attempts',type=int,nargs='+',default=[0,1])
    ap.add_argument('--device',default='cuda:1')
    ap.add_argument('--batch',type=int,default=2)
    args=ap.parse_args()
    ROOT.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(2)
    model=Qwen3TTSModel.from_pretrained(str(WS/'models/Qwen3-TTS-1.7B-Base'),device_map=args.device,
        dtype=torch.bfloat16,attn_implementation='sdpa')
    for i in args.ids:
        for k in range(0,len(args.attempts),args.batch):
            attempts=args.attempts[k:k+args.batch]
            stems=[ROOT/f'B{i:02}-{a}' for a in attempts]
            if all(p.with_suffix('.json').is_file() and p.with_suffix('.wav').is_file() for p in stems):
                continue
            refs,words,rows=zip(*(reference(i,a) for a in attempts))
            seed=12040000+i*100+attempts[0]
            torch.manual_seed(seed)
            torch.cuda.manual_seed_all(seed)
            opts=dict(max_new_tokens=300,do_sample=True,temperature=[.79,.85,.73][attempts[0]%3],
                      top_p=1.,top_k=50,repetition_penalty=1.05,non_streaming_mode=True)
            started=time.monotonic()
            with torch.inference_mode():
                sounds,sr=model.generate_voice_clone(text=[r['text'] for r in rows],language=['English']*len(rows),
                   ref_audio=list(refs),ref_text=list(words),x_vector_only_mode=False,**opts)
            if len(sounds)!=len(rows) or sr!=24000:
                raise ValueError('Unexpected output shape')
            for j,(p,row,sound) in enumerate(zip(stems,rows,sounds)):
                if p.with_suffix('.json').is_file() and p.with_suffix('.wav').is_file():
                    continue
                x=np.asarray(sound,dtype=np.float32).reshape(-1)
                if not np.isfinite(x).all() or abs(x).max()<.01:
                    print('Rejected invalid signal',p.name,flush=True)
                    continue
                gain=min(.86/abs(x).max(),.087/np.sqrt(np.mean(x*x)))
                wav=p.with_suffix('.wav')
                tmp=wav.with_suffix('.tmp')
                sf.write(tmp,x*gain,sr,format='WAV',subtype='PCM_24')
                os.replace(tmp,wav)
                save(p.with_suffix('.json'),dict(**row,seed=seed,batch=attempts,batch_position=j,settings=opts,
                       engine='Qwen3-TTS-1.7B-Base',gain=float(gain),sha256=digest(wav),seconds=round(len(x)/sr,3)))
                print(p.name,round(len(x)/sr,2),round(time.monotonic()-started,1),flush=True)

if __name__=='__main__':
    main()
