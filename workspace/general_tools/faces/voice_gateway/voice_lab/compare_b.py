# Last updated: 2026-12-28 22:34:42
# @nova: Compare each B render to its original recording in Qwen's speaker space and flag unusually large departures.
"""This diagnostic is relative to this cast. It cannot predict acting quality or human preference."""
import argparse, json, time
import numpy as np
import soundfile as sf
import torch
from safetensors import safe_open
from qwen_tts.core.models.configuration_qwen3_tts import Qwen3TTSSpeakerEncoderConfig
from qwen_tts.core.models.modeling_qwen3_tts import Qwen3TTSSpeakerEncoder, mel_spectrogram
from cast_b import ROOT
from cast_callbacks import WS, load_ref, save, digest


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--device',default='cpu')
    ap.add_argument('--idle',type=int,default=0)
    args=ap.parse_args()
    torch.set_num_threads(3)
    root=WS/'models/Qwen3-TTS-1.7B-Base'
    config=json.loads((root/'config.json').read_text('utf8'))['speaker_encoder_config']
    model=Qwen3TTSSpeakerEncoder(Qwen3TTSSpeakerEncoderConfig(**config))
    with safe_open(str(root/'model.safetensors'),framework='pt',device='cpu') as f:
        model.load_state_dict({k.removeprefix('speaker_encoder.'):f.get_tensor(k)
                               for k in f.keys() if k.startswith('speaker_encoder.')})
    model.to(args.device).eval()

    @torch.inference_mode()
    def vector(path):
        audio,sr=sf.read(path,dtype='float32')
        assert sr==24000
        mel=mel_spectrogram(torch.from_numpy(audio)[None],n_fft=1024,num_mels=128,sampling_rate=sr,
                            hop_size=256,win_size=1024,fmin=0,fmax=12000).transpose(1,2)
        x=model(mel.to(args.device))[0].float().cpu().numpy().flatten()
        return x/np.linalg.norm(x)

    refs={k:vector(load_ref(k)[0]) for k in 'MNPRTU'}
    center=np.mean(list(refs.values()),axis=0)
    def unit(v):
        return (v-center)/np.linalg.norm(v-center)
    target=ROOT/'similarity.json'
    results=json.loads(target.read_text('utf8')) if target.exists() else {}
    last=time.monotonic()
    while True:
        for meta in sorted(ROOT.glob('B??-*.json')):
            v=json.loads(meta.read_text('utf8'))
            if results.get(meta.stem,{}).get('sha')==v['sha256']:
                continue
            wav=meta.with_suffix('.wav')
            if digest(wav)!=v['sha256']:
                raise ValueError(meta)
            x=vector(wav)
            scores={k:round(float(unit(x)@unit(y)),4) for k,y in refs.items()}
            results[meta.stem]=dict(sha=v['sha256'],scores=scores,nearest=max(scores,key=scores.get))
            save(target,results)
            last=time.monotonic()
        if time.monotonic()-last>=args.idle or (ROOT/'finish_checks.flag').exists():
            break
        time.sleep(4)
    print(len(results),'takes compared')


if __name__=='__main__':
    main()
