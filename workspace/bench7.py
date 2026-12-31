from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
src=(D/'compare2.py').read_text();exec(src[:src.index('x=np.frombuffer')]+src[src.index('base=evenota'):src.index('rng=')]+src[src.index('probe=Probe'):src.index('def evaluate')])
import json
from cal43 import say
from collections import defaultdict
cache=D/'testset7.npz'
if not cache.exists():
 src=(D/'prefix_eval.py').read_text();exec(src[src.index('sentences='):src.index('inputs=[features')]);
 rng=np.random.default_rng(907);parts=[];marks=[];n=0
 for voice in ['ko+m4','ko+f5','ko+f3','ko+m5']:
  for rate in [131,162,185,199]:
   for text in rng.permutation(['Hey Even','Hi Even','헤이 이븐','하이 이븐']*4+['고래야']*5+['고래 구경 가자','고래 얘기 재밌어','고래도 숨을 쉬나요','고래 모양이네','그럼 내일 보자','밥 먹으러 갈까','티비 꺼 줄래','몇 분 남았어']):
    t=str(text);a=say('en-us' if t.isascii() else voice,t,rate);u=np.flatnonzero(abs(a)>100);a=a[u[0]:u[-1]+1];gap=int(rng.integers(6000,25000));parts.extend([np.zeros(gap),a]);n+=gap+len(a);g='target' if t=='고래야' else 'old' if t in ['Hey Even','Hi Even','헤이 이븐','하이 이븐'] else 'prefix' if t.startswith('고래') else 'daily';marks.append(((n-len(a))/640,n/640+5,g,t))
 a=np.concatenate(parts+[np.zeros(12000)]);data.extend([(a,marks),(a+rng.normal(0,100,len(a)),marks)])
 with cache.open('xb') as f:np.savez(f,labels=json.dumps([l for _,l in data]),**{str(i):features(a) for i,(a,_) in enumerate(data)})
with np.load(cache,allow_pickle=False) as ds:
 labels=json.loads(str(ds['labels']));inputs=[ds[str(i)] for i in range(len(labels))]
for i,l in enumerate(labels):
 assert all(b<=c for (_,b,_,_),(c,_,_,_) in zip(l,l[1:]));assert len(inputs[i])>0
 if i%2==0:print(i,Counter(g for _,_,g,_ in l),Counter(t for _,_,g,t in l if g=='old'))
def task(job):
 name,i=job;row=run((0x1964c,[models[name]],[inputs[i]]))[0];ts=np.array(events(row))+3.625
 hits=[(g,t) for a,b,g,t in labels[i] if ((ts>=a)&(ts<b)).any()];c=Counter(g for g,t in hits);c['extra']=len(ts)-len(hits);c.update(t for g,t in hits if g=='old');return name,i,c
counts=defaultdict(Counter)
with ThreadPoolExecutor(10) as p:
 for name,i,c in p.map(task,[(k,j) for k in models for j in range(8)]):
  counts[name,i//2].update(c)
  if i%2:print(name,['verify','conv','prefix','new'][i//2],dict(counts[name,i//2]),flush=True)
