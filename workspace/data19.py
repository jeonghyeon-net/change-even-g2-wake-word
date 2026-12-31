from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from prosody16 import *
from projection30 import capture
rng=np.random.default_rng(191094)
texts='문 좀 닫아 줄래|커피 한 잔 줄래|조금만 기다려 줄래|장갑 가져올래|비가 오네|길을 모르겠네|여기 많이 밀리네|여기 공기 좋네|정말 오래 걸리네|계속 막히는데|고래 보러 가자|고래야말로'.split('|')[:-1]
texts+='고래 등 위에|고래 밥 먹자|고래가 헤엄친다|고래 그림 그릴래|고래에 대해 알자|고래와 상어|그 얘기 하지 마|여기 몇 명 남았니|시간 좀 남았나요|내용 적어 줘|번호를 남겨 주세요|기록해 줘|요즘 어떻게 지내니|지하철 언제 오지|얼마나 더 가야 해|오늘 뭐 할 거야|지난번이 언제야|우리 언제 또 봐|지금 바로 가야 돼|이거는 왜 그래요|내가 보낸 거야|원래 그래요|다 같이 노래해|노래 하나만 더|내일 모레야|오래 있었어|거래하러 가|고래라니|이거 그래야 돼|내일 갈래요|그럴래|우리 뭐 먹을래|바람 좀 쐴래|물 좀 떠 올래|어디까지 왔니|거래량 알려줘|고래 소리 들리네|계산해 줄래|오늘은 어때요|우리 집 앞이야|게임 언제 끝나|근처 어디야|어디로 갈 거야|저기야|그대로네|가야 해|거기서 기다려|모레 약속 있어|우리 갈까|잘 모르겠어|말 좀 해 봐|잠깐 끌게요|이거 맞죠|같이 먹어요|나 갈게요|편하게 해|저기요 뭐 하세요|그래서 말이야|올해야|그래야지|도대체 뭐래|지금 몇 시인지 아니|이제 그만할래'.split('|')
assert not any('고래야' in t for t in texts)
voices=['ko','ko+f1','ko+f2','ko+f4','ko+m1','ko+m2','ko+m3','ko+m6','ko+m7']
def render(y):return capture(features(y.clip(-32767,32767)),stock.read_bytes(),early=True)[0].astype('<f2')
with ThreadPoolExecutor(9) as pool:
 neg=[];starts=[]
 for voice in voices:
  for rate in [128,166,203]:
   parts=[]
   for t in rng.permutation(texts):
    y=fade(trim(say(voice,str(t),int(rate+rng.integers(-15,16))),180));parts.extend([np.zeros(int(rng.choice([0,1500,4000,9300,12300,18800]))),y*rng.uniform(.32,1.2)])
    if len(y)<23000:starts.append(y)
   sig=np.concatenate(parts+[np.zeros(16000)]);neg.append(pool.submit(render,sig+rng.normal(0,rng.choice([0,9,37,85]),len(sig))))
 pos=[];owners=[]
 with np.load(D/'esc8_2.npz') as ds:noise=ds['a'].astype(float)
 for i,y in enumerate(calls):
  for j in range(48):
   # Shorter onset or normal duration; independent time alignment, background and spectral colour.
   cut=len(y)//3;ratio=rng.uniform(1.,1.45) if j%3 else rng.uniform(.88,1.06);t=np.r_[np.arange(0,cut,ratio),np.arange(cut,len(y),rng.uniform(.91,1.12))]
   q=fade(np.interp(t,np.arange(len(y)),y));sig=np.zeros(44800);end=33920+int(rng.integers(-320,320));beg=end-len(q);sig[beg:end]=q*rng.uniform(.33,1.38)
   if j%2:
    pre=starts[rng.integers(len(starts))];e=beg-int(rng.choice([0,300,900,2700,5700,8700]));k=min(e,len(pre));sig[e-k:e]=pre[-k:]*rng.uniform(.28,1.25)
   curve=np.exp(np.interp(np.fft.rfftfreq(len(sig),1/16000),[0,130,300,650,1000,2200,3500,6000,8000],rng.normal(0,.28,9)));sig=np.fft.irfft(np.fft.rfft(sig)*curve,len(sig));sig+=rng.normal(0,rng.choice([0,1,5,55,110]),len(sig))
   if j%4<2:
    b=noise[rng.integers(len(noise))];l=rng.integers(len(b)-len(sig));sig+=b[l:l+len(sig)]*rng.uniform(14,370)/max(1,b.std())
   pos.append(pool.submit(render,sig));owners.append(i)
 a=np.stack([f.result() for f in pos]);b=[f.result() for f in neg];assert a.shape==(528,67,42) and np.isfinite(a).all() and all(np.isfinite(z).all() for z in b)
 print('positive',a.shape,'negative windows',sum(map(len,b)),'phrases',len(texts))
 with (D/'data19.npz').open('xb') as f:np.savez(f,positive=a,owners=owners,**{str(i):z for i,z in enumerate(b)})
