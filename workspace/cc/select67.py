"""Pick the output-0 bias shift on held-out sets (host, exact-equivalent), print the curve."""
from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
import sys, pickle; sys.path.insert(0,str(REPO))
import numpy as np
from train66 import *
C=str(CC)
uho=prepare(C+'/user_cas_ho', before=2); realho=prepare(C+'/real_ho'); held=prepare(C+'/held66', before=2); fa=prepare(C+'/fa66')
def fa0(R, slot=0): return sum(v for k,v in R.items() if isinstance(k,tuple) and len(k)==3 and k[2]==slot and k[0]!='keyword' and not (slot==0 and k[:2]==('stock','Hey Even')) and not (slot==1 and k[:2]==('stock','Hi Even')))+R.get(('unattributed',slot),0)
for src in sys.argv[1:]:
    h0=pickle.load(open(src,'rb')); base=calibrate(h0, held, target=2e-4)
    for shift in np.arange(1.5, 3.51, .5):
        h=calibrate(h0, held, target=2e-4); h.bias[0]=base.bias[0]+shift; q=h.quantised()
        u=evaluate(q,uho); r=evaluate(q,realho); s=evaluate(q,held); f=evaluate(q,fa)
        print(src.split('/')[-1], f'shift {shift:.1f} b0 {q.bias[0]:.2f} | user {u[("keyword","",0)]}/93 userFA {fa0(u)} | real80 FA {fa0(r)} out1 {fa0(r,1)} | syn kw {s[("keyword","",0)]}/359 FA48 {fa0(s)} out1 {fa0(s,1)} HiEven {s[("stock","Hi Even",1)]}/79 | fa40 {fa0(f)} out1 {fa0(f,1)}', flush=True)
