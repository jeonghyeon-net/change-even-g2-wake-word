from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from noise8 import *
from projection30 import capture
r=np.random.default_rng(99187)
short='응 어 왜 그래 게 네 네네 내 개 왜요 넵 그러게 내가 그런가 이게 그게 이거 저거 그럼 그거 너네 가네 되네 좋네 괜찮네 예 됐네 그래요 걸어 고래 노래 오래 거래 구래 고래가 그래야 그래서 올게 얘네 확인'.split()
phrases='오늘은 좀 늦을 것 같아|어제 저녁에 도착했는데요|언제 끝날 예정인가요|조금만 더 보고 갈래요|잠깐 어디 갔다 올게|아침에 뭘 먹었어|일단 거기 계세요|먼저 가고 있을게요|시간이 벌써 이렇게 됐네|이제 준비가 다 됐네요|그게 안 되는 거예요|저기 새로 생긴 가게야|네 확인해 보겠습니다|네 한번 봐 볼게요|이제 거의 다 왔어요|다 아는 사람이야|그렇게 해 주세요|어디야 지금 가는 길이야|이거 얼마야|고래가 있는 그림이야|내가 알던 노래야|너무 오래 기다렸어요|오늘 회의 몇 시예요|지금 진행 상황이 어떻게 돼요|다음 주에 다시 얘기해요|지금 연결할 수 있어요|업데이트 시간 알려 줘|여기 있던 게 맞아요|그쪽으로 가야겠네|지금 바로 보낼게요|그래야 하는 거야|아니 뭐가 문제야|어디서 만날까요|오랜만에 보네|아이고 큰일 났네|이따 봐요|왜 그러는데|나 먼저 들어갈게|다음에 한번 가자|지금 내려가요|불 좀 꺼 줄래|그대로 놔둬|걸어서 갈 거야|오늘 날씨 좋은데|이게 어떻게 된 일이야|오 네 감사합니다|거래 내역 보여 주세요|지금 뭐 하고 있었어|회의실에 들어가요|그 얘기는 나중에 해요|어디가 제일 가까워요|이건 왜 이렇게 오래 걸려요'.split('|')
# Equalized floors and gains, independent seeds and order within training folds only.
def streams():
 for fold in [1,2]:
  with np.load(D/f'esc8_{fold}.npz') as ds:a=ds['a'].astype(float)
  for floor in [4,27]:
   b=a[r.permutation(len(a))];b*=np.exp(r.uniform(np.log(10*floor),np.log(65*floor),(len(b),1)))/np.maximum(1,b.std(1,keepdims=True));b+=r.normal(0,floor,b.shape)
   for seg in np.split(b.reshape(-1),4):yield 0,seg.clip(-32767,32767)
 for g,words in [(1,short),(2,phrases)]:
  for voice in ['ko','ko+f1','ko+f2','ko+f4','ko+m1','ko+m2','ko+m3','ko+m6','ko+m7']:
   for speed in [135,186]:
    seg=[]
    for text in r.permutation(words):
     a=say(voice,str(text),int(speed+r.integers(-19,18)));lo,hi=np.flatnonzero(abs(a)>100)[[0,-1]];seg.extend([np.zeros(int(r.integers(3000,18500))),a[lo:hi+1]*r.uniform(.35,1.12)])
    a=np.concatenate(seg+[np.zeros(9000)]);sd=r.choice([0,0,5,32,66,106]);yield g,(a+r.normal(0,sd,len(a))).clip(-32767,32767)
raw=apply(stock.read_bytes(),(D/'joint9_noise.raw').read_bytes(),True,True)
def get(job):
 g,a=job;return g,capture(features(a),raw,early=True)[0].astype('<f2')
with ThreadPoolExecutor(7) as pool:items=list(pool.map(get,streams()))
with (D/'extra10.npz').open('xb') as out:np.savez(out,groups=[g for g,z in items],**{str(i):z for i,(g,z) in enumerate(items)})
print('extra train',[(g,sum(len(z) for k,z in items if g==k)) for g in range(3)])
