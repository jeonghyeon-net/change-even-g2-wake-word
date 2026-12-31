from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from prosody16 import *
import prosody16 as p
# Compare approximate first-third duration at fixed end time, keeping later samples identical.
def splice(y,sign):
 pos=len(y)//5;w=320;idx=np.arange(pos-w//2,pos+w//2);lags=np.arange(480,801)
 l=idx[None,:]-lags[:,None]//2;r=l+lags[:,None]
 assert l.min()>=0 and r.max()<len(y)*.4
 a=y[l];b=y[r];cor=(a*b).sum(1)/np.maximum(1,np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1));k=cor.argmax();i=l[k,0];j=r[k,0]
 if sign>0:i,j=j,i
 t=np.linspace(0,1,w);z=np.r_[y[:i],y[i:i+w]*(1-t)+y[j:j+w]*t,y[j+w:]];assert np.array_equal(z[-len(y)//2:],y[-len(y)//2:]);return z
rows={}
for i,y in enumerate(calls):
 for nm,q in [('earlyshort',splice(y,-1)),('normal',y),('earlylong',splice(y,1))]:
  for d in range(0,640,80):
   b=36800+d;a=b-len(q);sig=np.zeros(48000);sig[a:b]=q;rows.setdefault(nm,[]).append((features(sig),a,b))
p.poolin=rows
with ThreadPoolExecutor(8) as pool:
 for row in pool.map(check,[(n,k) for n in models for k in rows]):print(*row,flush=True)
