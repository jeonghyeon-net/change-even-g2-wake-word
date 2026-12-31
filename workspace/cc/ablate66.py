from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
import sys; sys.path.insert(0, str(CODE/'cc')); sys.path.insert(0,str(REPO))
from common import *
import corpus66 as c
from fastdec import fast
tr,ho=c.vocab(); amb=np.load(str(WORK/'esc8_5.npz'))['a'].astype(float)
STD=['m1','m2','m3','m4','m5','m6','m7','f1','f2','f3','f4','f5']
def utter(rng, voices, text, pitch=True):
    while True:
        x=c.speak(str(rng.choice(voices)), text, rng.uniform(115,215), rng.uniform(20,80) if pitch else 50, rng.uniform(20,90) if pitch else 50)
        if x is not None: return x/abs(x).max()*12000
def stream(x, rng, aug):
    pre=np.zeros(int(1.2*16000)); post=np.zeros(16000); s=np.concatenate([pre,x,post]); a=len(pre); b=a+len(x)
    if aug=='speed': s=np.interp(np.arange(0,len(s),rng.uniform(.88,1.12)),np.arange(len(s)),s)
    if aug=='room':
        r=None
        while r is None: r=c.room(rng)
        s=np.convolve(s,r)[:len(s)]
    if aug=='mic': s=np.fft.irfft(np.fft.rfft(s)*c.microphone(rng,len(s)),len(s))
    if aug=='level': s*=10**rng.uniform(np.log10(60),np.log10(26000))/abs(s).max()
    if aug=='esc':
        bg=amb[rng.integers(len(amb))]; bg=np.resize(bg,len(s)); s=s+bg*10**rng.uniform(-2.2,-.4)*abs(s).max()/max(1,np.percentile(abs(bg),99.5))
    if aug=='pink':
        w=rng.normal(size=len(s)); pk=np.fft.irfft(np.fft.rfft(w)/np.sqrt(np.maximum(1,np.fft.rfftfreq(len(w),1/16000)/50)),len(w)); s=s+pk/pk.std()*10**rng.uniform(.3,2.2)
    s=s+rng.normal(size=len(s))*2
    return np.rint(s).clip(-32767,32767), a, b
rng=np.random.default_rng(66)
st=image('stock')
for vname,voices,pitch in [('std',STD,False),('std+pitch',STD,True),('held',ho['voices'],False),('held+pitch',ho['voices'],True)]:
    for aug in (['none'] if vname!='std' else ['none','speed','room','mic','level','esc','pink']):
        inputs=[];meta=[]
        for k in range(40):
            for text,slot in (('Hey Even',0),('Hi Even',1)):
                s,a,b=stream(utter(rng,voices,text,pitch),rng,aug); inputs.append(features(s)); meta.append((slot,a,b))
        rows=scores(st,inputs,workers=16)
        hits=[0,0]
        for (slot,a,b),r in zip(meta,rows):
            ev=fast(np.asarray(r,'f')); hits[slot]+=any(s==slot and a<640*i+2320<b+19200 for i,s in ev)
        print(vname,aug,'HeyEven',hits[0],'/40 HiEven',hits[1],'/40',flush=True)
