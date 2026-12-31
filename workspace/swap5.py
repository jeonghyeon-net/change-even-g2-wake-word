from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
exec((D/'eval5.py').read_text().split('inputs=')[0])
def bounds(x):
 r=np.sqrt(np.mean(x[:len(x)//160*160].reshape(-1,160)**2,axis=1));idx=np.flatnonzero(r>=500);return 160*idx[0],160*(idx[-1]+1)
lo,hi=bounds(old);r=hi-lo
assert lo>8000
clips=[x[a*160-8000:b*160+3800] for a,b in peaks]
assert all(bounds(a)[0]==8000 for a in clips)
def align(u,goal):
 a,b=bounds(u);speed=(b-a)/r
 y=np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-f','s16le','-ar','16000','-ac','1','-i','-','-filter:a',f'atempo={speed**.5},atempo={speed**.5}','-f','s16le','-'],input=u.astype('<i2').tobytes()),'<i2').astype(float)
 l,h=bounds(y);y*=np.sqrt(np.mean(goal[lo:hi]**2)/np.mean(y[l:h]**2));assert abs(y).max()<32767
 return y,l
ram=np.linspace(0,1,320)
def compose(prior,talk,on):
 p=prior[:6400].copy();p[-320:]*=ram[::-1];suffix=talk[on-1600:].copy();suffix[:320]*=ram
 return np.r_[p[:-320],p[-320:]+suffix[:320],suffix[320:],np.zeros(5000)]
inputs=[];keys=[]
for i,u in enumerate(clips):
 y,l=align(u,old)
 for key,s in [('A/A',compose(old[lo-8000:],old,lo)),('B/A',compose(u,old,lo)),('A/B',compose(old[lo-8000:],u,8000)),('B/B',compose(u,u,8000)),('A/normB',compose(old[lo-8000:],y,l)),('B/normB',compose(u,y,l)),('blank',compose(u,np.zeros_like(old),lo))]:
  for j in (0,160,320,480):
   inputs.append(features(np.pad(s,(j,0))));keys.append((key,j))
def check(name):
 from collections import Counter
 hits=Counter();extra=Counter();out=run((0x1964c,[models[name]],inputs))
 for (key,j),row in zip(keys,out,strict=True):
  ts=np.array(events(row))*.04+.145-(7680+j)/16000
  ok=(ts>=0)&(ts<1.2);hits[key]+=int(ok.sum()>0);extra[key]+=len(ts)-int(ok.sum()>0)
 return name,dict(hits),dict(extra)
with ThreadPoolExecutor(6) as p:
 for res in p.map(check,models):print(*res,flush=True)
