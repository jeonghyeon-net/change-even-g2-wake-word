from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
import sys, time, pickle; sys.path.insert(0,str(REPO))
import numpy as np
from train66 import *
C=str(CC)
def summary(r):
    k=lambda *a: r.get(a,0)
    kw=k('keyword','',0); nkw=k('count','keyword','')
    he=k('stock','Hey Even',0); hi=k('stock','Hi Even',1)
    fa0=sum(v for (key,v) in r.items() if isinstance(key,tuple) and len(key)==3 and key[0] in ('korean','english','near','stock') and key[2]==0 and not (key[0]=='stock' and key[1]=='Hey Even'))
    fa0+=r.get(('unattributed',0),0)
    fa1=sum(v for (key,v) in r.items() if isinstance(key,tuple) and len(key)==3 and key[0] in ('korean','english','near','keyword') and key[2]==1)+r.get(('unattributed',1),0)
    near=k('near','',0)
    return f"keyword {kw}/{nkw}  HeyEven->0 {he}/{k('count','stock','Hey Even')}  HiEven->1 {hi}/{k('count','stock','Hi Even')}  out0 other {fa0} (near {near})  out1 other {fa1}  per {r['minutes']:.0f} min"
if __name__=='__main__':
    mode=sys.argv[1]; tag=sys.argv[2]; kw=eval('dict('+(sys.argv[3] if len(sys.argv)>3 else '')+')')
    t=time.time()
    tr=prepare(C+'/train66'); print('train', len(tr['front']), 'bags', len(tr['bags']), 'neg', len(tr['neg']), round(time.time()-t), flush=True)
    head=train(tr, mode=mode, **kw)
    pickle.dump(head, open(f'{C}/{tag}.pkl','wb'))
    for name in ('held66','fa66'):
        d=prepare(C+'/'+name); print(name, summary(evaluate(head,d)), flush=True)
        if mode=='full' or tag=='stock': pass
    print('done', round(time.time()-t))
