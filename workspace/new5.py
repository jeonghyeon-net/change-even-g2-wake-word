from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
src=(D/'compare2.py').read_text();exec(src[:src.index('rng=')].replace('고래야.m4a','음성 261231_150250.m4a'));exec(src[src.index('probe=Probe'):src.index('def evaluate')])
assert 20*16000<len(x)<21*16000
rms=np.sqrt(np.mean(x[:len(x)//160*160].reshape(-1,160)**2,axis=1));print('rms',np.percentile(rms,[5,25,50,75,95,100]))
def ranges(floor):
 active=np.where(rms>=floor)[0];groups=np.split(active,np.where(np.diff(active)>17)[0]+1);return [(int(g[0]),int(g[-1])+1) for g in groups if len(g)>7]
for floor in [250,500,900,1300]:print('energy intervals (10ms)',floor,ranges(floor))
inputs=[features(x)]
def evaluate(name):
 rows=run((0x1964c,[models[name]],inputs))[0]
 return name, [round(.145+.04*i,3) for i in events(rows)],len(events(rows,150)),round(float(rows.max()),4)
if __name__=='__main__':
 with ThreadPoolExecutor(8) as pool:
  for result in pool.map(evaluate,models):print(*result,flush=True)
