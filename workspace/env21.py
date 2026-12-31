from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from noise8 import *
models.pop('mix45');models.pop('guard6_64')
items=[]
for f in (3,4,5):
 with np.load(D/f'esc8_{f}.npz') as ds:
  clips=ds['a'].astype(float);assert clips.shape==(96,80000)
  for j in range(0,96,12):items.append((f'fold{f}',[features(q) for q in clips[j:j+12]]))
for seed in [319003,319005,319007,110211,110213,110217]:
 q=[features(y) for k,y in quiet(seed,40) if k!='silence'];assert len(q)==9
 for j in range(0,9,3):items.append(('prev' if seed>200000 else 'new',q[j:j+3]))
def task(pair):
 n,j=pair;label,ins=items[j];rr=run((0x1964c,[models[n]],ins));assert len(rr)==len(ins);assert all(quick(r)==events(r) for r in rr)
 return n,label,len(ins),sum(len(events(r)) for r in rr),max(float(r[:,0].max()) for r in rr)
sets=defaultdict(lambda:[0,0,0])
with ThreadPoolExecutor(7) as pool:
 for n,k,m,e,p in pool.map(task,[(n,j) for j in range(len(items)) for n in models]):
  a=sets[n,k];a[0]+=m;a[1]+=e;a[2]=max(a[2],p)
for key,row in sets.items():assert row[0]==(96 if key[1].startswith('fold') else 27);print(*key,*row)
