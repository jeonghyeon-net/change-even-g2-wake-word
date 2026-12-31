from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
old=(D/'compare2.py').read_text()
exec(old[:old.index('audio,l=corpus()')])
from cal43 import say
import json
from collections import defaultdict
sentences=['고래 인형 어디 있어','고래 지느러미','고래 이름을 알려 줘','고래랑 상어','고래만 보여','고래 떼가 왔어','고래 고래 소리치지 마','고래 책 읽자']
assert all(t not in (D/'prefix_train.py').read_text() for t in sentences)
audio,l=corpus()
with np.load('conversation53.npz') as ds:conv=ds['pcm'][:int(ds['end'])].astype(float)
data=[(a,l) for a in audio]+[(a,[]) for a in (conv,conv+100*np.random.default_rng(530).normal(size=len(conv)))]
rng=np.random.default_rng(935);parts=[];marks=[];n=0
for voice in ['ko+m4','ko+f5','ko+f3','ko+m5']:
 for rate in [141,177]:
  for text in rng.permutation(sentences+['고래야']*4):
   a=say(voice,str(text),rate);u=np.flatnonzero(abs(a)>100);a=a[u[0]:u[-1]+1];gap=int(rng.integers(6400,22100));parts.extend([np.zeros(gap),a]);n+=gap+len(a);marks.append(((n-len(a))/640,n/640+5,'target' if text=='고래야' else 'prefix',str(text)))
a=np.concatenate(parts+[np.zeros(12000)])
print('new',Counter(g for _,_,g,_ in marks),hashlib.sha256(a.tobytes()).hexdigest())
data.extend([(a,marks),(a+rng.normal(0,100,len(a)),marks)])
for _,labels in data:assert all(b<=c for (_,b,_,_),(c,_,_,_) in zip(labels,labels[1:]))
inputs=[features(a) for a,_ in data]
def held(job):
 name,j=job;rows=run((0x1964c,[models[name]],[inputs[j]]))[0];times=np.array(events(rows))+3.625
 labels=data[j][1];counts=Counter(g for lo,hi,g,_ in labels if np.any((lo<=times)&(times<hi)))
 counts['extra']=len(times)-sum(counts.values());return name,j,counts
merged=defaultdict(Counter)
with ThreadPoolExecutor(10) as pool:
 for name,j,counts in pool.map(held,[(n,j) for n in models for j in range(6)]):
  merged[name,j//2].update(counts)
  if j%2: print(name,['verify','conversation','new'][j//2],dict(merged[name,j//2]),flush=True)
