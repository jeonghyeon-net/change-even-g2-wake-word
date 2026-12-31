from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from noise8 import *
from projection30 import capture
import json
with np.load(D/'quiet_eval8.npz') as ds:inputs={k:ds[k] for k in ds.files if k!='labels'};labels=json.loads(str(ds['labels']))
with np.load(D/'testset7.npz') as ds:
 labels.extend(json.loads(str(ds['labels'])));inputs.update({'s'+str(8+i):ds[str(i)] for i in range(8)})
for fold in (4,5):
 for m in ['orig','soft','mid']:inputs[str(fold)+m]=features(env(fold,m)[0])
assert len(labels)==16
path=D/'screen10.npz'
if not path.exists():
 def one(k):return k,capture(inputs[k],stock.read_bytes(),early=True)[0].astype('<f2')
 with ThreadPoolExecutor(8) as pool:cache=dict(pool.map(one,inputs))
 with path.open('xb') as f:np.savez(f,**cache)
 print('screen cached',sum(map(len,cache.values())),flush=True)
with np.load(path) as ds:cache={k:ds[k] for k in ds.files};assert set(cache)==set(inputs)
import joint9 as j
x=[];ix=[];pos=0
for k,a in cache.items():
 assert len(a)==len(inputs[k]);x.append(np.pad(np.c_[a.astype('f'),np.ones(len(a),'f')],((10,0),(0,0))));ix.append(pos+np.arange(len(a)));pos+=len(a)+10
j.x=np.vstack(x);vec=np.concatenate(ix)
def task(name):
 p=j.params((D/f'{name}.raw').read_bytes());z=j.predict(vec,p);count=0;cc=[Counter() for _ in range(2)];noise=[]
 for k,a in cache.items():
  rows=z[count:count+len(a)];count+=len(rows);hit=np.flatnonzero(rows>.2735);ev=hit[np.diff(hit,prepend=-10)>=10]+3.625
  if k[0]=='s' and k[1:].isdigit():
   h=int(k[1:]);lab=labels[h];keys=[g for lo,hi,g,t in lab if np.any((ev>=lo)&(ev<hi))];cc[h//8].update(keys);cc[h//8]['extra']+=len(ev)-len(keys)
  else:noise.append((k,len(ev),round(float(rows.max()),2)))
 print(name,[dict(c) for c in cc],[(k,n,m) for k,n,m in noise if n],max(m for k,n,m in noise),flush=True)
with ThreadPoolExecutor(4) as pool:list(pool.map(task,['guard6_64','joint9_noise']+[n for n in sys.argv[1:] if n not in ['guard6_64','joint9_noise']]))
