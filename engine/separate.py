from pathlib import Path
import os,sys
root=Path(__file__).resolve().parent
assets=root/'models'
os.environ.update(HF_HOME=str(assets/'hf'),HF_HUB_OFFLINE='1')
import torch,numpy as np,soundfile as sf
from demucs.pretrained import get_model
from demucs.apply import apply_model
from scipy.signal import resample_poly
from math import gcd
m=get_model('htdemucs').eval()
for name in sys.argv[1:]:
    path=Path(name)
    folder=path.parent/(path.stem+' stems')
    folder.mkdir(exist_ok=False)
    x,r=sf.read(path,dtype='float32',always_2d=True)
    if x.shape[1]==1:x=np.repeat(x,2,axis=1)
    if x.shape[1]!=2:raise ValueError('Choose mono or stereo audio')
    g=gcd(r,m.samplerate)
    a=resample_poly(x,m.samplerate//g,r//g,axis=0)
    t=torch.from_numpy(a.T.copy())
    mu=t.mean()
    sd=t.std().clamp_min(1e-6)
    with torch.inference_mode():
        stems=apply_model(m,((t-mu)/sd)[None],device='cuda',shifts=0,overlap=.25,progress=True)[0].cpu()*sd+mu/len(m.sources)
    remaining=x.copy()
    def save(k,v):
        sf.write(folder/(k+'.wav'),v,r,subtype='FLOAT')
    for k,v in zip(m.sources,stems):
        if k=='other':continue
        y=resample_poly(v.numpy().T,r//g,m.samplerate//g,axis=0)[:len(x)]
        save(k,y)
        remaining-=y
        if k=='vocals':save('instrumental',x-y)
    save('other',remaining)
    total=sum(sf.read(folder/(k+'.wav'))[0] for k in m.sources)
    error=np.max(np.abs(total-x))
    print('Stem sum error',error)
    assert error<1e-5
