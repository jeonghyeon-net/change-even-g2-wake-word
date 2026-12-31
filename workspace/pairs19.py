from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from prosody16 import *
from collections import defaultdict
texts=['지금 괜찮으세요','날이 참 흐리구나','바로 시작합시다','나 곧 도착해','한 번만 봐주실래요','너무 멀잖아','이쪽으로 오세요','불이 켜졌어','미안하지만','누가 전화했어','어디 있더라','그러고 보니','하나 더 주세요','정말 고맙습니다','어제 무슨 일 있었어','지금 나갈게']
rng=np.random.default_rng(711396);inputs=[]
for j,t in enumerate(texts):
 pre=fade(trim(say(['ko+m4','ko+f3','ko+m5','ko+f5'][j%4],t,int(rng.integers(141,205))),200));has=[];no=[];spans=[]
 for i,y in enumerate(calls):
  sig=rng.normal(0,rng.choice([3,22,80]),64000);sig[40000-len(pre):40000]+=pre*rng.uniform(.55,1.25);begin=40000+int(rng.integers(0,2080));end=begin+len(y);no.append(sig.copy());sig[begin:end]+=y*rng.uniform(.5,1.22);has.append(sig);spans.append((64000*i+(begin+end)//2,64000*i+end+5600))
 inputs.append(([features(np.concatenate(v).clip(-32767,32767)) for v in (has,no)],spans))
def task(pair):
 n,j=pair;w,spans=inputs[j];ra,rb=run((0x1964c,[models[n]],w));ea=np.array(events(ra))*640+2320;eb=np.array(events(rb))*640+2320
 hits=[];outside=0
 for i,(a,b) in enumerate(spans):
  ok=((ea>=a)&(ea<b)).sum();other=((ea>=64000*i)&(ea<64000*(i+1))).sum()-ok;bad=((eb>=64000*i)&(eb<64000*(i+1))).sum();hits.append((int(ok==1 and not other and not bad),int(ok>0),int(other),int(bad)))
 return n,np.sum(hits,axis=0)
counts=defaultdict(lambda:np.zeros(4,int))
with ThreadPoolExecutor(7) as pool:
 for n,row in pool.map(task,[(n,j) for n in models for j in range(len(inputs))]):counts[n]+=row
print('paired (176), clean single, any, outside events, control events')
for n,c in counts.items():print(n,*c)
