from pathlib import Path
import sys,os,json,types,datetime
root=Path(__file__).resolve().parent
assets=root/'models'
sys.path.insert(0,str(assets/'lib'))
os.environ.update(HF_HUB_OFFLINE='1',HF_HOME=str(assets/'hf'),HF_HUB_DISABLE_TELEMETRY='1')
import huggingface_hub.utils as hub,httpx
hub.httpx=httpx
import torch, soundfile as sf,numpy as np
from diffusers import AceStepPipeline
from phrasing import delivery, link_short_lines

def stereo(path):
    from scipy.signal import resample_poly
    import math
    x,r=sf.read(path,always_2d=True,dtype='float32')
    if len(x)<r or not np.isfinite(x).all() or np.max(np.abs(x))<.001:
        raise ValueError('Choose a non-silent audio clip at least one second long')
    g=math.gcd(r,48000)
    x=resample_poly(x,48000//g,r//g,axis=0) if r!=48000 else x
    return np.repeat(x,2,axis=1) if x.shape[1]==1 else x[:,:2]

def render(job,out):
    model=assets/'ace'
    p=AceStepPipeline.from_pretrained(str(model),torch_dtype=torch.bfloat16,local_files_only=True)
    s=torch.load(model/'silence_latent.pt',map_location='cpu',weights_only=True)
    p.condition_encoder.silence_latent=(s if s.shape[-1]==64 else s.transpose(1,2)).bfloat16()
    p.enable_model_cpu_offload()
    decode=p.vae.decode
    def chunk(z):
        p.transformer.to('cpu')
        torch.cuda.empty_cache()
        blocks=[]
        size=175
        for i in range(0,z.shape[-1],size):
            start=max(0,i-35)
            v=decode(z[...,start:i+size+35]).sample
            blocks.append(v[...,(i-start)*1920:(i-start+size)*1920].cpu().float())
            del v
            if i%(size*5)==0:print('Decoded',min((i+size)/25,z.shape[-1]/25),'seconds',flush=True)
        return types.SimpleNamespace(sample=torch.cat(blocks,-1))
    p.vae.decode=chunk
    edit=job.get('edit')
    prefix=stereo(job['extend']) if job.get('extend') else None
    original=stereo(edit['file']) if edit else None
    style=job['style']
    if job.get('clarity') and job.get('lyrics'):
        style=delivery(job)+style
    reference=job.get('reference')
    if job.get('singer') and job.get('lyrics'):
        name=job['singer']
        tone=json.loads((root/'singers.json').read_text())[name]
        style=tone+', consistent single lead throughout, '+style
        clip=root/'Singers'/name/'Voice.wav'
        reference=reference or (clip if clip.is_file() else None)
    ref=stereo(reference) if reference else original if edit else prefix
    kw={}
    duration=job['seconds']
    if edit:
        start,end=map(lambda k:round(float(edit[k])*48000),('start','end'))
        if not 0<=start<end<=len(original) or not 2*48000<=end-start<=48*48000:
            raise ValueError('Select 2 to 48 seconds inside the recording')
        left=max(0,start//48000-7)*48000
        right=min(len(original),end+7*48000)
        duration=(right-left+47999)//48000
        src=np.pad(original[left:right],((0,duration*48000-right+left),(0,0)))
        kw.update(task_type='repaint',src_audio=torch.from_numpy(src.T.copy()),
                  repainting_start=(start-left)/48000,repainting_end=(end-left)/48000)
    if ref is not None:
        # Use a high-energy window to avoid silent intros on vocal stems.
        n=min(len(ref),30*48000)
        ref_start=max(range(0,len(ref)-n+1,48000),key=lambda i:np.mean(ref[i:i+n:240]**2))
        kw['reference_audio']=torch.from_numpy(ref[ref_start:ref_start+n].T.copy())
    if prefix is not None:
        context=min(14,len(prefix)//48000)
        duration+=context
        prepare=p.prepare_src_latents
        def extend_latents(*args,**kwargs):
            latents,length=prepare(*args,**kwargs)
            if length==context*p.latents_per_second:
                extra=round(job['seconds']*p.latents_per_second)
                latents=torch.nn.functional.pad(latents,(0,0,0,extra))
                length+=extra
            return latents,length
        p.prepare_src_latents=extend_latents
        kw.update(task_type='repaint',src_audio=torch.from_numpy(prefix[-context*48000:].T.copy()),
                  repainting_start=context-.2,repainting_end=duration)
    checker = None
    reports = []
    if job.get('check_lyrics'):
        from lyric_check import Checker, selection
        checker = Checker(root/'checker')
    attempts = (3 if duration <= 60 else 2) if checker else job['takes']
    for i in range(attempts):
        torch.cuda.empty_cache()
        seed=job['seed']+i
        torch.manual_seed(seed)
        sung = link_short_lines(job['lyrics']) if checker and i else job['lyrics']
        prompt = style
        if checker and i:
            prompt += ' One continuous take, vocal starts on the first beat, clearly sung verse and refrain.'
        with torch.inference_mode():
            a=p(prompt=prompt,lyrics=sung or '[Instrumental]',audio_duration=duration,bpm=job['bpm'],keyscale=job['key'],timesignature='4',generator=torch.Generator('cuda').manual_seed(seed),num_inference_steps=8,guidance_scale=1.,shift=3.,**kw).audios[0].cpu().float().numpy().T
        if edit:
            patch=a[start-left:end-left].copy()
            old=original[start:end]
            if np.std(patch)<.0001:raise ValueError('Silent replacement')
            patch*=min(.97/np.max(np.abs(patch)),np.clip(np.std(old)/np.std(patch),.55,1.7))
            fade=np.linspace(0,1,7200,dtype=np.float32)[:,None]
            patch[:7200]=old[:7200]*(1-fade)+patch[:7200]*fade
            patch[-7200:]=old[-7200:]*fade+patch[-7200:]*(1-fade)
            a=original.copy()
            a[start:end]=patch
            file=out/f'Take {i+1} - {seed}.wav'
            sf.write(file,a,48000,subtype='FLOAT')
            continue
        if prefix is not None:
            k=context*48000
            if len(a)!=duration*48000:raise ValueError('Incomplete extension')
            fade=np.linspace(0,1,9600,dtype='float32')[:,None]
            a=np.concatenate([prefix[:-9600],prefix[-9600:]*(1-fade)+a[k-9600:k]*fade,a[k:]])
        peak=np.max(np.abs(a))
        if not np.isfinite(peak) or peak<.001: raise ValueError('Invalid audio')
        if prefix is None:
            a*=min(1.,.89/peak)
        else:
            tail=a[len(prefix)-9600:]
            tail*=min(1.,.999/np.max(np.abs(tail)))
        a[-960:]*=np.linspace(1,0,960)[:,None]
        file=out/f'Take {i+1} - {seed}.wav'
        sf.write(file,a,48000,subtype='FLOAT' if prefix is not None and peak>1 else 'PCM_24')
        y,r=sf.read(file,always_2d=True)
        print(file,y.shape,r,'peak and RMS dBFS',20*np.log10([np.abs(y).max(),np.mean(y*y)**.5]),flush=True)
        if checker:
            progress = out.parent/'progress.txt'
            progress.write_text(f'Checking sung words · attempt {i+1} of {attempts}', encoding='utf8')
            report = checker.check(a, job['lyrics'])
            reports.append(dict(report, seed=seed, file=file.name, linked=sung!=job['lyrics']))
            if not report['changes']:
                break
            if i+1 < attempts:
                progress.write_text('Trying another performance with the same lyrics', encoding='utf8')
    if reports:
        (out/'check.json').write_text(json.dumps(selection(reports), indent=2), encoding='utf8')

if __name__=='__main__':
    render(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig')),Path(sys.argv[1]).parent)
