from test43 import fresh,save
from cal43 import stock,apply,Path,np,hashlib,tempfile,ThreadPoolExecutor,scores,replay,Counter
from check31 import audit
from early39 import W
import sys


def main(filename):
    raw=stock.read_bytes();b=Path(filename).read_bytes();w=b[W:]
    patch=w[:4]+w[516:766]+w[2046:9851]+w[0x267c:0x2bfc]+w[0x2e7c:0x2e7c+2613]
    assert apply(raw,patch,True,True)==b
    save(Path('patches/daily44.raw'),patch)
    audit('daily44',hashlib.sha256(b).hexdigest(),early=True)
    with tempfile.TemporaryDirectory() as tmp,ThreadPoolExecutor(4) as pool:
        ref=Path(tmp)/'cal43';ref.write_bytes(apply(raw,Path('patches/cal43.raw').read_bytes(),True,True))
        paths=[ref,Path(filename)];peaks={p:[] for p in paths}
        jobs=[(i,p,l,pool.submit(scores,(p,x))) for i,(x,l) in enumerate(fresh()) for p in paths]
        for i,p,l,job in jobs:
            rows=job.result();ev=replay(p,rows);assert ev==replay(stock,rows)
            assert all(b==b'd\0' for _,_,b in ev)
            times=[t+.625 for t,_,_ in ev]
            hits=Counter(g for a,b,g in l if any(a<=t<b for t in times))
            idle=sum(not any(a<=t<b for a,b,_ in l) for t in times)
            print(i,p.name,hits,'idle',idle,'duplicates',len(ev)-idle-sum(hits.values()))
            ends=np.arange(len(rows))+3.625
            for a,b,g in l:
                u,v=np.searchsorted(ends,[a,b]);peaks[p].append((g,rows[u:v,0].max()))
        for p in paths:
            daily=sorted((s for g,s in peaks[p] if g=='daily'),reverse=True)
            for budget in (0,2,8):
                print(p.name,'ranking only',budget,Counter(g for g,s in peaks[p] if s>daily[budget]))

if __name__=='__main__':main(sys.argv[1])
