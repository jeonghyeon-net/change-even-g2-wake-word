from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from noise8 import *
models.pop('mix45');models.pop('guard6_64');assert 'calls15_full' in models
rng=np.random.default_rng(205179)
cases={
'daily':'오늘 진짜 덥다|퇴근하고 같이 걸을까|책상 위에 뒀어요|엘리베이터 몇 층이야|저쪽 문은 잠겨 있네요|그 말은 나도 들었어|물 한 잔 부탁해요|창가 쪽에 앉을게요|지금쯤 오고 있을걸|올해는 눈이 많이 오네|두 번째 거로 할게요|밝기를 조금 낮춰 주세요|볼륨 낮춰 줄 수 있어|그걸 어떻게 알았지|아래쪽을 눌러야지|전화는 이따 다시 할래|버스가 또 늦나 봐|근처에 주차할 데 있어|여기서 조금 더 기다리지|원하시는 게 있으세요|그냥 살펴보는 중이에요|먼저 연락해 볼게요|저녁은 밖에서 먹자|출발할 때 전화해 줘'.split('|'),
'close':'오늘이 모레야|어제 부른 노래야|이게 원래야|그건 큰 거래야|지금은 나갈 차례야|그래야 나중에 편하지|고래 꼬리 봐|저기 고래다|고래를 본 적 있어|큰 고래 한 마리|아니 그걸 왜 해|그게 내일이래|그래도 될까요|오늘 거래 끝났어요|저기 가는 게 어때|들어갈래요'.split('|'),
'short':'개 게 네 가요 넵 응 그게 내가 그래 아냐 알아 요새 왜요 그러네 가자 갈게'.split(),
'call':['고래야']*10}
assert all('고래야' not in t for k,ts in cases.items() if k!='call' for t in ts)
rows=[];total=Counter()
for voice in ['ko+f3','ko+f5','ko+m4','ko+m5']:
 for rate in [137,178,216]:
  parts=[];marks=[];t=0
  for group,text in rng.permutation([(g,x) for g,arr in cases.items() for x in arr]):
   a=say(voice,str(text),int(rate+rng.integers(-8,8)));lo,hi=np.flatnonzero(abs(a)>100)[[0,-1]];a=a[lo:hi+1]*rng.uniform(.39,1.21);g=int(rng.integers(7500,17600));parts.extend([np.zeros(g),a]);t+=g;marks.append((t,t+len(a)+5600,str(group)));t+=len(a);total[str(group)]+=1
  sig=np.concatenate(parts+[np.zeros(12500)]);sig+=rng.normal(0,rng.choice([1,8,33,64,110]),len(sig));rows.append((features(sig.clip(-32767,32767)),marks))
print('intervals',dict(total))
def trial(pair):
 n,j=pair;w,m=rows[j];r=run((0x1964c,[models[n]],[w]))[0];ev=events(r);assert ev==quick(r);ts=np.array(ev)*640+2320;c=Counter(g for lo,hi,g in m if ((ts>=lo)&(ts<hi)).any());c['extra']=len(ev)-sum(c.values());return n,c
out=defaultdict(Counter)
with ThreadPoolExecutor(7) as pool:
 for n,c in pool.map(trial,[(n,j) for n in models for j in range(len(rows))]):out[n].update(c)
for n,c in out.items():print(n,dict(c))
