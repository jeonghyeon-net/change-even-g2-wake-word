from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
import sys, time, pickle; sys.path.insert(0,str(REPO))
exec(open(str(CODE/'cc'/'run66.py')).read().split("if __name__")[0])
import train66
tr=prepare(C+'/train66'); held=prepare(C+'/held66'); fa=prepare(C+'/fa66')
def go(tag, mode, **kw):
    h=train(tr, mode=mode, log=lambda *a, **k: None, **kw)
    pickle.dump(h, open(f'{C}/{tag}.pkl','wb'))
    print(tag, mode, kw, '|q0|', round(float(abs(h.q[:,0]).mean()),1), 'b0', round(float(h.bias[0]),2), flush=True)
    print('   held', summary(evaluate(h, held)), flush=True)
    print('   fa  ', summary(evaluate(h, fa)), flush=True)
    return h
if __name__=='__main__':
    for spec in sys.argv[1:]:
        tag, mode, kw = spec.split(':',2); go(tag, mode, **eval('dict('+kw+')'))
