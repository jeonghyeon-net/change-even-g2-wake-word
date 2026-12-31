from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
program8=(D/'head6_train.py').read_text()
exec(program8[:program8.index('keep=ns')].replace('short28.raw','guard6_64.raw').replace('9706','89113'))
from noise8 import env,quiet
streams=[]
for fold in [1,2]:
 for mode in ['orig','soft','mid']:
  pcm,_=env(fold,mode);streams.extend(np.split(pcm,4))
for seed in [583,1264,6611]:streams.extend(y for key,y in quiet(seed) if key!='silence')
streams.append(np.zeros(48000))
with ThreadPoolExecutor(7) as pool:bg=np.vstack(list(pool.map(get,streams)))
print('env windows',len(bg),sum(bg@q+bias>.273));del streams
streams=[]
for v in ['ko','ko+f4','ko+m1','ko+f1','ko+m3','ko+m2','ko+f2']:
 pieces=[]
 for rate in (119,145,166,185,211):
  for text in rand.permutation(['게','네','개','내','계','예','왜','그게','이게','그래','그거','그래서','그렇네','그런가요','되네','됐네','그러게요','그게 아니라','요게 맞습니다','받을게','내가 갈게','네네 알겠어요','혹시 모르겠는데요','회의 끝나고 얘기하자','다음에 또 와','언제 와요','끝내고 나갈게','저녁에 같이 가요','Hey Even','헤이 이븐','Hi Even','하이 이븐']):
   a=say('en-us' if text.isascii() else v,str(text),int(rate+rand.integers(-6,7)));idx=np.flatnonzero(abs(a)>100);a=a[idx[0]:idx[-1]+1];pieces.extend([np.zeros(int(rand.integers(700,15800))),a*rand.uniform(.55,1.2)])
 y=np.concatenate(pieces+[np.zeros(9000)])
 for sd in [0,66]:streams.append(y+rand.normal(0,sd,len(y)))
with ThreadPoolExecutor(7) as pool:talk=np.vstack(list(pool.map(get,streams)))
print('talk windows',len(talk),sum(talk@q+bias>.273));del streams
with (D/'train8.npz').open('xb') as f:np.savez(f,neg=neg,pos=pos,protect=protect,bg=bg,talk=talk)
