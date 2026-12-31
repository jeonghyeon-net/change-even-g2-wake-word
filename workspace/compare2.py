from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from releases46 import run, evenota, KEY, features, np, Path, sp, stock, apply, hashlib, ThreadPoolExecutor
from event12 import Probe
from collections import Counter
from verify45 import corpus
import left_codec as lc
import sys
D = WORK
x=np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-i',str((RECORDINGS/'고래야.m4a')),'-ac','1','-ar','16000','-f','s16le','-']),'<i2').astype(float)
base=evenota.extract(Path('firmware/2.5.1.12.bin').read_bytes(),KEY)
lab=Path(str(LAB_IMAGE)).read_bytes()
assert hashlib.sha256(lab).hexdigest()==lc.LAB
models={'mix45':evenota.extract(lab,KEY)}
assert hashlib.sha256(models['mix45']).hexdigest()==lc.CODEC
for name in sys.argv[1:]:models[name]=apply(base,(D/(name+'.raw')).read_bytes(),True,True)
rng=np.random.default_rng(80135)
trials={'orig':[(0,features(x))]}
for j in range(16):
 gain=rng.uniform(.4,1.5);shift=j*40+20;sil=np.zeros(shift);a=np.r_[sil,x*gain,np.zeros(6400)]
 prior=rng.normal(0,100,len(a));prior[shift+8000:]=0
 tail=a.copy();tail[shift+8000:]=0
 cut=a.copy();cut[shift+15840:]=0;cut[shift+15680:shift+15840]*=np.linspace(1,0,160)
 pre=rng.normal(0,100,int(rng.integers(1,75))*640)
 for label,sig in [('clean',a),('lead',a+prior),('leadOnly',tail+prior),('all',a+rng.normal(0,100,len(a))),('cut',cut),('context',np.r_[pre,a])]:
  trials.setdefault(label,[]).append((shift+len(sig)-len(a),features(sig)))
probe=Probe(stock)
def events(r,adjustment=0):
 p=object.__new__(Probe);p.__dict__.update(probe.__dict__);p.reset()
 return [i for i,row in enumerate(r) if p.step(row,adjustment=adjustment)]
def evaluate(job):
 name,label=job;inputs=trials[label];out=run((0x1964c,[models[name]],[w for _,w in inputs]));allcounts=[]
 for adj in (0,150):
  c=Counter()
  for (pad,_),r in zip(inputs,out,strict=True):
   ts=[(t*640+2320-pad)/16000 for t in events(r,adj)]
   if ts:c['any']+=1
   if len(ts)==1 and .56<=ts[0]<=1.46:c['one']+=1
   if len(ts)>1:c['multiple']+=1
  allcounts.extend([c['one'],c['any'],c['multiple']])
 return (name,label,allcounts)
with ThreadPoolExecutor(10) as pool:
 for result in pool.map(evaluate,[(n,k) for n in models for k in trials]):print(*result,flush=True)
audio,l=corpus()
with np.load('conversation53.npz') as ds:conv=ds['pcm'][:int(ds['end'])].astype(float)
inputs=[features(a) for a in [*audio,conv,conv+100*np.random.default_rng(530).normal(size=len(conv))]]
def held(job):
 name,j=job;rows=run((0x1964c,[models[name]],[inputs[j]]))[0];times=np.array(events(rows))+3.625
 if j>=2:return name,j,len(times)
 counts=Counter(g for lo,hi,g,_ in l if np.any((lo<=times)&(times<hi)))
 return name,j,dict(counts),len(times)-sum(counts.values())
with ThreadPoolExecutor(8) as pool:
 for result in pool.map(held,[(n,j) for n in models for j in range(4)]):print(*result,flush=True)
