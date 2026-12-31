from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
src=(D/'compare2.py').read_text();exec(src[:src.index('rng=')]);exec(src[src.index('probe=Probe'):src.index('def evaluate')])
from cal43 import say
rng=np.random.default_rng(4097)
phrases=['내일은 따뜻하게 입고 나가','옷장 안에 있을 거예요','오후에 시간 있으세요','운동하러 가는 길이에요','같이 밥 먹으러 가요','불 좀 꺼 줄 수 있어요','현관 앞에 두고 가세요','오늘도 즐거웠어요','조금만 더 크게 말해 줄래요','주말에 영화 보러 가자','다음 정류장이 어디야','집에 오면 연락해']
N=48
blocks=[]
for j in range(N):
 a=say(['ko+f5','ko+m4','ko+m5','ko+f3'][j//12],phrases[j%12],int(rng.integers(132,182)))
 a=a[:np.flatnonzero(abs(a)>100)[-1]+1]
 blocks.append(np.pad(a,(int(rng.integers(3200,58000)),int(rng.integers(1200,13600)))))
start=np.cumsum([len(a) for a in blocks])+np.arange(N)*len(x)
assert np.all(np.diff(start)>len(x))
inputs={}
for mode in ['silence','noise','dialog']:
 for flag in [True,False]:
  voice=x.copy() if flag else np.zeros_like(x)
  signal=np.concatenate([np.r_[a if mode=='dialog' else np.zeros_like(a),voice] for a in blocks]+[np.zeros(24000)])
  if mode=='noise':signal+=np.random.default_rng(1445).normal(0,100,len(signal))
  inputs[mode,flag]=features(signal)
  if flag:print(mode,round(len(signal)/16000,2),'seconds',len(inputs[mode,flag]),'windows',flush=True)
print('start phases',len(set(start%640)))
def measure(times):
 delta=times[:,None]-start[None,:]
 inside=(delta>=8960)&(delta<=23360);late=(delta>23360)&(delta<=len(x)+3200)
 assert np.all((inside|late).sum(1)<=1)
 counts=inside.sum(0)
 return tuple(map(int,((counts==1).sum(),(counts==0).sum(),(counts>1).sum(),late.sum(),len(times)-inside.sum()-late.sum())))
assert measure(start.copy()+9800)==(48,0,0,0,0)
assert measure(np.r_[start+9800,start[0]+14000,start[1]+25000,88])==(47,0,1,1,1)
assert measure(np.array([],int))==(0,48,0,0,0)
def worker(job):
 name,mode,flag=job;rows=run((0x1964c,[models[name]],[inputs[mode,flag]]))[0];out=[]
 for adj in (0,150):
  times=np.array(events(rows,adj),int)*640+2320
  out.append(measure(times) if flag else len(times))
 return name,mode,flag,out
with ThreadPoolExecutor(9) as pool:
 for result in pool.map(worker,[(n,mode,flag) for n in models for mode,flag in inputs]):print(*result,flush=True)
