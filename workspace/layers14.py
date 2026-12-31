from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from joint9 import *
import itertools
models=[params((D/(n+'.raw')).read_bytes()) for n in ['joint9_noise','joint10_gap','distill12_anchor','distill12_talk','joint10_talk','joint11_edge']]
with np.load(D/'screen10.npz') as ds:cache={k:ds[k] for k in ds.files}
# Focus comparison on challenging windows in both references.
import joint9 as j,json
with np.load(D/'quiet_eval8.npz') as ds:labels=json.loads(str(ds['labels']))
with np.load(D/'testset7.npz') as ds:labels.extend(json.loads(str(ds['labels'])))
parts=[];indexes=[];groups=[];start=0
for k,a in cache.items():
 ix=np.arange(len(a));parts.append(np.pad(np.c_[a.astype('f'),np.ones(len(a),'f')],((10,0),(0,0))));indexes.append(start+ix);start+=10+len(ix);g=np.zeros(len(ix),dtype=int)
 if k.startswith('s') and k[1:].isdigit():
  h=int(k[1:]);g[:]=6
  for lo,hi,gr,t in labels[h]:g[(ix+3.625>=lo)&(ix+3.625<hi)]={'in':1,'other':1,'short':2,'ne':2,'ge':2,'daily':3,'prefix':4,'target':5}.get(gr,6)
 groups.extend(g)
j.x=np.vstack(parts);ix=np.concatenate(indexes);groups=np.array(groups);highest=np.maximum.reduce([predict(ix,m) for m in models]);keep=(highest>-6);v=ix[keep];gs=groups[keep];print('screen',len(v),flush=True)
def one(comb):
 pp=[models[k][i] for i,k in enumerate(comb)];logits=predict(v,pp);res=np.bincount(gs[logits>.273],minlength=7);mx=float(logits[gs==0].max());return (comb,mx,*res)
with ThreadPoolExecutor(8) as pool:out=list(pool.map(one,itertools.product(range(6),repeat=4)))
res=[q for q in out if q[1]<.04 and q[3]<=7 and q[4]<7 and q[5]<7 and q[6]<12 and 0 in q[0]]
res.sort(key=lambda q:(q[3]*3+q[4]+q[5]+q[6]+q[8]-q[7]*.025,q[1]));print('options',len(res))
sel=[]
for q in res:
 if any(sum(a!=b for a,b in zip(q[0],p))<2 for p in sel):continue
 sel.append(q[0]);print('proposal',len(sel),q[0],round(q[1],2),list(map(int,q[2:])))
 with (D/f'layers14_{len(sel)}.raw').open('xb') as f:f.write(output([models[k][i] for i,k in enumerate(q[0])]))
 if len(sel)==12:break
