from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
exec((D/'joint11.py').read_text().split('# Include all positive')[0])
# Keep all windows from the same call together; none enter negative mining.
with np.load(D/'calls15.npz') as d:extra=d['z'].astype('f');ids=d['ids']
assert np.array_equal(np.bincount(ids),np.full(11,24));assert max(ng)+11<=len(x)
starts=len(x)+np.arange(len(ids))*57;x=np.vstack([x,np.pad(np.concatenate((extra,np.ones((*extra.shape[:2],1),'f')),2),((0,0),(10,0),(0,0))).reshape(-1,43)])
bags2=starts[:,None]+np.arange(24,33);assert bags2.max()+11<=len(x)
basepos=pos.copy();splits=np.array_split(np.arange(11),4)
program=program.replace('joint10_','calls15_').replace('range(1,818)','range(1,614)').replace('step/817','step/613')
program=program.replace('name,lr,mg,weight,anchor,rate=job;', '''name,lr,mg,weight,anchor,rate,excluded=job
 subset=~np.isin(ids,excluded);assert np.intersect1d(ids[subset],excluded).size==0 and sum(subset)==24*(11-len(excluded))
 windows=bags2[subset];select=windows[np.arange(len(windows)),bags(windows,init).argmax(1)];pos=np.r_[basepos,select];p0=predict(pos,init);''')
program=program.replace('np.maximum(3.5,p0*.9)','np.maximum(3.5,p0*.9)').replace('np.clip(1.3-s[i:j],0,2)','np.clip(1.6-s[i:j],0,2)').replace('8*np.clip(-mg','12*np.clip(-mg')
program=program.replace('pp=quant(ps);mm,qq,ff,ee=pp','''pp=quant(ps);mm,qq,ff,ee=pp
  if step%34==1:
   now=bags(windows,pp);select=windows[np.arange(len(windows)),now.argmax(1)];pos=np.r_[basepos,select]''')
exec(program)
opts=[(.16,.2,.0028,.12),6.,4,.0001,9]
jobs=[(f'fold{i}',*opts,exc) for i,exc in enumerate(splits)]+[('full',*opts,[])]
with ThreadPoolExecutor(5) as pool:list(pool.map(train,jobs))
