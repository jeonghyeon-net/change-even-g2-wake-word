from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from noise8 import *
assert len(sys.argv)==2
name=sys.argv[1];models.pop('mix45');models['stock']=base
trial=(D/'joint9_noise.bin').read_bytes();assert hashlib.sha256(trial).hexdigest()=='09a914d223baf5fa5731d29d31070f51b4db9d87c798eb25be5fd276317e3f96'
codec=evenota.extract(trial,KEY);assert codec[0x1964c:0x1964c+129964]==models[name][0x1964c:0x1964c+129964];models[name]=codec
srcsets=[]
for f in [1,2,4,5]:
 with np.load(D/f'esc8_{f}.npz') as ds:srcsets.append(set(ds['src']))
assert not any(a&b for a,b in combinations(srcsets,2))
for fold in [4,5]:
 with np.load(D/f'esc8_{fold}.npz') as ds:clips=[features(a.astype(float)) for a in ds['a']];assert len(clips)==96
 tasks=[(k,'isolated',clips[j:j+12]) for k in models for j in range(0,96,12)]
 if fold==4:
  for mode in ['orig','soft','mid']:
   data=features(env(fold,mode)[0]);tasks.extend((k,mode,[data]) for k in models)
 def bench(t):
  k,m,inputs=t;rows=run((0x1964c,[models[k]],inputs));count=0;peak=0
  for row in rows:
   ev=events(row);assert quick(row)==ev;count+=len(ev);peak=max(peak,float(row[:,0].max()))
  return k,m,count,peak
 counts=Counter();maxima=Counter()
 with ThreadPoolExecutor(8) as pool:
  for k,m,c,p in pool.map(bench,tasks):counts[k,m]+=c;maxima[k,m]=max(maxima[k,m],round(p,5))
 print('fold',fold,'counts',dict(counts),'max',dict(maxima),flush=True)
