from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from prosody16 import *
from projection30 import capture
rng=np.random.default_rng(854712)
raw25=stock.read_bytes()
def render(w):return capture(w,raw25,early=True)[0].astype('<f2')
# Keep 22 prediction frames after a simulated reset; no sharing of state.
def packet(y,a,delay,zero):
 start=a+int(delay*16); assert start>=9*160
 z=features(np.pad(y,(0,16000))[start-1440:])[:22].copy();assert z.shape==(22,13,40)
 if zero:
  for i in range(3):z[i,:9-4*i]=0
 return z
with ThreadPoolExecutor(10) as pool:
 pos=[];labels=[];ends=[];neg=[]
 for i,(l,h) in enumerate(peaks):
  lo=(l-22)*160;hi=(h+22)*160;assert lo>=0 and hi<=len(x) and (not i or lo>peaks[i-1][1]*160)
  a=int(np.flatnonzero(rms[l:h]>900)[0]+22)*160
  for j in range(56):
   y=x[lo:hi].copy();speed=rng.uniform(.91,1.14) if j%4 else 1.
   y=np.interp(np.arange(0,len(y),speed),np.arange(len(y)),y)
   if j%4:
    tilt=np.exp(np.interp(np.fft.rfftfreq(len(y),1/16000),[0,130,350,900,2100,4000,8000],rng.normal(0,.25,7)))
    y=np.fft.irfft(np.fft.rfft(y)*tilt,len(y))*rng.uniform(.24,1.28);y+=rng.normal(0,rng.choice([2,19,42,70]),len(y))
   delay=rng.uniform(2,118);zero=bool(j%2);p=round(a/speed);w=packet(y.clip(-32767,32767),p,delay,zero)
   # End of first new window is +55ms relative to first new 10ms frame.
   end=round((((h*160-lo)/speed-p)/16-delay-55)/40);assert 2<=end<=17
   pos.append(pool.submit(render,w));labels.append(i);ends.append(end)
 texts='그래야|래야|레야|뭐래야|이래야|노래야|모래야|오래야|거래야|이래야 돼|고래가|고래상어|고래|고래 사진|잘 그래요|그래요|그런 거예요|어떻게 한 거야|말이 돼요|노래해|어제야|고려해|한 거예요|그건 뭐야|올해야|야|그래|거기야|해 줘|우리 집에 가자'.split('|')
 for voice in ['ko','ko+m1','ko+m3','ko+f2','ko+f6']:
  for rate in [135,174,205]:
   for txt in texts:
    y=say(voice,txt,int(rate+rng.integers(-10,11)));l=np.flatnonzero(abs(y)>250)[0];y=y*rng.uniform(.3,1.1)+rng.normal(0,rng.choice([2,19,54]),len(y));neg.append(pool.submit(render,packet(y.clip(-32767,32767),l,rng.uniform(-60,110),rng.integers(2))))
 for fold in [1,2]:
  with np.load(D/f'esc8_{fold}.npz') as ds:env=ds['a'].astype(float);cat=ds['cat'];assert 'breathing' in cat and 'footsteps' in cat
  for j in range(120):
   def pick(c):
    q=env[rng.choice(np.flatnonzero(cat==c))] if j%2 else env[rng.integers(len(env))];i=rng.integers(len(q)-10000);return q[i:i+10000]*rng.uniform(50,1300)/max(5,q.std())
   y=np.r_[pick('breathing'),pick('footsteps')];y+=rng.normal(0,25,len(y));neg.append(pool.submit(render,packet(y.clip(-32767,32767),10000,rng.uniform(-340,65),rng.integers(2))))
 z=np.stack([f.result() for f in pos]);n=np.stack([f.result() for f in neg]);assert np.isfinite(z).all() and np.isfinite(n).all()
 print('shapes',z.shape,n.shape,'range',min(ends),max(ends));assert z.shape==(616,22,42) and n.shape==(690,22,42)
 with (D/'colddata25.npz').open('xb') as f:np.savez(f,z=z,n=n,ids=labels,ends=ends)
