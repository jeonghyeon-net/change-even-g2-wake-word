"""Penalize the dialogue53 false wake, minimizing background logit drift."""
from cal43 import Path,stock,apply,scores,replay,np,ThreadPoolExecutor,hashlib,tempfile,Counter,fixed
from stream27 import features, trace, mask, say
from build_mix45 import build, PATCH


def train(raw, audio, protect):
    x=trace(features(audio),image=raw)[:,mask[:,0]]
    h=bytearray(PATCH.read_bytes())
    packed=np.frombuffer(h,'u1',250,4)
    first=np.nonzero(mask)[1]==0
    q=packed[first].astype(float)-127
    bias=float(np.frombuffer(h,'<f2',1)[0])
    v=x[7992-3]
    assert abs(1/(1+np.exp(-v@q-bias))-.836426)<.02
    gram=x.T@x
    if protect:
        rng=np.random.default_rng(55)
        clips=[np.pad(say(voice,'고래야',speed),(int(rng.integers(640)),0))
               for voice in ('ko','ko+m1','ko+f1','ko+m2','ko+f2','ko+f4')
               for speed in (119,141,159,179,196)]
        pcm=np.concatenate(clips)
        z=trace(features(np.r_[pcm,pcm+100*rng.normal(size=len(pcm))]),image=raw)[:,mask[:,0]]
        high=z[z@q+bias>-4]
        gram+=100*(high.T@high)
    direction=np.linalg.solve(gram+.001*np.eye(len(v)),v)
    updated=np.clip(np.rint(q-2.1*direction/(v@direction)),-127,128)
    print('logits',v@q+bias,v@updated+bias,'changed',np.sum(q!=updated))
    packed[first]=(updated+127).astype('u1')
    return bytes(h)


def main(protect=False, recover=False):
    with np.load('conversation53.npz') as d:
        x=d['pcm'][:int(d['end'])].astype(float)
    noisy=x+100*np.random.default_rng(530).normal(size=len(x))
    raw=build(stock.read_bytes())
    if recover:
        h=bytearray(Path('patches/protect55.raw').read_bytes())
        np.frombuffer(h,'<f2',1)[0]+=.6
        patch=bytes(h)
    else:
        patch=train(raw,noisy,protect)
    candidate=apply(stock.read_bytes(),patch,True,True)
    digest=hashlib.sha256(candidate).hexdigest()
    print(digest)
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(4) as pool:
        paths=[Path(tmp)/'mix45',Path(tmp)/('LAB_ONLY_'+digest[:12]+'.fwpk.test')]
        for p,b in zip(paths,[raw,candidate]):
            p.write_bytes(b);assert p.read_bytes()==b
        jobs=[(l,[pool.submit(scores,(p,a)) for p in paths]) for a,l in [*fixed(),(x,None),(noisy,None)]]
        for labels,j in jobs:
            detected=[]
            for p,job in zip(paths,j):
                r=job.result();ev=replay(p,r)
                assert ev==replay(stock,r) and all(v==b'd\0' for _,_,v in ev)
                if labels:
                    hits=[next((i,g) for i,k,g in labels if i<=t<k) for t,_,_ in ev]
                    assert len(hits)==len(set(hits))
                    detected.append(set(hits));print(p.name,Counter(g for _,g in hits))
                else:print(p.name,len(ev),r[7989,0])
            if labels:print('lost',detected[0]-detected[1],'gained',detected[1]-detected[0])
    out=Path('patches/recover55.raw' if recover else 'patches/protect55.raw' if protect else 'patches/suppress55.raw')
    if not out.exists():
        with out.open('xb') as f:f.write(patch)
    assert out.read_bytes()==patch

if __name__=='__main__':main()
