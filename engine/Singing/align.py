from pathlib import Path
import sys,os,json,re
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here/'lib'))
import numpy as np,torch,torchaudio,parselmouth,cmudict,soundfile as sf
from scipy.signal import resample_poly
root=here.parent
torch.hub.set_dir(str(here/'torch'))
torch.set_num_threads(4)
phones=cmudict.dict()
phones.update({"what'd":[['W','AH1','T','D']],"gonna":[['G','AH1','N','AH0']],"read":[['R','IY1','D']]})
def read(f):
    a,r=sf.read(f,always_2d=True,dtype='float32')
    return resample_poly(a.mean(1),24000,r)
def pitch(x):
    p=parselmouth.Sound(x,24000).to_pitch(time_step=.01,pitch_floor=95,pitch_ceiling=710)
    return np.interp(np.arange(len(x)//480)/50+.01,p.xs(),p.selected_array['frequency'],left=0,right=0)
def emission(x):
    y=torch.from_numpy(resample_poly(x,2,3).copy()).cuda()
    with torch.inference_mode():
        return model(y[None])[0][0].log_softmax(-1).cpu().numpy()
def align(words,em):
    # CTC Viterbi path for the written words, including blank and separator states.
    chars='|'.join(words).upper()
    ids=np.zeros(2*len(chars)+1,dtype=int)
    ids[1::2]=[labels.index(ch) for ch in chars]
    assert len(em)>len(chars),'Too many letters for time range'
    jump=(ids!=0)&(ids!=np.roll(ids,2))
    jump[:2]=False
    score=np.full(len(ids),-1e8)
    score[0]=0
    trace=np.empty((len(em),len(ids)),np.uint8)
    for i,row in enumerate(em):
        moves=np.array([score,np.r_[-1e8,score[:-1]],np.where(jump,np.roll(score,2),-1e8)])
        trace[i]=moves.argmax(0)
        score=moves.max(0)+row[ids]
    state=len(ids)-2+score[-2:].argmax()
    path=np.empty(len(em),int)
    for i in reversed(range(len(em))):
        path[i]=state
        state-=trace[i,state]
    spans=[]
    c=0
    for w in words:
        loc=np.where((path>=2*c+1)&(path<=2*(c+len(w))-1))[0]
        spans.append((int(loc[0]),int(loc[-1])+1))
        c+=len(w)+1
    return spans
def make(x,rows):
    out=[]
    f0=pitch(x)
    for a,b,line in rows:
        start,end=round(a*50),round(b*50)
        words=re.findall("[a-z]+(?:'[a-z]+)?",line.lower().replace('’',"'"))
        spans=align(words,emission(x[start*480:end*480]))
        f=f0[start:end]
        n=len(f)
        minimum=[max(6,len(phones[w][0])+3) for w in words]
        assert sum(minimum)<=n,line
        notes=[]
        cursor=0
        for i,(w,(l,r)) in enumerate(zip(words,spans)):
            nxt=spans[i+1][0] if i+1<len(words) else n
            l=min(max(cursor,l-2),n-sum(minimum[i:]))
            if l-cursor>=9 and np.mean(f[cursor:l]>95)<.28:
                notes.append(['<SP>',cursor,l,0])
            else:l=cursor
            right=min(n-sum(minimum[i+1:]),max(l+minimum[i],nxt-2))
            if right-r>10:
                voiced=np.where(f[r:right]>95)[0]
                last=r+(voiced[-1] if len(voiced) else 0)
                if right-last>=13:right=max(l+minimum[i],last+4)
            freq=f[l:right]
            nz=freq[freq>95]
            midi=round(69+12*np.log2(np.median(nz)/440)) if len(nz) else (notes[-1][3] if notes and notes[-1][3] else 62)
            notes.append([w,l,right,midi])
            cursor=right
        if n>cursor+4:notes.append(['<SP>',cursor,n,0])
        else:notes[-1][2]=n
        out.append(dict(start=start,end=end,words=notes,f0=np.round(f,1).tolist()))
    return out
if __name__=='__main__':
    folder=Path(sys.argv[1]).resolve()
    job=json.loads((folder/'score.json').read_text(encoding='utf8'))
    bundle=torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H
    labels=bundle.get_labels()
    model=bundle.get_model().eval().cuda()
    if job.get('lyrics'):
        x=read(root/job['target']['audio'])
        lines=[re.findall("[a-z]+(?:'[a-z]+)?",line.lower().replace('’',"'")) for line in re.sub(r'\[.*?\]','',job['lyrics']).splitlines()]
        lines=[l for l in lines if l]
        words=sum(lines,[])
        missing=set(words)-phones.keys()
        if missing:raise ValueError('Use English phonetic spelling for '+', '.join(sorted(missing)))
        e=np.concatenate([emission(x[i:i+480000]) for i in range(0,len(x)-12000,480000)])
        spans=align(words,e)
        groups=[sum(lines[i:i+2],[]) for i in range(0,len(lines),2)]
        # Reserve articulation time before choosing each CTC boundary.
        # Borrow from nearby rests when the guide has omitted words.
        floors=[sum(max(9,len(phones[w][0])+4) for w in group) for group in groups]
        if sum(floors)>len(e):
            floors=[sum(max(6,len(phones[w][0])+3) for w in group) for group in groups]
        if sum(floors)>len(e):raise ValueError('More time is needed for the written lyrics.')
        cuts=[0]
        idx=0
        rows=[]
        boundaries=[]
        for i,group in enumerate(groups):
            idx+=len(group)
            boundaries.append((spans[idx-len(group)][0]-22,spans[idx-1][1]+46))
            desired=(spans[idx][0]+spans[idx-1][1])//2 if idx<len(words) else len(e)
            cuts.append(min(len(e)-sum(floors[i+1:]),max(cuts[-1]+floors[i],desired)))
        for i,group in enumerate(groups):
            start=min(cuts[i+1]-floors[i],max(cuts[i],boundaries[i][0]))
            stop=max(start+floors[i],min(cuts[i+1],boundaries[i][1]))
            if stop-start>950:
                # Locate the strongest voiced window when a line includes a long intro or break.
                power=np.mean(x[:len(x)//480*480].reshape(-1,480)**2,axis=1)
                size=min(900,max(floors[i],len(group)*30,350))
                start+=int(np.argmax(np.convolve(power[start:stop],np.ones(size),'valid')))
                stop=start+size
            if stop-start<35:raise ValueError('Check timing for '+' '.join(group))
            rows.append([start/50,stop/50,' '.join(group)])
        job['target']['lines']=rows
        (folder/'score.json').write_text(json.dumps(job,indent=2))
    for name in ('prompt','target'):
        if name not in job:continue
        x=read(root/job[name]['audio'])
        notes=make(x,job[name]['lines'])
        (folder/(name+'.json')).write_text(json.dumps(notes,indent=1,default=int))
        print(name,[(round(s['start']/50,1),len(s['words'])) for s in notes])
