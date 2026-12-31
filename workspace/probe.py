from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from margin56 import *
from releases46 import run, evenota, KEY
from event12 import Probe
import subprocess as sp
D = WORK
x=np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-i',str((RECORDINGS/'고래야.m4a')),'-ac','1','-ar','16000','-f','s16le','-']),'<i2').astype(float)
raw=build(stock.read_bytes())
stock25=evenota.extract(Path('firmware/2.5.1.12.bin').read_bytes(),KEY)
with np.load('conversation53.npz') as ds:conv=ds['pcm'][:int(ds['end'])].astype(float)
streams=[a for a,_ in fixed()]+[conv,conv+100*np.random.default_rng(530).normal(size=len(conv))]
h=bytearray(PATCH.read_bytes());packed=np.frombuffer(h,'u1',250,4);first=np.nonzero(mask)[1]==0
q=packed[first].astype(float)-127; bias=float(np.frombuffer(h,'<f2',1)[0]);print('head',q.min(),q.max(),bias)
def tr(pcm):return trace(features(pcm),image=raw)[:,mask[:,0]]
rng=np.random.default_rng(294)
train=[np.pad(x*g,(j,6400)) for g in [.5,1,2] for j in [0,160,320,480]]
with ThreadPoolExecutor(5) as pool:
 bg=list(pool.map(tr,streams)); v=list(pool.map(tr,train))
print([len(z) for z in bg]);print('peaks',[(i,round(float(t),2)) for i,t in enumerate(v[4]@q+bias) if i>9 and i<36]);print('range',np.percentile(np.vstack(bg)@q+bias,[0,25,50,90,95,99,100]))
bgall=np.vstack(bg); orig=bgall@q+bias
# Retain existing target decisions. Penalize conversation and non-target windows.
sign=np.where(orig>.273,1.,-1.); sign[sum(map(len,bg[:2])):]=-1
idx=0
for z,(_,l) in zip(bg,fixed()):
 for a,b,g in l:
  if g!='target':sign[idx+max(0,a-3):idx+b-3]=-1
 idx+=len(z)
for center in (24,26,28,30,22,20,32):
 pos=np.stack([a[center-2:center+3] for a in v]); neg=np.vstack([np.r_[a[:17],a[35:]] for a in v]);w=q.copy()
 m=0;var=0
 for i in range(400):
  if i%20==0:
   margins=(bgall@w+bias-.273)*sign
   use=np.argpartition(margins,600)[:600];b=bgall[use];sg=sign[use]
  p=pos[np.arange(len(v)),(pos@w).argmax(1)]
  gap=np.maximum(1.45-p@w-bias,0)
  bad=np.maximum(.34-(b@w+bias-.273)*sg,0)
  err=np.maximum(neg@w+bias+.7,0)
  grad=p.T@gap*3 - neg.T@err + b.T@(bad*sg) - (w-q)*.00012
  m=.9*m+.1*grad;var=.99*var+.01*grad**2
  w=np.clip(w+(3.5*(1-i/400)+.025)*m/(np.sqrt(var)+1e-7),-127,128)
 w=np.rint(w);margins=(bgall@w+bias-.273)*sign
 print('center',center,'pos',np.round((pos@w+bias).max(1),2),'extra',int((neg@w+bias>.273).sum()),'bg',int((margins<0).sum()),'conv',int((margins[sum(map(len,bg[:2])):]<0).sum()),'delta',round(float(np.linalg.norm(w-q)),2))
 packed[first]=(w+127).astype('u1');(D/f'head{center}.raw').write_bytes(h)
PY_END=1
