"""Very light, level-relative cleanup for isolated SoulX leads."""
import numpy as np
from scipy.signal import butter,sosfiltfilt
from scipy.ndimage import gaussian_filter1d
def polish(x,r):
    def band(low,high):
        return sosfiltfilt(butter(2,[low,high],fs=r,btype='bandpass',output='sos'),x)
    def rms(a):
        block=r//100
        return 10*np.log10(1e-10+np.mean(np.pad(a,(0,-len(a)%block)).reshape(-1,block)**2,axis=1))
    top=band(5200,10500)
    presence=band(2900,4600)
    level=rms(x)
    def soften(signal,threshold,cap):
        amount=np.clip((rms(signal)-level-threshold)*.35,0,cap)
        amount*=np.clip((level-np.percentile(level,85)+19)/10,0,1)
        amount=gaussian_filter1d(amount,1.15)
        gain=np.interp(np.arange(len(x)),(np.arange(len(amount))+.5)*(r//100),10**(-amount/20))
        return (gain-1)*signal
    return x+soften(top,-7,1.65)+soften(presence,-9,1.0)
