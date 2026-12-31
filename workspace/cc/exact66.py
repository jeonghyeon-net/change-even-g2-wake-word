"""Exact Grus + stock decision checks for candidate heads (pkl) against stock and installed models."""
from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
import sys, glob, json, pickle; sys.path.insert(0, str(CODE/'cc'))
from common import *
from fastdec import fast
exec(open(str(CODE/'cc'/'profile1.py')).read().split("if __name__")[0])
ST = image('stock')
def load(name):
    if name in PINS: return image(name)
    return pickle.load(open(name,'rb')).quantised().image(ST)
def sessions(folder):
    fs=sorted(glob.glob(folder+'/s*.npz'), key=lambda f:int(f.split('/s')[-1][:-4]))
    return [np.load(f)['w'] for f in fs], [json.loads(str(np.load(f)['labels'])) for f in fs]
SETS = {k: sessions(str(CC)+'/'+k) for k in ('real_ho','user_ho','held66')}
def session_stats(img, key):
    ws, labs = SETS[key]; rows = scores(img, ws, workers=12)
    kw=[0,0]; fa=[0,0]; stockhit={'Hey Even':[0,0],'Hi Even':[0,0]}
    for r, lab in zip(rows, labs):
        ev = fast(np.asarray(r,'f')); used=set()
        for a,b,kind,text in lab:
            hit=[k for k,(i,s) in enumerate(ev) if a < 640*i+2320 < b+19200]
            if kind=='keyword':
                kw[1]+=1; kw[0]+=any(ev[k][1]==0 for k in hit)
            if kind=='stock':
                stockhit[text][1]+=1; stockhit[text][0]+=any(ev[k][1]==(0 if text=='Hey Even' else 1) for k in hit)
            if kind!='keyword': 
                for k in hit:
                    if not (kind=='stock'): fa[ev[k][1]]+=1
                    used.add(k)
            else: used.update(hit)
        for k,(i,s) in enumerate(ev):
            if k not in used: fa[s]+=1
    return kw, fa, stockhit
if __name__=='__main__':
    for name in sys.argv[1:]:
        img = load(name)
        out = {k: session_stats(img, k) for k in SETS}
        kr = korean_real(); ks = korean_syn()
        inputs, meta = build_inputs(kr); rows = scores(img, inputs, workers=12)
        per = {}
        for (nm, slot, cname, a, b, j), r in zip(meta, rows):
            ev = fast(np.asarray(r,'f')); ok = any(a <= (i+j)*640+2320 < b+5600 and s == 0 for i, s in ev)
            per.setdefault(nm, [0,0]); per[nm][0]+=ok; per[nm][1]+=1
        print('   clean real calls, conditions passed of 25:', {k: v[0] for k, v in per.items()}, flush=True)
        h1,t1,_ = evaluate(img, kr); h2,t2,_ = evaluate(img, ks)
        prof = {c: (h1[c], h2[c]) for c in ['base','gain4','gain0.25','gain0.0625','gain0.015625','gain0.00390625','noise100','noise300','tilt_hp','tilt_lp','start-80_zero','start+0_real']}
        print(name.split('/')[-1], '| real_ho FA out0/out1', out['real_ho'][1], '| user_ho calls', out['user_ho'][0], 'FA', out['user_ho'][1],
              '| syn_ho kw', out['held66'][0], 'FA', out['held66'][1], 'stock words', out['held66'][2], flush=True)
        print('   profile (13 real calls / 30 syn):', prof, flush=True)
