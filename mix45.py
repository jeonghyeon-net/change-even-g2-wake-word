from test43 import fresh,save
from cal43 import Path,stock,apply,np,ThreadPoolExecutor,scores,Counter,tempfile


def blend(k):
    assert 0<=k<=4
    a,b=[Path('patches/'+s+'.raw').read_bytes() for s in ('cal43','daily44')]
    buf=bytearray()
    for i,j,dtype in [(0,4,'<f2'),(4,8059,'u1'),(8059,9467,'<f2'),(9467,12080,'u1')]:
        x,y=[np.frombuffer(p[i:j],dtype).astype(float) for p in (a,b)]
        z=((4-k)*x+k*y)/4
        buf.extend((np.rint(z) if dtype=='u1' else z).astype(dtype).tobytes())
    assert len(buf)==12080 and (k not in (0,4) or buf==(a if k==0 else b))
    return bytes(buf)


def main():
    with tempfile.TemporaryDirectory() as d,ThreadPoolExecutor(5) as pool:
        paths=[]
        for k in range(5):
            p=Path(d)/str(k);p.write_bytes(apply(stock.read_bytes(),blend(k),True,True));paths.append(p)
        jobs=[(p,l,pool.submit(scores,(p,x))) for x,l in fresh() for p in paths]
        totals={p:Counter() for p in paths}
        for p,l,j in jobs:
            r=j.result();assert r[:,1].max()<.46
            ends=np.arange(len(r))+3.625
            for a,b,g in l:
                u,v=np.searchsorted(ends,[a,b]);totals[p][g]+=int(r[u:v,0].max()>=.568)
        for p in paths:print(p.name,totals[p])

if __name__=='__main__':main()
