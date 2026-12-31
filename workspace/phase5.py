from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
exec((D/'new5.py').read_text().split('if __name__')[0])
peaks=ranges(500);assert len(peaks)==11
inputs=[features(np.pad(x,(i*40,6400))) for i in range(16)]
def check(name):
 out=run((0x1964c,[models[name]],inputs));counts=np.zeros(len(peaks),int);extra=0;early=0;maxima=np.zeros(len(peaks))
 for i,r in enumerate(out):
  times=np.arange(len(r))*.04+.145-i*.0025;ts=times[events(r)];used=0
  for k,(lo,hi) in enumerate(peaks):
   a,b=lo/100,hi/100+.35
   hit=((ts>=a)&(ts<b)).sum();counts[k]+=int(hit>0);used+=hit
   maxima[k]=max(maxima[k],r[(times>=a)&(times<b)].max())
  early+=int((ts<.76).sum());extra+=len(ts)-used
 return name,counts.tolist(),extra,early, np.round(maxima,3).tolist()
with ThreadPoolExecutor(8) as pool:
 for a in pool.map(check,models):print(*a,flush=True)
