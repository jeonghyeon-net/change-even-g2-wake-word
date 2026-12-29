from stream27 import np, stock, Path, process, mask, h, ThreadPoolExecutor
from fit26 import evaluate
import json, hashlib


def dataset(indices):
    pos, neg = [], []
    for j in indices:
        with np.load('/tmp/g2stream27_%d.npz'%j) as d:
            x=d['x']*mask[:,0]
            for i,k,target in d['labels']:
                if target:
                    block=x[max(0,i-3,k-21):k-3]
                    pos.append(np.pad(block,((18-len(block),0),(0,0)),mode='edge'))
                else:
                    neg.append(x[max(0,i-3):k-3])
    return np.stack(pos), np.vstack(neg)


def optimize(delay,offset=0):
    pos, neg = dataset(range(offset,offset+8))
    val, other = dataset(range(offset+8,offset+12))
    v = pos[:,-delay].mean(0)-neg.mean(0)
    w = v*30/abs(v).max();m=np.zeros_like(w);best=None
    for t in range(500):
        selected=pos[np.arange(len(pos)),(pos@w).argmax(1)]
        high=selected@w;low=neg@w
        temp=.25*(.05/.25)**(t/500)
        cut=np.quantile(low,.998)
        a=1/(1+np.exp(np.clip((high-cut-.15)/temp,-40,40)))
        b=1/(1+np.exp(np.clip((cut-low)/temp,-40,40)))
        g=a@selected/a.sum()-b@neg/b.sum()
        m=.92*m+.08*g;w=np.clip(w+(3-2.8*t/500)*m/(abs(m).max()+1e-10),-127,127)
        if t%25==24:
            q=np.rint(w);limit=np.quantile(neg@q,.9995)+.01
            hits=sum((val@q).max(1)>limit);false=sum(other@q>limit)
            score=hits-3*false
            if best is None or score>best[0]:best=(score,hits,false,limit,q)
    return best


def main(short=False):
    raw=stock.read_bytes();assert process(raw,process(raw))==raw
    with ThreadPoolExecutor(8) as pool:
        runs=list(pool.map(lambda d:optimize(d,12*short),range(1,17,2)))
    print('validation hits and false frames',[(r[1],r[2]) for r in runs],flush=True)
    _,_,_,limit,q=max(runs,key=lambda r:r[0]);a=np.zeros((128,2));a[:,0]=q
    head=np.array([.273-limit,-10],'<f2').tobytes()+h[4:516]+(a[mask]+127).astype('u1').tobytes()
    trial=process(raw,head);path=Path('LAB_ONLY_short28.fwpk.test' if short else 'LAB_ONLY_stream27.fwpk.test');path.write_bytes(trial)
    offset=raw.index(h);allowed=set(range(44,48))|set(range(offset,offset+4))|set(range(offset+516,offset+766))
    diff={i for i,(x,y) in enumerate(zip(raw,path.read_bytes(),strict=True)) if x!=y};assert diff<=allowed
    print(hashlib.sha256(trial).hexdigest(),len(diff),flush=True)
    d=np.load('frozen20.npz');rng=np.random.default_rng(19);tasks=[]
    assert hashlib.sha256(d['x'].tobytes()).hexdigest()=='449d1e6f7f9608f07e531efc98eca22b231427642dd8aae4c2f6419a47c8d2b2'
    for n in (0,100):
        tasks.append((path,n,d['x']+n*rng.normal(size=len(d['x'])),json.loads(str(d['labels']))))
    with ThreadPoolExecutor(2) as pool:list(pool.map(evaluate,tasks))
if __name__=='__main__':main()
