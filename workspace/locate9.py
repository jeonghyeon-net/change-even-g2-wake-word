from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from noise8 import *
import releases46 as rr,inspect
exec(inspect.getsource(rr.run).replace('timeout=180','timeout=540'),rr.__dict__)
models.pop('mix45');models.pop('guard6_64')
inputs={};meta={}
for m in ['orig','soft','mid']:
 a,c=env(4,m);inputs[m]=features(a);meta[m]=(a,c)
def check_one(job):
 n,k=job;image=models[n];row=rr.run((0x1964c,[image],[inputs[k]]))[0];ev=events(row);assert ev==quick(row);a,c=meta[k]
 print(n,k,len(ev),round(float(row[:,0].max()),4),flush=True)
 for j in ev:
  t=j*.04+.145;i=int(t//5);clip=a[i*80000:(i+1)*80000];win=clip.copy();win[:800]*=np.linspace(0,1,800);win[-800:]*=np.linspace(1,0,800)
  outs=rr.run((0x1964c,[image],[features(q) for q in (clip,win,np.pad(clip,16000))]));print(n,k,'within',round(t%5,3),i,c[i],'isolated,fade,padded',[(len(events(o)),round(float(o[:,0].max()),4)) for o in outs],flush=True)
with ThreadPoolExecutor(5) as pool:list(pool.map(check_one,[(n,k) for n in models for k in inputs if not (n=='joint9_noise' and k=='orig')]))
