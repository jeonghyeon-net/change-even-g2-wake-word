from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from prosody16 import *
from projection30 import capture
rng=np.random.default_rng(91637)
voices=['ko+m1','ko','ko+f2','ko+f1','ko+m3','ko+f4']
lead=[fade(trim(say(v,t,int(rng.integers(130,205))),230)) for v in voices for t in ('헤이 이븐','하이 이븐','네 알겠습니다','저기요','그래','왜','내일 아침에','일단','잠깐만','안녕','그런데','잘 모르겠어요')]
other=[fade(trim(say(v,t,int(rng.integers(130,205))),230)) for v in voices for t in ('고래','고래가','고래는','고래 그림','그래야','거래야','노래야','오래야','그래','이게','그래요','그게','이렇게','제가요','고래를 봐요','네 맞아요','어떻게 해요','그러네요')]

def choose(a):return a[rng.integers(len(a))]
def stretch(a):
 speed=rng.uniform(.94,1.07);return np.interp(np.arange(0,len(a),speed),np.arange(len(a)),a)
def pair(v,u,gap):
 end=33920+int(rng.integers(-320,320));sig=rng.normal(0,choose([3,17,38,80,110]),44800);end1=end-len(v)-int(gap*16);assert end1>0
 if len(u):
  t=min(len(u),end1);sig[end1-t:end1]+=u[-t:]*rng.uniform(.42,1.48)
 sig[end-len(v):end]+=v*rng.uniform(.52,1.33)
 return sig.clip(-32767,32767)
pcs=[];ids=[]
for i,y in enumerate(calls):
 # Same utterance only for repeated pairs. Other leads are synthetic.
 for j in range(40):
  q=y if j%3==0 else stretch(y)
  if j%5==2:q=fade(rubber(y,rng.uniform(.9,1.1),rng.uniform(.88,1.19)))
  if j%5==4:q=fade(rubber(y,1,rng.uniform(1.12,1.29)))
  leadin=choose(lead) if j%4<=1 else (stretch(y) if j%4==2 else np.zeros(0))
  if j%4==3 and j>10:leadin=choose(other)
  pcs.append(pair(q,leadin,choose([0,0,0,20,40,75,120,200,300,520])));ids.append(i)
for j in range(600):
 pcs.append(pair(choose(other if j%3 else lead),choose(lead),choose([0,0,20,40,100,190,350])));ids.append(-1)
# Capture on the host in batches, retaining separate histories for each example.
def cap(a):return capture(features(a),stock.read_bytes(),early=True)[0].astype('<f2')
with ThreadPoolExecutor(8) as pool:z=np.stack(list(pool.map(cap,pcs)))
assert z.shape==(1040,67,42) and np.isfinite(z).all()
with (D/'context16.npz').open('xb') as f:np.savez(f,z=z,ids=ids)
print('pairs',z.shape,'real-derived per call',np.bincount(np.maximum(ids,-1)+1))
