from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
exec((D/'new5.py').read_text().split('for floor in')[0]);peaks=ranges(500);assert len(peaks)==11
from projection30 import capture
for thr in (900,1300):
 other=ranges(thr);assert len(other)==11 and all(a<d and c<b for (a,b),(c,d) in zip(peaks,other))
# Guard both edges, no common samples even in context/fades.
bounds=[((a-23)*160,(b+24)*160) for a,b in peaks];assert bounds[0][0]>=0 and bounds[-1][1]<=len(x) and all(b<c for (_,b),(c,_) in zip(bounds,bounds[1:]))
with np.load(D/'esc8_1.npz') as d:ambient=d['a'].astype(float)
items=[];fade=np.linspace(0,1,480)
for k,((a,b),(l,h)) in enumerate(zip(peaks,bounds)):
 rng=np.random.default_rng(16130+k);wav=x[l:h].copy();wav[:480]*=fade;wav[-480:]*=fade[::-1];assert np.array_equal(wav[a*160-l:b*160-l],x[a*160:b*160]);end=b*160-l
 for j in range(24):
  speed=1 if j<8 else rng.uniform(.91,1.09);q=np.arange(0,len(wav),speed);clip=np.interp(q,np.arange(len(wav)),wav);offset=19200-round(end/speed)+int(rng.integers(-320,320));assert offset>0 and offset+len(clip)<32000
  y=np.pad(clip,(offset,32000-offset-len(clip)))
  if j>=4:
   y*=rng.uniform(.34,1.45);hz=np.fft.rfftfreq(len(y),1/16000);curve=np.exp(np.interp(hz,[0,180,480,1200,2600,5200,8000],rng.normal(0,.18,7)));y=np.fft.irfft(np.fft.rfft(y)*curve,len(y))
  if j%4==1:y+=rng.normal(0,rng.uniform(10,95),len(y))
  if j%4==2:
   bg=ambient[rng.integers(len(ambient))];t=rng.integers(len(bg)-len(y));bg=bg[t:t+len(y)];y+=bg*rng.uniform(45,300)/max(2,bg.std())
  if j%4==3:y+=rng.normal(0,5,len(y))
  items.append((k,y.clip(-32767,32767)))
def extract(pair):return capture(features(pair[1]),stock.read_bytes(),early=True)[0].astype('<f2')
with ThreadPoolExecutor(9) as pool:z=np.stack(list(pool.map(extract,items)))
assert z.shape==(264,47,42) and np.isfinite(z).all()
with (D/'calls15.npz').open('xb') as f:np.savez(f,z=z,ids=[k for k,y in items])
print('disjoint 11, speech core preserved, min unused gap ms',min((c-b)/16 for (_,b),(c,_) in zip(bounds,bounds[1:])),'augmented',z.shape)
