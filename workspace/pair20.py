from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from prosody16 import *
from projection30 import capture
rng=np.random.default_rng(428011)
leads=[fade(trim(say(v,t,int(rng.integers(146,201))),180)) for v in ['ko','ko+m2','ko+f2','ko+m6'] for t in ['헤이 이븐','하이 이븐','그러게요','제가 먼저','저기 잠깐']]
with np.load(D/'esc8_1.npz') as ds:noise=ds['a'].astype(float)
def get(sig):return capture(features(sig.clip(-32767,32767)),stock.read_bytes(),early=True)[0].astype('<f2')
full=[];cut=[];owner=[];fractions=[]
with ThreadPoolExecutor(8) as pool:
 for i,y in enumerate(calls):
  for j in range(32):
   speed=rng.uniform(.91,1.17);q=np.interp(np.arange(0,len(y),speed),np.arange(len(y)),y)*rng.uniform(.45,1.36);b=33920+int(rng.integers(-320,320));a=b-len(q);common=rng.normal(0,rng.choice([0,5,35,70]),44800)
   if j%2:
    p=leads[rng.integers(len(leads))];end=a-int(rng.choice([0,150,550,1600,3500]));k=min(len(p),end);common[end-k:end]+=p[-k:]*rng.uniform(.4,1.2)
   if j%3==0:
    u=noise[rng.integers(len(noise)),:44800];common+=u*rng.uniform(10,330)/max(1,u.std())
   sig=common.copy();sig[a:b]+=q;full.append(pool.submit(get,sig));frac=rng.uniform(.57,.805);fractions.append(frac);until=int((320+(len(y)-640)*frac)/speed);n=int(rng.integers(80,400));assert until+n<len(q)
   part=common.copy();part[a:a+until]+=q[:until];part[a+until:a+until+n]+=q[until:until+n]*np.linspace(1,0,n);assert np.array_equal(part[:a+until],sig[:a+until]);cut.append(pool.submit(get,part));owner.append(i)
 af,ac=[np.stack([f.result() for f in jobs]) for jobs in (full,cut)]
assert af.shape==ac.shape==(352,67,42) and np.isfinite(af).all() and np.isfinite(ac).all() and np.all(np.any(af!=ac,axis=(1,2)))
with (D/'pair20.npz').open('xb') as f:np.savez(f,af=af,ac=ac,ids=owner,frac=fractions)
print('verified pairs',af.shape,'count',np.bincount(owner))
