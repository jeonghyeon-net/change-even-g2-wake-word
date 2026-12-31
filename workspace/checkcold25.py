from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from noise8 import *
import releases46 as rr,inspect
exec(inspect.getsource(rr.run).replace('timeout=180','timeout=600'),rr.__dict__)
models.pop('mix45');models.pop('guard6_64');assert 'mix23_222_full' in models
pack=(D/'mix23_222_full.bin').read_bytes();assert hashlib.sha256(pack).hexdigest()=='172d27ed2f6a546f9956fcc7c76ae24237f696fad6807d6933c8f9600d754cdd';models['mix23_222_full']=evenota.extract(pack,KEY)
x=np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-i',str((RECORDINGS/'고래야라고.m4a')),'-ac','1','-ar','16000','-f','s16le','-']),'<i2').astype(float)
assert len(x)==30037
inputs=[];labels=[]
for i in range(16):
 w=features(np.pad(x,(i*40,12800)));inputs.append(w);labels.append(('all',0,i))
 for idx in (12,13,14,15):
  z=w[idx:].copy();inputs.append(z.copy());labels.append(('real',idx,i))
  for j in range(3):z[j,:9-j*4]=0
  inputs.append(z);labels.append(('zero',idx,i))
for phase in [0,1]:
 def test(n):
  s=Counter();t=Counter();peaks=[];extra=0
  for r,(k,idx,i) in zip(rr.run((0x1964c,[models[n]],inputs)),labels,strict=True):
   ts=(np.arange(len(r))+idx)*640+2320-i*40;mask=(ts>=12000)&(ts<21600);e=events(r);assert quick(r)==e
   s[k,idx]+=int(any(mask[j] for j in e));t[k,idx]+=int(any(mask[j] for j in events(r,150)));extra+=sum(not mask[j] for j in e)
   if k=='all':peaks.append(float(r[mask,0].max()))
  return n,list(s.values()),list(t.values()),extra,min(peaks)
 with ThreadPoolExecutor(6) as pool:
  for row in pool.map(test,models):print(*row,flush=True)
 break
