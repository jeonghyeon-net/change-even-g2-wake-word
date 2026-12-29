"""Representative two-slot selection and synthetic insertion stress test."""
from queue13 import stock, get, batch, Probe, dp
from check31 import apply
from pathlib import Path
from tempfile import TemporaryDirectory


def test(path):
    code=get(path);raw=path.read_bytes();probe=Probe(path)
    assert code==get(stock)
    n=0
    for i in range(58,101,2):
        for j in range(47,101,2):
            probe.reset();events=probe.step([i/100,j/100])
            assert len(events)==2
            for order in (events,events[::-1]):
                records,value=batch(code,raw,order)
                assert records==[(k,v,s,0,0) for k,v,_,s in order]
                def margin(e):return dp.f32(e[3]-dp.f32((56.7,46.)[e[0]]))
                assert value==max(order,key=margin)[1]
                n+=1
    tied=[(0,100,0,64.),(1,101,0,dp.f32(46.+dp.f32(64.-dp.f32(56.7))))]
    assert margin(tied[0])==margin(tied[1])
    for order in (tied,tied[::-1]):assert batch(code,raw,order)[1]==order[0][1]
    entries=[(i//2,100+i%2,i,60.) for i in range(9)]
    for i in range(8):
        key=entries[i][:2]
        seq=entries+[(*key,99,80.),(*key,98,70.)]
        records,_=batch(code,raw,seq,insert_only=True)
        assert records==[(k,v,80. if tag==i else s,tag,0) for k,v,tag,s in entries[:8]]
    print(path.name,n,'paired orders, 2 ties, 8 capacity tests')


if __name__=='__main__':
    test(stock)
    with TemporaryDirectory() as tmp:
        for name in ('mix45','margin56'):
            path=Path(tmp)/name
            path.write_bytes(apply(stock.read_bytes(),Path('patches/'+name+'.raw').read_bytes(),True,True))
            test(path)
