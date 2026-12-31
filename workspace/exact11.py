from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from noise8 import *
import releases46 as rr,inspect
exec(inspect.getsource(rr.run).replace('timeout=180','timeout=540'),rr.__dict__)
models.pop('mix45');models.pop('guard6_64')
with np.load(D/'quiet_eval8.npz') as ds:data={k:ds[k] for k in ds.files if k!='labels'};labels=json.loads(str(ds['labels']))
with np.load(D/'testset7.npz') as ds:
 labels.extend(json.loads(str(ds['labels'])));data.update({'s'+str(8+i):ds[str(i)] for i in range(8)})
for fold in (4,5):
 for m in ['orig','soft','mid']:data[str(fold)+m]=features(env(fold,m)[0])
assert len(labels)==16
for l in labels:assert all(a[1]<=b[0] for a,b in zip(l,l[1:]))
def task(pair):
 k,n=pair;r=rr.run((0x1964c,[models[n]],[data[k]]))[0];ev=events(r);assert quick(r)==ev;ts=np.array(ev)+3.625;c=Counter()
 if k.startswith('s') and k[1:].isdigit():
  j=int(k[1:]);c.update(g for a,b,g,t in labels[j] if ((a<=ts)&(ts<b)).any());c['extra']+=len(ts)-sum(c.values());group=j//8
 else:c[k]=len(ev);group=2
 return n,group,c,float(r[:,0].max())
counts=defaultdict(Counter);peak=defaultdict(float)
with ThreadPoolExecutor(10) as pool:
 for n,g,c,p in pool.map(task,[(k,n) for k in sorted(data,key=lambda k:-len(data[k])) for n in models]):
  counts[n,g].update(c);peak[n,g]=max(peak[n,g],p)
for n in models:
 for g in range(3):print(n,g,dict(counts[n,g]),peak[n,g])
