"""Constrained training on frozen20 and conversation53; neither is blind."""
from suppress55 import (build, stock, PATCH, mask, trace, features, np, fixed, Path,
                        ThreadPoolExecutor, scores, replay, apply, hashlib, Counter)
from verify45 import corpus, save, audit


def train(raw, streams):
    h=bytearray(PATCH.read_bytes())
    packed=np.frombuffer(h,'u1',250,4)
    first=np.nonzero(mask)[1]==0
    q=packed[first].astype(float)-127
    bias=float(np.frombuffer(h,'<f2',1)[0])
    with ThreadPoolExecutor(4) as pool:
        arrays=list(pool.map(lambda x:trace(features(x),image=raw)[:,mask[:,0]],streams))
    x=np.vstack(arrays)
    s=x@q+bias
    sign=np.where(s>.273,1.,-1.)
    sign[-len(arrays[-1]):]=-1
    use=s>-6
    a=x[use]*sign[use,None]
    bound=.18-sign[use]*(s[use]-.273)
    delta=np.zeros_like(q)
    for step in range(3000):
        gap=bound-a@delta
        j=gap.argmax()
        if gap[j]<=0:break
        delta+=a[j]*(gap[j]+.01)/(a[j]@a[j])
        delta=np.clip(delta,-127-q,128-q)
    # Quantize, then greedily repair the worst remaining margin violations.
    d=np.rint(delta)
    def cost(err):return np.maximum(err,0)@np.maximum(err,0)
    for _ in range(150):
        e=bound-a@d
        options=[(cost(e-a[:,i]*k),i,k) for i in range(len(d)) for k in (-1,1) if -127<=q[i]+d[i]+k<=128]
        c,i,k=min(options)
        if c>=cost(e):break
        d[i]+=k
    print('steps',step,'changed',np.count_nonzero(d),'margin cost',cost(bound-a@d))
    packed[first]=(q+d+127).astype('u1')
    return bytes(h)


def main():
    with np.load('conversation53.npz') as d:x=d['pcm'][:int(d['end'])].astype(float)
    noisy=x+100*np.random.default_rng(530).normal(size=len(x))
    base=list(fixed())
    raw=build(stock.read_bytes())
    patch=train(raw,[a for a,_ in base]+[x,noisy])
    trial=apply(stock.read_bytes(),patch,True,True)
    digest=hashlib.sha256(trial).hexdigest();print(digest,flush=True)
    paths=[]
    for data in (raw,trial):
        p=Path('LAB_ONLY_'+hashlib.sha256(data).hexdigest()[:12]+'.fwpk.test')
        save(p,data);assert p.read_bytes()==data;paths.append(p)
    out=Path('patches/margin56.raw');save(out,patch)
    assert apply(stock.read_bytes(),out.read_bytes(),True,True)==trial
    audio,labels=corpus()
    tests=[(a,l,0) for a,l in base]+[(x,[],0),(noisy,[],0)]+[(a,labels,.625) for a in audio]
    with ThreadPoolExecutor(4) as pool:
        jobs=[(l,off,[pool.submit(scores,(p,a)) for p in paths]) for a,l,off in tests]
        for l,off,pair in jobs:
            prev=set()
            for p,job in zip(paths,pair):
                r=job.result();ev=replay(p,r)
                assert ev==replay(stock,r) and all(v==b'd\0' for _,_,v in ev)
                times=[t+off for t,_,_ in ev]
                hits={(i,g) for i,k,g,*_ in l if any(i<=t<k for t in times)}
                print(p.name,Counter(g for _,g in hits),'unassigned or duplicate',len(ev)-len(hits),'lost',Counter(g for _,g in prev-hits),flush=True)
                prev=hits
    audit('margin56',digest,early=True)

if __name__=='__main__':main()
