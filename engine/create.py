"""Render a private song from an app request. Only the final audio is retained."""
from pathlib import Path
import json,os,sys,subprocess,tempfile,shutil,re
from quickjob import plan,profiles,root
sys.path.insert(0,str(root/'Singing'))
from profiles import install
os.environ.update(HF_HUB_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',PYTHONUTF8='1')
dst=Path(sys.argv[1]).resolve()
def status(text):
    print(text,flush=True)
    (dst/'progress.txt').write_text(text,encoding='utf8')
def run(msg,script,*args):
    status(msg)
    subprocess.run([sys.executable,'-u',str(root/script),*map(str,args)],check=True,cwd=root)
def save(x):
    import numpy as np,soundfile as sf,lameenc
    from scipy.signal import resample_poly
    if not np.isfinite(x).all() or x.std()<.0001:raise ValueError('No audio')
    x=x.astype('float32')
    x[:480]*=np.linspace(0,1,480)[:,None]
    x[-2400:]*=np.linspace(1,0,2400)[:,None]
    peak=max(np.max(abs(resample_poly(x[i:i+480000],2,1,axis=0))) for i in range(0,len(x),480000))
    x*=min(.84/peak,.16/x.std())
    sf.write(dst/'song.wav',x,48000,subtype='PCM_16')
    enc=lameenc.Encoder()
    enc.set_bit_rate(256)
    enc.set_in_sample_rate(48000)
    enc.set_channels(2)
    enc.set_quality(2)
    with (dst/'song.mp3').open('wb') as f:
        for i in range(0,len(x),48000):
            f.write(enc.encode((x[i:i+48000]*32767).astype('<i2').tobytes()))
        f.write(enc.flush())
    (dst/'complete').touch()
def generate(work):
    import numpy as np,soundfile as sf
    from scipy.signal import resample_poly
    from polish import polish
    prompt=(dst/'prompt.txt').read_text(encoding='utf-8-sig').strip()
    voice=(dst/'voice.txt').read_text(encoding='utf-8-sig').strip()
    secs=int((dst/'seconds.txt').read_text(encoding='utf-8-sig'))
    job=plan(prompt,voice,secs)
    job['style']=re.sub(r'(?i)\b(?:sung by|vocals by|singer|voice of|use)\s*[:=]?\s*(?:ivy|reed|miles|kai|luz|june)\b|\b\d+(?:\.\d+)?\s*[- ]?\s*(?:minutes?|mins?|seconds?|secs?)\b','',prompt)
    path=work/'song.json'
    path.write_text(json.dumps(job))
    if job['singer']:
        run('Writing lyrics','write_song.py',path)
        job=json.loads(path.read_text())
        shutil.copyfile(work/'Lyrics.txt',dst/'lyrics.txt')
    shutil.copyfile(path,dst/'song.json')
    run('Composing and recording','render.py',path)
    raw=next(work.glob('Take *.wav'))
    x,r=sf.read(raw,dtype='float32',always_2d=True)
    assert r==48000
    if job['singer'] and not (root/'Singers'/job['singer']/'SoulX.json').is_file():
        (dst/'guide.txt').write_text('Song ready with a style-based voice. Vocal identity can vary between songs.')
    elif job['singer']:
        try:
            run('Separating the backing track','separate.py',raw)
            stems=work/(raw.stem+' stems')
            score=work/'Score'
            score.mkdir()
            (score/'score.json').write_text(json.dumps(dict(lyrics=job['lyrics'],target=dict(audio=str(stems/'vocals.wav')))))
            run('Matching the words to the melody','Singing/align.py',score)
            install(score,job['singer'])
            info=json.loads((score/'score.json').read_text())
            info['natural']=True
            (score/'score.json').write_text(json.dumps(info))
            run('Recording '+job['singer'].split()[0]+' on lead vocals','Singing/sing.py',score,'score')
            v,r=sf.read(score/'score.wav',dtype='float32')
            assert r==24000
            for seg in json.loads((score/'target.json').read_text()):
                for word,a,b,_ in seg['words']:
                    if word=='<SP>' and b-a>=7:
                        rest=v[(seg['start']+a)*480:(seg['start']+b)*480]
                        n=min(1400,len(rest)//2)
                        if n:
                            rest[:n]*=np.linspace(1,.085,n)
                            rest[n:-n]*=.085
                            rest[-n:]*=np.linspace(.085,1,n)
            v=resample_poly(polish(v,24000),2,1).astype('float32')[:len(x)]
            v=np.pad(v,(0,len(x)-len(v)))
            old=sf.read(stems/'vocals.wav',dtype='float32')[0]
            if v.std()<.0001 or old.std()<.0001:raise ValueError('Weak lead')
            v*=min(.85/np.max(abs(v)),1.08*old.std()/v.std())
            x=sf.read(stems/'instrumental.wav',dtype='float32')[0]+v[:,None]
        except Exception:
            import traceback
            traceback.print_exc()
            (dst/'guide.txt').write_text('The detailed vocal pass failed. This is the first mix with the voice reference.')
    status('Preparing WAV and MP3')
    save(x)
    status('Ready')
if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=dst,prefix='work-') as temp:
        generate(Path(temp))
