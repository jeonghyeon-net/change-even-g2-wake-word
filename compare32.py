"""Diagnostic segment peak ranking, not decoder events or firmware tuning."""
from train31 import np,Path,json,hashlib,ThreadPoolExecutor,evaluate
from projection30 import build,sp,tempfile,features


def peaks(args):
    path,audio,labels=args
    with tempfile.TemporaryDirectory() as t:
        w=features(audio);exe=build(Path(t));o=Path(t)/'out'
        sp.run([exe,path.resolve(),o],input=w.tobytes(),cwd=t,timeout=180,check=True)
        y=np.fromfile(o,'<f4').reshape(len(w),256)
        assert (y[:,2:].view('<u4')==0xffffffff).all() and np.isfinite(y[:,:2]).all()
        assert y[:,1].max()<.46
        return np.array([y[max(0,i-3):k-3,0].max() for i,k,*_ in labels])


def main():
    d=np.load('frozen20.npz');x=d['x'];labels=json.loads(str(d['labels']))
    assert hashlib.sha256(x.tobytes()).hexdigest()=='449d1e6f7f9608f07e531efc98eca22b231427642dd8aae4c2f6419a47c8d2b2'
    target=np.tile([row[-1]=='target' for row in labels],2)
    rng=np.random.default_rng(19);audio=[x+n*rng.normal(size=len(x)) for n in (0,100)]
    paths=[Path('LAB_ONLY_'+tag+'.fwpk.test') for tag in ('f71f453610af','8dce72068f2d')]
    with ThreadPoolExecutor(4) as pool:
        scores=list(pool.map(peaks,[(p,a,labels) for p in paths for a in audio]))
    for p,arr in zip(paths,np.array(scores).reshape(2,-1)):
        for budget in (0,5,16):
            cut=np.sort(arr[~target])[::-1][budget]
            print(p.name,'budget',budget,'false',sum(arr[~target]>cut),'hits',sum(arr[target]>cut))
if __name__=='__main__':main()
