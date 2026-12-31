from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
src=(D/'compare2.py').read_text();exec(src[:src.index('x=np.frombuffer')]+src[src.index('base=evenota'):src.index('rng=')]+src[src.index('probe=Probe'):src.index('def evaluate')])
from cal43 import say
import json
from collections import defaultdict
im=evenota.extract((D/'guard8.bin').read_bytes(),KEY)
assert hashlib.sha256(im).hexdigest()=='63aa713ca82d90798a3a486b22bb3efc11c47ea3192f6dde8a064faf361941c2'
models['guard6_64']=im

def quiet(seed,n=60):
 rng=np.random.default_rng(seed);size=16000*n;t=np.arange(size)/16000
 yield 'silence',np.zeros(size)
 def band(c,w):
  f=np.fft.rfftfreq(size,1/16000);a=np.fft.irfft(np.fft.rfft(rng.normal(size=size))*np.exp(-.5*((f-c)/w)**2));return a/a.std()
 def level():return 10**np.interp(t,np.arange(n+1),rng.uniform(.2,2.75,n+1))
 yield 'low',np.rint(rng.normal(size=size)*np.repeat(np.geomspace(.15,24,n),16000))
 yield 'wide',rng.normal(size=size)*level()
 yield 'hum',band(0,140)*level()+rng.normal(size=size)*3+np.sin(2*np.pi*60*t)*level()
 yield 'air',band(500,650)*level()+band(150,120)*level()+rng.normal(size=size)*8
 yield 'steps',rng.normal(size=size)*np.repeat(rng.choice([0,0,1,5,40,200,700],n*5),3200)
 for kind in ['click','rustle','bump','tone']:
  a=rng.normal(size=size)*rng.choice([2,10,30,90]);
  for j in range(2*n-1):
   k=int(j*8000+rng.integers(0,6400));m=6400;u=np.arange(m)/16000;f=rng.uniform(160,3500);amp=rng.uniform(200,4900)
   if kind=='tone':b=np.sin(2*np.pi*f*u)*np.hanning(m)
   elif kind=='bump':b=np.sin(2*np.pi*rng.uniform(70,360)*u)*np.exp(-u*rng.uniform(10,70))
   elif kind=='rustle':b=rng.normal(size=m)*np.hanning(m)*(.5+.5*np.sin(u*300))
   else:b=rng.normal(size=m)*np.exp(-u*rng.uniform(60,860))
   a[k:k+m]+=b*amp
  yield kind,a.clip(-32767,32767)

def speech():
 rng=np.random.default_rng(83521)
 words={'ge':['게']*5,'ne':['네']*5,'short':['개','내','예','왜','그래','네네','그게','이게','좋네','그러게'],'in':['이게 더 빠르네요','맞는 게 없는데요','그게 정확히 뭐예요','네 바로 보낼게요','시간이 다 됐네','이거 되겠네','저기 있는 게 맞아요','네 확인하겠습니다'],'other':['어디까지 했어요','잠깐만 기다려요','회의 자료 좀 주세요','어제 퇴근했어요','커피 한 잔 하실래요','일단 먼저 가세요','두 시 반에 봐요','오늘 아침에 도착했어요'],'target':['고래야']*6}
 for v in ['ko+m4','ko+m5','ko+f3','ko+f5']:
  pieces=[];marks=[];i=0
  for rate in [123,153,174,201]:
   for gr,text in rng.permutation([(g,t) for g,l in words.items() for t in l]):
    a=say(v,str(text),rate);u=np.flatnonzero(abs(a)>100);a=a[u[0]:u[-1]+1];gap=int(rng.integers(11840,23000));pieces.extend([np.zeros(gap),a]);i+=gap;marks.append((i/640,(i+len(a))/640+8,str(gr),str(text)));i+=len(a)
  y=np.concatenate(pieces+[np.zeros(12800)])
  for sd in [0,73]:yield y+rng.normal(0,sd,len(y)),marks

def bench():
 cache=D/'quiet_eval8.npz'
 if not cache.exists():
  data={k:features(x) for k,x in quiet(884)};labels=[]
  for j,(a,l) in enumerate(speech()):data['s'+str(j)]=features(a);labels.append(l)
  with cache.open('xb') as f:np.savez(f,labels=json.dumps(labels),**data)
 with np.load(cache,allow_pickle=False) as ds:
  data={k:ds[k] for k in ds.files if k!='labels'};labels=json.loads(str(ds['labels']))
 print('denoms',Counter(g for l in labels for a,b,g,t in l));assert all(x[1]<y[0] for l in labels for x,y in zip(l,l[1:]))
 def task(task):
  k,n=task;r=run((0x1964c,[models[n]],[data[k]]))[0];ts=np.array(events(r))+3.625;c=Counter();by=Counter()
  if k[0]=='s' and k[1:].isdigit():
   for a,b,g,t in labels[int(k[1:])]:
    if any((ts>=a)&(ts<b)):c[g]+=1;by[t]+=1
   c['extra']+=len(ts)-sum(c.values())
  return k,n,len(ts),round(float(r[:,0].max()),4),c,by
 counts=defaultdict(Counter);words=defaultdict(Counter)
 with ThreadPoolExecutor(9) as p:
  for k,n,j,m,c,by in p.map(task,[(k,n) for n in models for k in data]):
   if not c:print(n,k,j,m,flush=True)
   counts[n].update(c);words[n].update(by)
 for n in models:print(n,dict(counts[n]),dict(words[n]))
if __name__=='__main__':bench()
