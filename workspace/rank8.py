from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from noise8 import *
from concurrent.futures import as_completed
with np.load(D/'quiet_eval8.npz') as ds:
 data={k:ds[k] for k in ds.files if k!='labels'};labels=json.loads(str(ds['labels']))
for mode in ['orig','soft','mid']:data[mode]=features(env(5,mode)[0])

def bench_task(n,k):
 r=run((0x1964c,[models[n]],[data[k]]))[0];ts=np.array(quick(r))+3.625;c=Counter()
 if k.startswith('s') and k[1:].isdigit():
  for a,b,g,t in labels[int(k[1:])]:
   if np.any((ts>=a)&(ts<b)):c[g]+=1
  c['extra']+=len(ts)-sum(c.values())
 elif k in ['orig','soft','mid']:c[k]=len(ts)
 else:c['noise']=len(ts)
 return c
if __name__=='__main__':
 with ThreadPoolExecutor(10) as p:
  for n in models:
   c=Counter()
   for m in p.map(lambda k:bench_task(n,k),data):c.update(m)
   print(n,dict(c),'non-target',sum(c[k] for k in ['short','ge','ne','in','other','extra']),flush=True)
