import numpy as np
import parselmouth as pm
from scipy.ndimage import gaussian_filter1d

def contour(audio,s,source_shift,shift,name):
    pitch=pm.Sound(audio,24000).to_pitch(time_step=.005,pitch_floor=65,pitch_ceiling=750)
    t=np.arange(s['end']-s['start'])*.02+.01
    freq=pitch.selected_array['frequency']
    f=freq[np.clip(np.searchsorted(pitch.xs(),t),0,len(freq)-1)]
    notes=np.zeros(len(t))
    for word,a,b,m in s['words']:
        if m:notes[a:b]=m+source_shift
    keep=(notes>0)&(f>0)
    if keep.sum()<.2*(notes>0).sum():return None
    midi=69+12*np.log2(np.maximum(f,1)/440)
    delta=midi-notes
    midi[abs(delta)>9]-=12*np.round(delta[abs(delta)>9]/12)
    curve=np.interp(t,t[keep],midi[keep])
    curve=gaussian_filter1d(curve,.65)
    speed,depth={'Ivy':(5.3,.19),'Miles':(4.8,.23),'June':(5.1,.20),'Luz':(5.6,.22)}[name.split()[0]]
    for word,a,b,m in s['words']:
        if not m or b-a<18:continue
        u=t[a:b]-a*.02
        if np.mean(keep[a:b])<.35:continue
        fade=np.clip((u-.22)/.19,0,1)
        curve[a:b]+=depth*fade*np.sin(2*np.pi*(speed*u-.2*u**2))
    return np.where(keep,440*2**((curve-69+shift-source_shift)/12),0).round(2).tolist()
