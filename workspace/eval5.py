from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
exec((D/'new5.py').read_text().split('for floor in')[0]);peaks=ranges(500);assert len(peaks)==11
old=np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-i',str((RECORDINGS/'고래야.m4a')),'-ac','1','-ar','16000','-f','s16le','-']),'<i2').astype(float)
assert all(a[1]+35<b[0] for a,b in zip(peaks,peaks[1:]))
inputs=[features(old),features(x)]+[features(np.pad(x,(i*40,6400))) for i in range(16)]
def score(times):
 c=np.array([np.sum((times>=a/100)&(times<b/100+.35)) for a,b in peaks]);return int((c>0).sum()),int((c>1).sum()),int(len(times)-c.sum())
assert score(np.array([a/100+.2 for a,b in peaks]))==(11,0,0)
assert score(np.array([.1,.9,1.]))==(1,1,1)
def check(name):
 out=run((0x1964c,[models[name]],inputs));assert np.array_equal(out[1],out[2][:len(out[1])]);r=[]
 for adj in (0,150):
  ts=[np.array(events(a,adj))*.04+.145-max(0,i-2)*.0025 for i,a in enumerate(out)]
  train=int(len(ts[0])==1 and .56<=ts[0][0]<=1.46)
  r.append((train,score(ts[1]),np.sum([score(t) for t in ts[2:]],axis=0).tolist()))
 return name,r
with ThreadPoolExecutor(6) as pool:
 for a in pool.map(check,models):print(*a,flush=True)
