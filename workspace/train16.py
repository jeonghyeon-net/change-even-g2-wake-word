from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
exec((D/'train15.py').read_text().split('exec(program)')[0])
with np.load(D/'context16.npz') as d:ctx=d['z'].astype('f');owner=d['ids']
off=len(x)+np.arange(len(owner))*77
x=np.vstack([x,np.pad(np.concatenate((ctx,np.ones((*ctx.shape[:2],1),'f')),2),((0,0),(10,0),(0,0))).reshape(-1,43)])
neg=(off[owner<0,None]+np.arange(67)).ravel();assert len(neg)==40200 and neg.min()>max(ng)+10 and neg.max()+11<=len(x)
ng=np.r_[ng,neg];groups.append(len(neg));assert len(ng)==sum(groups)
new=off[owner>=0,None]+np.arange(47,56);bags2=np.vstack([bags2,new]);ids=np.r_[ids,owner[owner>=0]];assert np.array_equal(np.bincount(ids),np.full(11,64)) and not np.intersect1d(bags2,ng).size
program=program.replace('24*(11-len(excluded))','64*(11-len(excluded))').replace('calls15_','ctx16_').replace('range(1,614)','range(1,818)').replace('step/613','step/817')
program=program.replace('np.clip(-2-s[t+1152:],-3,0)','rate*np.clip(-3.8-s[t+1152:t+1536],-4,0),np.clip(-2-s[t+1536:],-3,0)')
program=program.replace(' subset=',' init=params((D/("calls15_"+name+".raw")).read_bytes())\n subset=')
program=program.replace('weight*np.clip(np.maximum(3.5,p0*.9)-s[:i],0,3)','weight*np.clip(np.maximum(3.4,p0*.86)-s[:i],0,4)')
assert 't+1536' in program and 'init=params' in program and '64*(11' in program
exec(program)
opts=[(.16,.21,.003,.13),6.,5,.00016,10]
jobs=[(f'fold{i}',*opts,exc) for i,exc in enumerate(splits)]+[('full',*opts,[])]
with ThreadPoolExecutor(5) as pool:list(pool.map(train,jobs))
