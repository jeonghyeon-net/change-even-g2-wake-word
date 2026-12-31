from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
s=(D/'swap5.py').read_text();exec(s[:s.index('for i,u in enumerate(clips)')]);
def level(u):
 a,b=bounds(u);return np.sqrt(np.mean(u[a:b]**2))
for i,u in enumerate(clips):
 y,l=align(u,old);a,b=bounds(u);assert a==8000
 raw=np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-f','s16le','-ar','16000','-ac','1','-i','-','-filter:a',f'atempo={((b-a)/r)**.5},atempo={((b-a)/r)**.5}','-f','s16le','-'],input=u.astype('<i2').tobytes()),'<i2').astype(float)
 assert np.allclose(raw*level(old)/level(raw),y)
 for key,talk,on in [('raw',u,a),('gain',u*level(old)/level(u),a),('tempo',raw,l),('both',y,l)]:
  assert abs(talk).max()<32767
  for prior,p in [('A',old[lo-8000:]),('B',u)]:
   sig=compose(p,talk,on)
   for j in (0,160,320,480):inputs.append(features(np.pad(sig,(j,0))));keys.append((prior+key,j,i))
def check(name):
 from collections import Counter,defaultdict
 hits=Counter();extra=Counter();which=defaultdict(set);out=run((0x1964c,[models[name]],inputs))
 for (key,j,i),row in zip(keys,out,strict=True):
  ts=np.array(events(row))*.04+.145-(7680+j)/16000
  ok=(ts>=0)&(ts<1.2);hits[key]+=int(ok.sum()>0);extra[key]+=len(ts)-int(ok.sum()>0)
  if ok.any():which[key].add(i)
 return name,dict(hits),{k:len(v) for k,v in which.items()},sum(extra.values())
with ThreadPoolExecutor(6) as p:
 for res in p.map(check,models):print(*res,flush=True)
