from align import *
repo=here/'SoulX-Singer-main'
sys.path.insert(0,str(repo))
from cli.inference import SoulXSinger,load_config,DataProcessor
from expression import contour
cfg=load_config(str(repo/'soulxsinger/config/soulxsinger.yaml'))
dp=DataProcessor(480,24000,str(repo/'soulxsinger/utils/phoneme/phone_set.json'))
def prep(s,score,shift=0):
    items=s['words']
    fmt=lambda f:' '.join(str(f(*v)) for v in items)
    def ph(w,a,b,m):
        if w=='<SP>':return w
        return 'en_'+'-'.join(score.get('pronounce',{}).get(w) or phones[w][0])
    return dp.process(dict(duration=fmt(lambda w,a,b,m:(b-a)*.02),phoneme=fmt(ph),
        note_pitch=fmt(lambda w,a,b,m:m+shift if m else 0),note_type=fmt(lambda w,a,b,m:1 if m==0 else 2),
        f0=' '.join(map(str,s['f0']))))
net=SoulXSinger(cfg)
net.load_state_dict(torch.load(here/'weights/model.pt',weights_only=True,map_location='cpu')['state_dict'])
net.half()
net.mel.float()
net.cuda().eval()
print('Loaded',flush=True)
@torch.inference_mode()
def synth(folder,mode='score',only=(),expressive=False):
    score=json.loads((folder/'score.json').read_text(encoding='utf8'))
    pt=json.loads((folder/'prompt.json').read_text())[0]
    prompt=prep(pt,score)
    x=read(root/score['prompt']['audio'])[pt['start']*480:pt['end']*480]
    prompt['waveform']=torch.from_numpy(x.copy())[None].cuda()
    targets=json.loads((folder/'target.json').read_text())
    data=[prep(t,score,score.get('octave',0)) for t in targets]
    if expressive:
        donor='Kai - Rap' if score['singer'].startswith(('Ivy','Luz')) else 'Reed - Country'
        src=root/'Singers'/donor
        ds=json.loads((src/'SoulX.json').read_text())
        dspt=ds['notes'][0]
        guide=prep(dspt,ds)
        guide['waveform']=torch.from_numpy(read(src/'Voice.wav')[dspt['start']*480:dspt['end']*480].copy())[None].cuda()
        mid=np.median([m for t in targets for w,a,b,m in t['words'] if m])
        lower=min((0,-12,12),key=lambda v:abs(mid+v-53))
    y=np.zeros(len(read(root/score['target']['audio'])),np.float32)
    for i,(s,d) in enumerate(zip(targets,data)):
        if only and i not in only:continue
        if expressive:
            torch.manual_seed(8430+i)
            tmp=net.infer({'prompt':guide,'target':prep(s,ds,lower)},auto_shift=False,pitch_shift=0,n_steps=32,cfg=3,control='score',use_fp16=True)
            trace=contour(tmp.float().cpu().numpy().flatten(),s,lower,score.get('octave',0),score['singer'])
            if trace is not None:d=prep(dict(s,f0=trace),score)
        use_trace=expressive and trace is not None
        torch.manual_seed(8430+i)
        v=net.infer({'prompt':prompt,'target':d},auto_shift=False,pitch_shift=0,n_steps=32,cfg=2.4 if use_trace else 3,control='melody' if use_trace else mode,use_fp16=True)
        v=v.float().cpu().numpy().flatten()[:(s['end']-s['start'])*480]
        assert np.isfinite(v).all() and v.std()>1e-5
        fade=np.linspace(0,1,240)
        v[:240]*=fade
        v[-240:]*=fade[::-1]
        pos=s['start']*480
        y[pos:pos+len(v)]=v
        print(i,len(v)/24000,round(v.std(),4),flush=True)
        if i==4 and not only:sf.write(folder/(mode+'-preview.wav'),y[:pos+len(v)],24000,subtype='FLOAT')
    sf.write(folder/(mode+('-patch' if only else '')+'.wav'),y,24000,subtype='FLOAT')
    return y
if __name__=='__main__':
    folder=Path(sys.argv[1]).resolve()
    job=json.loads((folder/'score.json').read_text())
    natural=job.get('natural',False) and job.get('singer','').split(' ')[0] in ('Ivy','Miles','June','Luz')
    synth(folder,sys.argv[2] if len(sys.argv)>2 else 'melody',set(map(int,sys.argv[3:])),natural)
