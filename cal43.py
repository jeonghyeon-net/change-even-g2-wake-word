from relay35 import Path,stock,apply,scores,replay,np,json,ThreadPoolExecutor,hashlib,tempfile,Counter
from audio_probe import say


def group(t):
    if t=='고래야':return 'target'
    if t in ('오래야','거래야','그래야'):return 'near'
    if t in ('Hey Even','Hi Even','헤이 이븐','하이 이븐'):return 'old'
    if t.startswith('고래'):return 'prefix'
    return 'daily'


def fixed():
    d=np.load('frozen20.npz');x=d['x'];rng=np.random.default_rng(19)
    labels=[(i,k,group(t)) for i,k,_,_,t,_ in json.loads(str(d['labels']))]
    for n in (0,100):yield x+n*rng.normal(size=len(x)),labels


def calibrate():
    with tempfile.TemporaryDirectory() as tmp,ThreadPoolExecutor(4) as pool:
        paths=[]
        for name in ('deep40','tail42'):
            p=Path(tmp)/name;p.write_bytes(apply(stock.read_bytes(),Path('patches/'+name+'.raw').read_bytes(),True,True));paths.append(p)
        jobs=[(p,l,pool.submit(scores,(p,a))) for a,l in fixed() for p in paths]
        peaks={p:[] for p in paths}
        for p,l,j in jobs:
            r=j.result();assert r[:,1].max()<.46
            peaks[p].extend((g,float(r[max(i-3,0):k-3,0].max())) for i,k,g in l)
        for p in paths:
            print(p.name,Counter(g for g,_ in peaks[p]))
            for delta in np.arange(-2,3.01,.25):
                cut=1/(1+np.exp(delta-.273))
                print(delta,dict(Counter(g for g,s in peaks[p] if s>cut)))

if __name__=='__main__':calibrate()
