from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
exec((D/'eval5.py').read_text().split('def check(')[0])
models.pop('mix45');splits=np.array_split(np.arange(11),4)
assert np.array_equal(np.concatenate(splits),np.arange(11))
assert len({models[f'calls15_fold{i}'] for i in range(4)})==4
def one(n):
 rows=run((0x1964c,[models[n]],inputs[1:]));assert np.array_equal(rows[0],rows[1][:len(rows[0])]);out=[]
 for adj in [0,150]:
  times=[np.array(events(r,adj))*.04+.145-max(0,i-1)*.0025 for i,r in enumerate(rows)]
  counts=np.array([[sum((t>=lo/100)&(t<hi/100+.35)) for lo,hi in peaks] for t in times]);assert counts.shape==(17,11)
  out.append(counts)
  print(n,adj,'extra',sum(map(len,times))-counts.sum(),'duplicates',int((counts>1).sum()))
 return np.array(out)
with ThreadPoolExecutor(6) as pool:results=dict(zip(models,pool.map(one,models)))
cv=np.concatenate([results['calls15_fold'+str(i)][:,:,s] for i,s in enumerate(splits)],axis=2)
for n,y in [('guard6_64',results['guard6_64']),('cv',cv),('full training playback',results['calls15_full'])]:
 for adj,t in zip([0,150],y):print(n,adj,'hits',int((t[0]>0).sum()),'phases',int((t[1:]>0).sum()),'by partition',[int((t[0,s]>0).sum()) for s in splits], 'duplicates',int((t>1).sum()))
