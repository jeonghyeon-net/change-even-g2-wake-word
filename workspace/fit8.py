from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
import numpy as np
from stream27 import mask,stock
from check31 import apply
from concurrent.futures import ThreadPoolExecutor
D = WORK
h=(D/'guard6_64.raw').read_bytes();first=np.nonzero(mask)[1]==0
q=np.frombuffer(h,'u1',250,4)[first].astype(float)-127
bias=float(np.frombuffer(h,'<f2',1)[0])
with np.load(D/'train8.npz') as ds:neg,pos,protect,bg,talk=(ds[k] for k in ['neg','pos','protect','bg','talk'])
N=np.vstack([bg,talk,neg]);P=np.vstack([protect,pos]);ns=N@q+bias;ps=P@q+bias

def solve(item):
 name,cap,rg,syn,bgw,tw,rw,reg,margin=item
 nk=np.repeat([bgw,tw,1.],[len(bg),len(talk),len(neg)]);pk=np.repeat([rw,.55],[len(protect),len(pos)])
 keep=ps>np.repeat([-.7,.4],[len(protect),len(pos)])
 pt=np.repeat([rg,syn],[len(protect),len(pos)])
 margin_n=np.repeat([margin,margin*.55,.25],[len(bg),len(talk),len(neg)])
 l=np.maximum(-cap,-127-q);u=np.minimum(cap,127-q);d=np.zeros_like(q)
 for cycle in range(6):
  sel=np.argpartition(ns+N@d+margin_n,-2200)[-2200:]
  if cycle==0:seen=sel
  else:seen=np.union1d(seen,sel)
  A=np.vstack([-N[seen],P[keep]]);bound=np.r_[ns[seen]+margin_n[seen],pt[keep]-ps[keep]];wt=np.r_[nk[seen],pk[keep]]
  vel=d.copy();rate=1/(np.linalg.norm(A.T@(A*wt[:,None]),2)+reg)
  for i in range(475):
   g=A.T@(wt*np.maximum(0,bound-A@vel))-reg*vel
   dd=np.clip(vel+g*rate,l,u);vel=dd+(dd-d)*i/(i+3);d=dd
  if cycle>1 and np.max(ns+N@d+margin_n,initial=-1)<0:break
 d=np.rint(d)
 for step in range(50):
  err=bound-A@d;cost=wt@np.maximum(0,err)**2+reg*(d@d)
  opts=[]
  for k in (-1,1):
   c=wt@(np.maximum(0,err[:,None]-k*A)**2)+reg*(d@d+2*k*d+1);c[(d+k<l)|(d+k>u)]=np.inf
   opts.append((c.min(),np.argmin(c),k))
  val,j,k=min(opts)
  if val>=cost-1e-8:break
  d[j]+=k
 out=bytearray(h);packed=np.frombuffer(out,'u1',250,4);packed[first]=(q+d+127).astype('u1');assert out[:4]==h[:4] and out[254:]==h[254:] and np.array_equal(packed[~first],np.frombuffer(h,'u1',250,4)[~first]);apply(stock.read_bytes(),bytes(out),True,True)
 with (D/f'env8_{name}.raw').open('xb') as f:f.write(out)
 print(name,[int(sum(z@(q+d)+bias>.273)) for z in [bg,talk,neg,protect,pos]],'max bg',round(max(bg@(q+d)+bias),3),flush=True)
items=[('a',32,1.7,1.1,8,4,3,.001,.8),('b',48,2.3,1.1,10,4,5,.0005,1.25),('c',60,2.7,1.,22,8,4,.00025,1.6),('d',56,2.8,.8,15,5,9,.00045,1.25),('e',64,2.,.7,30,9,3,.0001,2.1),('f',80,3.,.8,35,12,6,.0001,1.7)]
with ThreadPoolExecutor(6) as p:list(p.map(solve,items))
