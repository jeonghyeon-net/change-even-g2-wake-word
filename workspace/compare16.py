from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from prosody16 import *
import prosody16 as p
splits=np.array_split(np.arange(11),4);p.poolin=make()
for i,exc in enumerate(splits):
 for k in list(p.poolin):
  if ':' not in k:p.poolin[f'{i}:{k}']=[p.poolin[k][j*4+h] for j in exc for h in range(4)]
keys=['alone','repeat0','repeat120','hey0','hey120','talk0','talk120','r0','low','high','fast','slow']
todo=[]
for name in models:
 if '_fold' in name:todo.extend((name,name[-1]+':'+k) for k in keys)
 elif name!='calls15_full':todo.extend((name,k) for k in keys)
results={}
with ThreadPoolExecutor(8) as pool:
 for n,k,total,hit,raw,prior,med in pool.map(check,todo):
  tag=(n.split('_fold')[0]+'-cv' if ':' in k else n,k.split(':')[-1]);results.setdefault(tag,np.zeros(4,int))[:]+=[total,hit,raw,prior]
for (n,k),v in results.items():
 assert v[0]==44;print(n,k,*v)
