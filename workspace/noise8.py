from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from quiet8 import *
from itertools import combinations

def env(fold,mode):
 with np.load(D/f'esc8_{fold}.npz') as ds:pcm=ds['a'].astype(float);cat=ds['cat']
 rng=np.random.default_rng(1233+fold)
 if mode=='soft':pcm=pcm*rng.uniform(15,220,(len(pcm),1))/np.maximum(5,np.std(pcm,axis=1,keepdims=True))+rng.normal(0,4,pcm.shape)
 elif mode=='mid':pcm=pcm*rng.uniform(180,1500,(len(pcm),1))/np.maximum(5,np.std(pcm,axis=1,keepdims=True))+rng.normal(0,27,pcm.shape)
 else:assert mode=='orig'
 return pcm.reshape(-1).clip(-32767,32767),cat

def quick(r):
 assert r[:,1].max()<.46
 hit=np.nonzero(np.int32(r[:,0]*np.float32(1000))>567)[0]
 return hit[np.diff(hit,prepend=-10)>=10].tolist()

if __name__=='__main__':
 srcsets=[]
 for f in [1,2,4,5]:
  with np.load(D/f'esc8_{f}.npz') as ds:srcsets.append(set(ds['src']))
 assert not any(a&b for a,b in combinations(srcsets,2))
 print('source split ok')
 def trial(arg):
  n,fold,mode=arg;pcm,cat=env(fold,mode);r=run((0x1964c,[models[n]],[features(pcm)]))[0];ev=quick(r)
  if n=='guard6_64':assert events(r)==ev
  by=Counter(str(cat[int((i+3.625)//125)]) for i in ev);return n,fold,mode,len(ev),round(float(max(r[:,0])),4),dict(by)
 with ThreadPoolExecutor(6) as p:
  for out in p.map(trial,[(n,5,m) for n in models for m in ['orig','soft','mid']]):print(*out,flush=True)
