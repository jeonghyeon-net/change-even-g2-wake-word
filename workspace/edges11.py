from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from noise8 import *
from projection30 import capture
rng=np.random.default_rng(1918)
streams=[]
for fold in [1,2]:
 with np.load(D/f'esc8_{fold}.npz') as ds:clips=ds['a'].astype(float);cat=ds['cat']
 def pick(c):
  a=clips[rng.choice(np.where(cat==c)[0])] if c else clips[rng.integers(96)];sd=10**rng.uniform(1.05,3.4);return (a*sd/max(5,a.std())).clip(-32767,32767)
 for j in range(10):
  pcs=[]
  for i in range(60):
   before=rng.choice(['keyboard_typing','mouse_click','clock_tick','footsteps']) if i%4 else None
   after=rng.choice(['pouring_water','wind','vacuum_cleaner','breathing']) if i%3 else None
   a=pick(before);b=pick(after);p=rng.integers(0,60800) if i%2 else 60800;q=rng.integers(0,67200) if i%2 else 0
   pcs.extend([a[p:p+19200],b[q:q+12800]])
  z=np.concatenate(pcs);streams.append((z+rng.normal(0,rng.choice([4,27,40,0]),size=len(z))).clip(-32767,32767))
def task(a):return capture(features(a),stock.read_bytes(),early=True)[0].astype('<f2')
with ThreadPoolExecutor(8) as pool:data=np.stack(list(pool.map(task,streams)))
with (D/'edges11.npy').open('xb') as f:np.save(f,data)
print('transitions',data.shape)
