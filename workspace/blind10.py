from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from noise8 import *
import releases46 as rr,inspect
exec(inspect.getsource(rr.run).replace('timeout=180','timeout=540'),rr.__dict__)
models.pop('mix45');models['stock']=base
assert len(models)==3
assert not any(a&b for a,b in combinations([set(np.load(D/f'esc8_{f}.npz')['src']) for f in range(1,6)],2))
# Unseen sentence audio, mixed with neutral answers and target calls. No training on this set.
sentences='여기 계산 부탁드려요|다들 식사하러 가셨는데요|혹시 버스 몇 번 타세요|담당자한테 물어봤어요|이제 다 끝난 줄 알았어|아직 방법을 못 찾았어요|그걸 내일 받아도 될까요|사진 한 장 찍어 줘|토요일에는 약속이 있어서요|주소 한번 불러 주세요|나도 그거 봤어|점심에 비빔밥 먹을까|잘 들리시나요|그건 딱 맞는 얘긴데|연말이라 그런가 보네요|다음 역에서 내리면 돼|짐이 생각보다 많구나|컴퓨터 지금 안 켜져요|아이스 아메리카노 하나 주세요|오늘 다들 고생하셨어요|이번에는 어땠어요|신호 바뀌면 건너자|조금 더 크게 해 줄래요|그럼 저녁에 연락드릴게요'.split('|')
texts=[('daily',t) for t in sentences]+[('brief',t) for t in '알겠네 있네 됐죠 맞아요 안녕 괜찮아 거기 어때 그래서요 그래 그래요 맞지 네 게'.split()]+[('near',t) for t in ['고래는 포유류예요','고래가 물속에 있어','노래야','그래야 해','그래요','오래간만이야','고래상어','고래']]+[('wake','고래야')]*8
rng=np.random.default_rng(596011);data={};labels={}
for i,voice in enumerate(['ko+m4','ko+f5','ko+m5','ko+f3']):
 pcm=[];t=0;l=[]
 for rate in [140,193]:
  for g,txt in rng.permutation(texts):
   a=say(voice,str(txt),int(rate+rng.integers(-9,9)));lo,hi=np.flatnonzero(abs(a)>100)[[0,-1]];a=a[lo:hi+1]*rng.uniform(.44,1.04);gap=int(rng.integers(7200,21600));pcm.extend([np.zeros(gap),a]);t+=gap;l.append((t/640,(t+len(a))/640+8,str(g)));t+=len(a)
 sig=np.concatenate(pcm+[np.zeros(9800)]);assert all(a[1]<b[0] for a,b in zip(l,l[1:]))
 for sd in [0,68]:
  k=f'talk{i}_{sd}';labels[k]=l;data[k]=features((sig+rng.normal(0,sd,len(sig))).clip(-32767,32767))
print('intervals',Counter(g for l in labels.values() for _,_,g in l))
for mode in ['orig','soft','mid']:data[mode]=features(env(3,mode)[0])
def task(pair):
 n,k=pair;row=rr.run((0x1964c,[models[n]],[data[k]]))[0];ev=events(row);ts=np.array(ev)+3.625;c=Counter()
 if k in labels:
  c.update(g for a,b,g in labels[k] if ((ts>=a)&(ts<b)).any());c['extra']+=len(ev)-sum(c.values())
 else:c[k]=len(ev)
 return n,c
counts=defaultdict(Counter)
with ThreadPoolExecutor(8) as pool:
 for n,c in pool.map(task,[(n,k) for k in data for n in models]):counts[n].update(c)
for n,c in counts.items():print(n,dict(c))
