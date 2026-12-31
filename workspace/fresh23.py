from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from noise8 import *
models.pop('mix45');models.pop('guard6_64');assert 'calls15_full' in models
rng=np.random.default_rng(698132)
cases={'daily':'도서관은 몇 시까지 열어요|이따 내려가서 가져올게|물이 다 끓었나 봐|보일러 온도 조절했어요|우리 어디서 만나기로 했지|그때 결제했잖아|지하철을 갈아타야 해|수건을 널어 놓았어요|이번 주는 시간이 없는데|커피는 따뜻한 거로 주세요|차 열쇠 어디 뒀지|공원에서 한 바퀴 걸어요|이따가 올 때 알려 줘|바람이 차가워졌어|뚜껑이 잘 안 닫혀|정거장을 지나쳤어요'.split('|'),
'close':'종이에 그려진 고래|고래상어는 물고기래|고래하고 상어는 달라|고래가 바닷속으로 들어갔네|고래보다 크다고|노래야 춤이야|올해가 아니라 내년이야|그러고 그래야지|저 하얀 건 모래야|고려할 게 많구나|고래 싸움에 새우 등 터진다|오늘은 모레가 아니야|서로 다른 거래였어|그래야 하는 거 알아|이건 진짜 모래야|아주 오래 기다렸어'.split('|'),
'call':['고래야']*8}
assert all('고래야' not in t for k,ts in cases.items() if k!='call' for t in ts)
rows=[];total=Counter();path=D/'fresh23.npz'
if not path.exists():
 for voice in ['ko+f1','ko+f3','ko+m4','ko+m7','ko+f4','ko+m5']:
  for rate in [144,175,209]:
   parts=[];marks=[];t=0
   for group,text in rng.permutation([(g,x) for g,arr in cases.items() for x in arr]):
    a=say(voice,str(text),int(rate+rng.integers(-9,10)));lo,hi=np.flatnonzero(abs(a)>100)[[0,-1]];a=a[lo:hi+1]*rng.uniform(.35,1.25);gap=int(rng.integers(6600,14400));parts.extend([np.zeros(gap),a]);t+=gap;marks.append((t,t+len(a)+5600,str(group),str(text)));t+=len(a)
   sig=np.concatenate(parts+[np.zeros(12500)]);sig+=rng.normal(0,rng.choice([3,14,51,84]),len(sig));rows.append((features(sig.clip(-32767,32767)),marks))
 with path.open('xb') as f:np.savez(f,*[w for w,m in rows],labels=json.dumps([m for w,m in rows]))
with np.load(path) as ds:rows=[(ds[f'arr_{i}'],m) for i,m in enumerate(json.loads(str(ds['labels'])))]
for _,m in rows:
 assert all(a[1]<b[0] for a,b in zip(m,m[1:]));total.update(g for a,b,g,t in m)
print('intervals',dict(total))
def trial(pair):
 n,j=pair;w,m=rows[j];r=run((0x1964c,[models[n]],[w]))[0];ev=events(r);assert ev==quick(r);ts=np.array(ev)*640+2320;hits=[(g,t) for lo,hi,g,t in m if ((ts>=lo)&(ts<hi)).any()];c=Counter(g for g,t in hits);c['extra']=len(ev)-sum(c.values());return n,c,Counter(t for g,t in hits if g!='call')
out=defaultdict(Counter);bad=defaultdict(Counter)
with ThreadPoolExecutor(6) as pool:
 for n,c,t in pool.map(trial,[(n,j) for n in models for j in range(len(rows))]):out[n].update(c);bad[n].update(t)
for n,c in out.items():print(n,dict(c),dict(bad[n]))
