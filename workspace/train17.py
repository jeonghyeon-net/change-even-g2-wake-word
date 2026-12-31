from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from pathlib import Path
D = WORK
from quiet8 import quiet,features
from projection30 import capture,stock,np
from concurrent.futures import ThreadPoolExecutor
path=D/'ambient17.npy'
if not path.exists():
 def f(seed):
  return np.stack([capture(features(y),stock.read_bytes(),early=True)[0].astype('<f2') for k,y in quiet(seed,40) if k in ['rustle','air','click','tone','steps']])
 with ThreadPoolExecutor(6) as pool:rows=np.concatenate(list(pool.map(f,range(710,722))))
 assert len(rows)==60
 with path.open('xb') as fp:np.save(fp,rows)
 print('additional generated noise',rows.shape,flush=True)
exec((D/'train16.py').read_text().split('\nexec(program)\n')[0])
a17=np.load(path).astype('f');n17,l17,_=a17.shape;idx17=(len(x)+np.arange(n17)[:,None]*(l17+10)+np.arange(l17)).ravel()
x=np.vstack([x,np.pad(np.concatenate((a17,np.ones((*a17.shape[:2],1),'f')),2),((0,0),(10,0),(0,0))).reshape(-1,43)])
ng=np.r_[idx17,ng];bg+=len(idx17);groups[0]+=len(idx17);assert groups[0]==bg and sum(groups)==len(ng) and max(ng)+11<=len(x)
program=program.replace('ctx16_','ctx17_').replace('range(1,818)','range(1,682)').replace('step/817','step/681').replace('12*np.clip(-mg','15*np.clip(-mg').replace('np.clip(1.6-s[i:j],0,2)','2.2*np.clip(2.1-s[i:j],0,2)')
# same initialization (before context training) and splits as ctx16
exec(program)
opts=[(.14,.185,.0023,.115),7.,5,.00024,11]
jobs=[(f'fold{i}',*opts,exc) for i,exc in enumerate(splits)]+[('full',*opts,[])]
with ThreadPoolExecutor(5) as pool:list(pool.map(train,jobs))
