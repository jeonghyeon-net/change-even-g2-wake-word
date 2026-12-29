from relay35 import scores,Path,np,json,stock,apply,tempfile,ThreadPoolExecutor
from event12 import Probe


def events(p,rows):
    probe=Probe(p)
    return [j+3 for j,row in enumerate(rows) if probe.step(row)]


def main():
    d=np.load('frozen20.npz');x=d['x'];labels=json.loads(str(d['labels']));rng=np.random.default_rng(19)
    with tempfile.TemporaryDirectory() as tmp,ThreadPoolExecutor(6) as pool:
        p=Path(tmp)/'deep40';p.write_bytes(apply(stock.read_bytes(),Path('patches/deep40.raw').read_bytes(),True,True))
        cases=[]
        for noise in (0,100):
            bg=noise*rng.normal(size=len(x));a=x+bg
            for t in events(p,scores((p,a))):
                i,k,v,s,text,_=next(r for r in labels if r[0]<=t<r[1])
                if text not in ('오늘 날씨 알려줘','지금 몇 시야'):continue
                l=max(0,i-100);start=(i-l)*640;stop=(k-l)*640
                clip=a[l*640:(k+10)*640];z=bg[l*640:(k+10)*640]
                onset=np.flatnonzero(abs(x[i*640:k*640])>100)[0]/16
                jobs=[]
                for mode in ('both','only','prev'):
                    b=clip.copy();b[stop:]=z[stop:]
                    if mode=='only':b[:start]=z[:start]
                    if mode=='prev':b[start:]=z[start:]
                    jobs.append(pool.submit(scores,(p,b)))
                cases.append(((noise,v,s,text),t-i,i-l,k-i,onset,jobs))
        assert len(cases)==6
        for name,offset,start,length,onset,jobs in cases:
            ms=lambda j:round(j*40+25-onset,1)
            print(name,ms(offset),[[ms(j-start) for j in events(p,f.result()) if start<=j<start+length] for f in jobs])

if __name__=='__main__':main()
