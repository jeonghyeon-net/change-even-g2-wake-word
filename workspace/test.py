from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from margin56 import *
from releases46 import run,evenota,KEY
from event12 import Probe
from verify45 import corpus
from concurrent.futures import ThreadPoolExecutor
import subprocess as sp,sys
D = WORK
x=np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-i',str((RECORDINGS/'고래야.m4a')),'-ac','1','-ar','16000','-f','s16le','-']),'<i2').astype(float)
stock25=evenota.extract(Path('firmware/2.5.1.12.bin').read_bytes(),KEY)
names=sys.argv[1:]
imgs=[apply(stock25,(PATCH if name=='mix45' else D/(name+'.raw')).read_bytes(),True,True) for name in names]
rng=np.random.default_rng(2468)
inputs=[features(x)]+[features(np.pad(x*g,(j,6400))) for g in [.25,.5,1,2] for j in range(0,640,40)]
for j in range(20):
 a=x*rng.uniform(.55,1.7)+rng.normal(0,100,len(x));inputs.append(features(np.r_[rng.normal(0,100,int(rng.integers(7900,48000))),a,rng.normal(0,100,12800)]))
controls=[features(np.zeros(36000)),features(rng.normal(0,120,160000)),features(np.tile(x[:7000],15)),features(x[::-1])]
def test(name,img):
 y=run((0x1964c,[img],inputs+controls));p=Probe(stock)
 for adj in [0,150]:
  def ev(rows):
   p.reset();return [i for i,r in enumerate(rows) if p.step(r,adjustment=adj)]
  a=[ev(r) for r in y]; print(name,adj,'orig',a[0],'gain',[(sum(len(t)==1 for t in a[1+k:17+k]),sum(len(t)>1 for t in a[1+k:17+k])) for k in range(0,64,16)],'noise',sum(len(t)==1 for t in a[65:85]),'controls',list(map(len,a[85:])),flush=True)
with ThreadPoolExecutor(4) as pool:list(pool.map(test,names,imgs))
if 'short' in __import__('os').environ:sys.exit(0)
aud,l=corpus()
with np.load('conversation53.npz') as ds:conv=ds['pcm'][:int(ds['end'])].astype(float)
streams=[(a,labels,0) for a,labels in fixed()]+[(a,l,.625) for a in aud]+[(a,[],0) for a in (conv,conv+100*np.random.default_rng(530).normal(size=len(conv)))]
def evaluate(j):
 a,labels,dt=streams[j];p=Probe(stock)
 for name,rows in zip(names,run((0x1964c,imgs,[features(a)])),strict=True):
  p.reset();times=[i+3+dt for i,r in enumerate(rows) if p.step(r)]
  hits=Counter(g for lo,hi,g,*_ in labels if any(lo<=t<hi for t in times))
  print(j,name,hits,'extra',len(times)-sum(hits.values()),flush=True)
with ThreadPoolExecutor(6) as pool:list(pool.map(evaluate,range(6)))
