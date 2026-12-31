from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from prosody16 import *
models.pop('calls15_full');splits=np.array_split(np.arange(11),4);assert all('_fold' in n for n in models)
levels=[.55,.70,.80,.85,1.];inputs={};marks={}
for j,inds in enumerate(splits):
 for frac in levels:
  marks[j,frac]=[];arr=[];t=0
  for i in inds:
   a,b=peaks[i];span=x[a*160:b*160].copy();l=round(len(span)*frac);span[l:]*=np.clip(1-np.arange(len(span)-l)/240,0,1)
   for phase in range(8):
    y=np.zeros(38400);end=24800+80*phase;beg=end-len(span);y[beg:end]=span;y[beg-1600:beg]=x[a*160-1600:a*160];y[end:end+1600]=x[b*160:b*160+1600];arr.append(y);marks[j,frac].append((t+beg,t+end+5600));t+=len(y)
  inputs[j,frac]=features(np.concatenate(arr))
def one(name):
 j=int(name[-1]);rr=run((0x1964c,[models[name]],[inputs[j,f] for f in levels]));out=[]
 for f,r in zip(levels,rr,strict=True):
  ts=np.array(events(r))*640+2320;hits=sum(int(((ts>=lo)&(ts<hi)).any()) for lo,hi in marks[j,f]);out.append([len(marks[j,f]),hits,len(ts)-hits])
 return name.split('_fold')[0],np.array(out)
res={}
with ThreadPoolExecutor(8) as pool:
 for tag,a in pool.map(one,models):res[tag]=res.get(tag,0)+a
for tag,v in res.items():
 assert np.all(v[:,0]==88);print(tag,levels,'hits',v[:,1].tolist(),'extra',v[:,2].tolist())
