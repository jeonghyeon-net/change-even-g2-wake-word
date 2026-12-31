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
rng=np.random.default_rng(2468); samples=defaultdict(list)
for j in range(20):
 gain=rng.uniform(.55,1.7);noise=rng.normal(0,100,len(x));front=rng.normal(0,100,int(rng.integers(7900,48000)));end=rng.normal(0,100,12800)
 for k,n,v in product(range(3),range(2),range(2)):
  pad=(np.zeros(len(front)%640),np.zeros(len(front)),front)[k]
  a=x*(gain if v else 1)+noise*n
  samples[(k,n,v)].append((len(pad),features(np.r_[pad,a,end])))
 samples['negative'].append((len(front),features(np.r_[front,noise,end])))
 samples['no-phase'].append((0,features(np.r_[x+noise,end])))
 samples['no-phase-control'].append((0,features(np.r_[noise,end])))
for j in range(20):
 assert np.array_equal(samples[(0,1,1)][j][1][1:8],samples[(1,1,1)][j][1][len(samples[(1,1,1)][j][1])-len(samples[(0,1,1)][j][1])+1:len(samples[(1,1,1)][j][1])-len(samples[(0,1,1)][j][1])+8])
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
