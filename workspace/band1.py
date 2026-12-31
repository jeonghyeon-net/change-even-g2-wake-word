from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from releases46 import run, evenota, KEY, features, np, Path, sp, stock, apply, hashlib, TOTAL, ThreadPoolExecutor
from event12 import Probe
from itertools import product
from collections import defaultdict
import left_codec as lc
D = WORK
x=np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-i',str((RECORDINGS/'고래야.m4a')),'-ac','1','-ar','16000','-f','s16le','-']),'<i2').astype(float)
base=evenota.extract(Path('firmware/2.5.1.12.bin').read_bytes(),KEY)
lab=Path(str(LAB_IMAGE)).read_bytes()
assert hashlib.sha256(lab).hexdigest()==lc.LAB
models={'mix45':evenota.extract(lab,KEY)}
assert hashlib.sha256(models['mix45']).hexdigest()==lc.CODEC
for name in ['pause29','pause31']:
 models[name]=apply(base,(D/(name+'.raw')).read_bytes(),True,True)
rng=np.random.default_rng(3781);samples=defaultdict(list)
for j in range(12):
 noise=rng.normal(0,100,len(x));freq=np.fft.rfftfreq(len(x),d=1/16000);spec=np.fft.rfft(noise);clock=np.arange(len(x))/16000
 for lo,hi in [(0,2000),(2000,4000),(4000,6000),(6000,8001),(4000,8001),(0,4000)]:
  n=np.fft.irfft(spec*((freq>=lo)&(freq<hi)),len(x));samples[(lo,hi)].append((0,features(x+n)))
 for start,stop in [(0,.55),(.55,1.),(1.,1.5),(.55,1.5)]:
  gate=np.minimum(np.clip((clock-start)*100,0,1),np.clip((stop-clock)*100,0,1));samples[(start,stop)].append((0,features(x+gate*noise)))
 for factor in [0,.05,.15,.3,.6,1,2,4]:samples['sd'+str(factor*100)].append((0,features(x+factor*noise)))
 samples['noise-only'].append((0,features(noise)))
probe=Probe(stock)
def evaluate(job):
 name,key=job; data=samples[key];rows=run((0x1964c,[models[name]],[w for _,w in data])); totals=[]
 p=object.__new__(Probe);p.__dict__.update(probe.__dict__)
 for (start,w),r in zip(data,rows,strict=True):
  p.reset();times=[(i*640+2320-start)/16000 for i,a in enumerate(r) if p.step(a)]
  hits=sum(.56<=t<=1.46 for t in times);totals.append([int(hits>0),len(times)-hits,int(hits>1)])
 return name,key,np.sum(totals,axis=0).tolist()
with ThreadPoolExecutor(10) as pool:
 for name,key,totals in pool.map(evaluate,product(models,samples)):
  print(name,key,*totals,flush=True)
