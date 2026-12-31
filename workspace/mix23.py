from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from noise8 import *
from projection30 import capture
import joint9 as j
import multiprocessing as mp
from itertools import product

def load(n):return j.params((D/f'{n}.raw').read_bytes())
def mix(a,b,r):return j.quant([u+(v-u)*s for u,v,s in zip(a,b,r)])
if __name__=='__main__':
 with np.load(D/'near22.npz') as ds:
  lab=json.loads(str(ds['labels']));news={k:ds[k] for k in lab if k.startswith('large')}
 def get(k):return k,capture(news[k],stock.read_bytes(),early=True)[0].astype('<f2')
 path=D/'near23.npz'
 if not path.exists():
  with ThreadPoolExecutor(8) as pool: cache=dict(pool.map(get,news))
  with path.open('xb') as f:np.savez(f,**cache)
 with np.load(path) as ds: cache={k:ds[k] for k in ds.files}
 with np.load(D/'screen10.npz') as ds: cache.update({k:ds[k] for k in ds.files})
 with np.load(D/'quiet_eval8.npz') as ds:lab.update({'s'+str(i):l for i,l in enumerate(json.loads(str(ds['labels'])))})
 with np.load(D/'testset7.npz') as ds:lab.update({'s'+str(i+8):l for i,l in enumerate(json.loads(str(ds['labels'])))})
 x=[];ix=[];pos=0;zones={};offset=0
 for k,a in cache.items():
  x.append(np.pad(np.c_[a.astype('f'),np.ones(len(a),'f')],((10,0),(0,0))));ix.append(pos+np.arange(len(a)));pos+=len(a)+10;zones[k]=slice(offset,offset+len(a));offset+=len(a)
 j.x=np.vstack(x);vec=np.concatenate(ix);parents={n:load(n+'_full') for n in ['calls15','end21_0','con22_0','con22_4','con22_8']}
 def task(spec):
  n,r=spec;p=mix(parents[n],parents['calls15'],r);z=j.predict(vec,p);c=Counter();noise=-99
  for k,sl in zones.items():
   y=z[sl];hit=np.flatnonzero(y>.2735);ev=hit[np.diff(hit,prepend=-10)>=10]+3.625
   if k not in lab:noise=max(noise,float(y.max()));continue
   l=lab[k];t=np.asarray([a for a,b,g,txt in l]);inds=np.searchsorted(t,ev,side='right')-1
   for i,e in zip(inds,ev):
    if i<0 or e>=l[i][1]:c['extra']+=1;continue
    _,_,g,txt=l[i];group='a' if k.startswith('large') else ('b' if int(k[1:])<8 else 'c');c[group+g]+=1
    if txt=='고래상어':c['shark']+=1
  return [n,r,round(noise,3),c['acall'],c['anear'],c['asimilar'],c['shark'],c['btarget'],c['ctarget'],c['bin']+c['bother'],c['cdaily'],c['cprefix'],c['cnear']+c['cold']+c['bge']+c['bne']+c['bshort']+c['extra']]
 jobs=[(n,(0,)*4) for n in parents]+[(n,r) for n in ('con22_0','con22_4','con22_8') for r in product([0,.15,.3],[0,.2,.4],[0,.18,.36],[0,.2,.4]) if max(r)>0]
 with mp.get_context('fork').Pool(10) as pool:rows=list(pool.imap(task,jobs))
 for row in rows[:5]:print(row)
 with (D/'mix23.json').open('x') as f:json.dump(rows,f)
 ok=[r for r in rows[5:] if r[2]<-.15 and r[4]<=10 and r[9]<=5 and r[10]<=3 and r[11]<=3 and not r[12]]
 print('eligible',len(ok));print(*sorted(ok,key=lambda q:-(q[3]+q[7]+q[8]*.6-2*q[4]-.25*q[5]-2*q[6]))[:10],sep='\n')
