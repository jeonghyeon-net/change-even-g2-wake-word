from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
src=(D/'compare2.py').read_text();exec(src[:src.index('rng=')]);exec(src[src.index('probe=Probe'):src.index('def evaluate')])
rng=np.random.default_rng(114);trials={}
with np.load('conversation53.npz') as ds:conv=ds['pcm'][:int(ds['end'])].astype(float)
def add(label,signal,phase,tempo=1):
 trials.setdefault(label,[]).append((phase,tempo,features(np.pad(signal,(phase,8500)))))
for phase in range(0,640,40):
 add('orig',x,phase)
 i=rng.integers(8000,len(conv));speech=conv[i-8000:i];noise=rng.normal(0,100,8000)
 for k,ctx in [('sil',np.zeros(8000)),('noise',noise),('prior',speech)]:
  a=x.copy();g=np.minimum(np.arange(8000)[::-1]/320,1);a[:8000]=ctx*g+x[:8000]*(1-g);assert np.array_equal(x[8000:],a[8000:]);add(k,a,phase)
  a[8000:]=0;add(k+'Only',a,phase)
for speed in [.85,.95,1.05,1.15]:
 audio=np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-f','s16le','-ar','16000','-ac','1','-i','-','-filter:a',f'atempo={speed}','-f','s16le','-'],input=x.astype('<i2').tobytes()),'<i2').astype(float)
 for phase in range(0,640,40):add(str(speed),audio,phase,speed)
def worker(job):
 name,key=job;cases=trials[key];out=run((0x1964c,[models[name]],[w for _,_,w in cases]));results=[]
 for adj in (0,150):
  one=other=0
  for (phase,tempo,_),rows in zip(cases,out,strict=True):
   ts=[(i*640+2320-phase)/16000*tempo for i in events(rows,adj)]
   if len(ts)==1 and .56<=ts[0]<=1.46:one+=1
   elif ts:other+=1
  results.extend([one,other])
 return name,key,*results
with ThreadPoolExecutor(10) as pool:
 for result in pool.map(worker,[(n,k) for n in models for k in trials]):print(*result,flush=True)
