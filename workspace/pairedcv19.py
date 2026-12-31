from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
exec((D/'pairs19.py').read_text().split('def task(pair):')[0]);models.pop('calls15_full')
splits=np.array_split(np.arange(len(calls)),4);assert len(calls)==11
# Split only at four-second boundaries, fresh state before each held-out group.
def task(job):
 n,j=job;w,spans=inputs[j];idx=splits[int(n[-1])];lo=idx[0];hi=idx[-1]+1
 wa,wb=[m[100*lo:100*hi-3] for m in w];assert wa.shape==wb.shape and len(wa)==len(idx)*100-3
 ra,rb=run((0x1964c,[models[n]],[wa,wb]));ea=np.array(events(ra))*640+2320+64000*lo;eb=np.array(events(rb))*640+2320+64000*lo
 hits=[]
 for i in idx:
  a,b=spans[i];ok=((ea>=a)&(ea<b)).sum();other=((ea>=64000*i)&(ea<64000*(i+1))).sum()-ok;bad=((eb>=64000*i)&(eb<64000*(i+1))).sum();hits.append((1,int(ok==1 and not other and not bad),int(ok>0),int(other),int(bad)))
 return n.split('_fold')[0],np.sum(hits,axis=0)
counts=defaultdict(lambda:np.zeros(5,int))
with ThreadPoolExecutor(9) as pool:
 for n,row in pool.map(task,[(n,j) for n in models for j in range(len(inputs))]):counts[n]+=row
for n,c in counts.items():assert c[0]==176;print(n,*c)
