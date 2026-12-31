from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
import sys, time, pickle; sys.path.insert(0,str(REPO))
exec(open(str(CODE/'cc'/'run66.py')).read().split("if __name__")[0])
BEF=int(__import__('os').environ.get('BEFORE','6')); tr=merge(prepare(C+'/train66', before=BEF), prepare(C+'/real_tr')); held=prepare(C+'/held66', before=BEF); realho=prepare(C+'/real_ho')
hb=held['bags']; hn=held['neg']
def mon(step, h):
    sb=scores(h, held['front'], hb.ravel())[:,0].reshape(hb.shape).max(1); sn=scores(h, held['front'], hn)
    t1=held['teacher'][hn,1]
    rn=scores(h, realho['front'], realho['neg'])[:,0]
    print(f'  step {step} real neg0>thr {int((rn>.2736).sum())}/{len(rn)}', end='')
    print(f'  held bag>thr {int((sb>.2736).sum())}/{len(sb)}  neg0>thr {int((sn[:,0]>.2736).sum())}/{len(sn)}  out1 |d| {np.abs(sigmoid(sn[:,1])-sigmoid(t1)).mean():.4f} max {np.abs(sigmoid(sn[:,1])-sigmoid(t1)).max():.3f}', flush=True)
tag, mode, kw = sys.argv[1].split(':',2); kw=eval('dict('+kw+')')
t=time.time()
h=train(tr, mode=mode, log=lambda *a, **k: print(*a), monitor=mon, every=100, **kw)
pickle.dump(h, open(f'{C}/{tag}.pkl','wb'))
q=h.quantised()
print(tag, 'quantised |q0|', round(float(abs(q.q[:,0]).mean()),1), 'b', q.bias, 'E change', int((q.E!=Head().E).sum()), 'M change', int((q.M!=Head().M).sum()), round(time.time()-t), flush=True)
print('   held', summary(evaluate(q, held)), flush=True)
print('   fa  ', summary(evaluate(q, prepare(C+'/fa66'))), flush=True)
print('   real', dict(evaluate(q, realho)), flush=True)
