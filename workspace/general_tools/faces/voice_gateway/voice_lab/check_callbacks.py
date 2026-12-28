# Last updated: 2026-12-29 07:37:17
# @nova: Check the offline comparison player and the actual sound and ordering of each chapter in the exported video.
import hashlib
import json
import re
import subprocess
import wave
from pathlib import Path

import numpy as np
from imageio_ffmpeg import get_ffmpeg_exe
from build_voice_library import LIBRARY


def samples(path):
    with wave.open(str(path)) as src:
        assert (src.getnchannels(),src.getsampwidth(),src.getframerate()) == (1,3,24000)
        raw=np.frombuffer(src.readframes(src.getnframes()),dtype=np.uint8).reshape(-1,3).astype(np.int32)
        return ((raw[:,0] | raw[:,1]<<8 | raw[:,2]<<16)<<8).astype(np.float32)/2**31


def check(root=LIBRARY):
    page=(root/'Listen.html').read_text('utf8')
    catalog=json.loads(re.search(r'<script id="catalog" type="application/json">(.*?)</script>',page,re.S)[1])
    contenders=[t for t in catalog if t['group']=='Contenders']
    voices=json.loads((root/'callbacks.json').read_text('utf8'))['voices']
    assert len(voices)==6 and {v['reference'] for v in voices}==set('MNPRTU')
    assert all((root/t['path']).is_file() for t in catalog)
    movie=root/'Contenders.mp4'
    ff=get_ffmpeg_exe()
    proc=subprocess.run([ff,'-hide_banner','-i',str(movie),'-map','0:a','-map_chapters','-1','-ar','24000','-f','f32le','pipe:1'],
                        capture_output=True,check=True)
    audio=np.frombuffer(proc.stdout,dtype='<f4')
    chapters=re.findall(r'Chapter #0:\d+: start ([\d.]+), end ([\d.]+)',proc.stderr.decode(errors='replace'))
    assert len(chapters)==12,chapters
    scores=[]
    for i,v in enumerate(voices):
        t=contenders[i]
        assert t['group']=='Contenders' and t['code']==v['id'] and t['reference']==v['reference']
        assert Path(t['originalPath']).name==v['reference_file']
        for offset,key in enumerate(('originalPath','path')):
            p=root/t[key]
            assert hashlib.sha256(p.read_bytes()).hexdigest()==v['reference_sha256' if offset==0 else 'sha256']
            source=samples(p)
            if not offset:
                stop={'M':4.66,'N':4.68,'P':4.80,'R':4.72}.get(v['reference'])
                if stop:
                    source=source[:round(stop*24000)]
                    assert abs(source[-240:]).max()<.02
            # MP4 chapter times round to milliseconds. Audio boundaries are exact 24 fps frames.
            start,end=[round(float(n)*24)*1000 for n in chapters[i*2+offset]]
            heard=audio[start:start+len(source)]
            assert 0.49<(end-start-len(source))/24000<.55
            score=float(np.corrcoef(source,heard)[0,1])
            if not score>.97:
                raise ValueError(f'Check audio alignment for {p.name}, correlation {score}')
            scores.append(score)
    subprocess.run([ff,'-v','error','-xerror','-i',str(movie),'-f','null','-'],check=True)
    print(f'{len(catalog)} player entries, {len(chapters)} matching chapters, '
          f'{len(audio)/24000:.2f}s, minimum audio correlation {min(scores):.4f}')


if __name__=='__main__':
    check()
