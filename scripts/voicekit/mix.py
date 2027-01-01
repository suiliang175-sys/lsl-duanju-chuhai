"""Mix synchronized dialogue windows and new narration, without competing speech."""
from pathlib import Path
import sys,json
import numpy as np
import soundfile as sf
from scipy.signal import butter,sosfilt
sr=24000
def rms(x):
    return np.sqrt(np.mean(x*x)+1e-12)
def volume(x,target,ceiling):
    loud=np.array([rms(x[i:i+1200]) for i in range(0,len(x),1200)])
    active=loud[loud>max(.001,np.max(loud)*.07)]
    measure=rms(active) if active.size else .01
    return min(ceiling,10**(target/20)/max(measure,.001))
def fade(x,left,right):
    for a,d in [(x,left),(x[::-1],right)]:
        n=min(round(d*sr),len(a)//2)
        if n:a[:n]*=np.sin(np.linspace(0,np.pi/2,n))[:,None]**2
def render(path):
    config=json.loads(path.read_text('utf-8'))
    blocks=config['lines']
    end=sum(b['n'] for b in blocks)
    dry=np.zeros((end,2));nat=np.zeros_like(dry)
    cur=0
    for i,b in enumerate(blocks):
        n=b['n']
        s=np.s_[cur:cur+n]
        x=np.zeros((n,2))
        if b['source']:
            src,hz=sf.read(b['source'],always_2d=True)
            assert hz==sr
            x[:min(n,len(src))]=src[:n]
        if b['live']:
            if rms(x)<.00015:raise ValueError('选中的原声片段静音，请检查时间点')
            x*=volume(x,-18.5,4.0)
            fade(x,0.008 if b['join'] else .022,.008 if b['next'] else .044)
            nat[s]=x
        else:
            if config['bed'] and b['source']:
                # Common dialogue is usually in the centre. Preserve low-level stereo differences only.
                side=(x[:,0]-x[:,1])*.5
                if rms(side)>.0003:
                    side=sosfilt(butter(2,110,'highpass',fs=sr,output='sos'),side)
                    side*=volume(side,-38 if config['bed']==1 else -32,1.2)
                    layer=np.repeat(side[:,None],2,axis=1)
                    fade(layer,.11,.16);nat[s]=layer
            if b.get('voice'):
                z,hz=sf.read(b['voice']);assert hz==sr and z.ndim==1
                z=z*volume(z,-18,3.5)
                pos=cur+int(sr*.065)
                dry[pos:pos+len(z)]=z[:,None]
        cur+=n
    total=dry+nat
    # Avoid peak clipping while preserving room and transients.
    factor=.92/max(.92,np.max(np.abs(total)))
    for name,x in [('dialogue',nat),('narration',dry),('voice',total)]:
        sf.write(path.parent/(name+'.wav'),x*factor,sr)
if __name__=='__main__':render(Path(sys.argv[1]))
