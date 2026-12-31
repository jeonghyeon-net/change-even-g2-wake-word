from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
import sys, os, time, pickle; sys.path.insert(0,str(REPO))
exec(open(str(CODE/'cc'/'run66.py')).read().split("if __name__")[0])
tag, user, kw = sys.argv[1], sys.argv[2], eval('dict('+sys.argv[3]+')')
_a=prepare(C+'/train66', before=2); _b=prepare(C+'/real_tr'); _c=merge(*[prepare(C+'/'+u, before=2) for u in user.split('+')]); tr=merge(_a,_b,_c)
UW=float(os.environ.get('USERW','1')); tr['bag_w']=np.where(tr['bags'][:,0]>=len(_a['front'])+len(_b['front']), UW, 1.)
held=prepare(C+'/held66', before=2); realho=prepare(C+'/real_ho'); uho=prepare(C+'/user_cas_ho', before=2)
print('train windows', len(tr['front']), 'bags', len(tr['bags']), flush=True)
def mon(step, h0):
    pickle.dump(h0, open(f'{C}/{tag}_s{step}.pkl','wb'))
    for tgt in (2e-4, 5e-5):
        h=calibrate(h0, tr, target=tgt); mon1(step, h, tgt)
def mon1(step, h, tgt):
    def bagpass(d):
        sb=scores(h, d['front'], d['bags'].ravel(), first=d['first'])[:,0].reshape(d['bags'].shape).max(1); return f"{int((sb>.2736).sum())}/{len(sb)}"
    rn=scores(h, realho['front'], realho['neg'], first=realho['first'])[:,0]; hn=scores(h, held['front'], held['neg'], first=held['first'])
    print(f'  step {step} tgt {tgt} b0 {h.bias[0]:.2f} user_ho {bagpass(uho)} syn_ho {bagpass(held)} | neg>thr real {int((rn>.2736).sum())}/{len(rn)} syn {int((hn[:,0]>.2736).sum())}/{len(hn)} | out1 max|d| {np.abs(sigmoid(hn[:,1])-sigmoid(held["teacher"][held["neg"],1])).max():.3f}', flush=True)
t=time.time()
h=train(tr, mode='full', log=lambda *a, **k: None, monitor=mon, every=250, start=pickle.load(open(C+'/'+os.environ['START'],'rb')), **kw)
pickle.dump(h, open(f'{C}/{tag}_raw.pkl','wb')); q=calibrate(h, tr, target=2e-4).quantised(); pickle.dump(q, open(f'{C}/{tag}.pkl','wb'))
print(tag, 'done', round(time.time()-t), flush=True)
for name, d in (('user_ho', uho), ('syn_ho', held), ('real_ho', realho)): print('  ', name, summary(evaluate(q, d)), flush=True)
