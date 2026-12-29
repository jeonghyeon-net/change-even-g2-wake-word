"""Compare partial CPU paths on identical NPU scores; no hardware transport."""
from projection30 import np,build,features,Path,tempfile,sp,stock
from check31 import apply
from queue13 import get,execute,Probe
from header16 import extract,format_header,instructions,dispatch
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import json,hashlib,struct,zlib


def scores(task):
    path,audio=task
    with tempfile.TemporaryDirectory() as d:
        w=features(audio);exe=build(Path(d));o=Path(d)/'out'
        sp.run([exe,path.resolve(),o],input=w.tobytes(),cwd=d,timeout=180,check=True)
        y=np.fromfile(o,'<f4').reshape(len(w),256)
        assert (y[:,2:].view('<u4')==0xffffffff).all() and np.isfinite(y[:,:2]).all()
        return y[:,:2].copy()


def replay(path,rows):
    probe=Probe(path);q=get(path);code=instructions(path);bundle=extract(path)
    events=[];seq=250;prefix=0x12345678
    for i,row in enumerate(rows):
        ev=probe.step(row);assert len(ev)<=1
        value=execute(q,probe.raw,ev[0] if ev else None)
        assert value==(ev[0][1] if ev else 0)
        msg=dispatch(code,value) # Assumed event word handoff; fresh queue each time.
        if not value:
            assert msg is None
            continue
        header,nxt,payload=format_header(bundle,msg,seq,prefix)
        initial=struct.pack('<IHBBH',prefix,0x30c,seq,1,6)
        assert header==initial+struct.pack('<I',zlib.crc32(initial))
        assert payload==bytes([value,0]) and nxt==(seq+1)%256
        events.append((i+3,header,payload));seq=nxt
    return events


def main():
    raw=apply(stock.read_bytes(),Path('patches/time34.raw').read_bytes(),True)
    assert hashlib.sha256(raw).hexdigest()=='8ecdca2530f33c42e58dd1311c13defa2090cf79f9e571d98cef4a3ed1649bfe'
    with tempfile.TemporaryDirectory() as d:
        trial=Path(d)/'trial';trial.write_bytes(raw);assert trial.read_bytes()==raw
        data=np.load('frozen20.npz');x=data['x'];labels=json.loads(str(data['labels']))
        assert hashlib.sha256(x.tobytes()).hexdigest()=='449d1e6f7f9608f07e531efc98eca22b231427642dd8aae4c2f6419a47c8d2b2'
        rng=np.random.default_rng(19);audio=[x+n*rng.normal(size=len(x)) for n in (0,100)]
        tasks=[(p,a) for p in (stock,trial) for a in audio]
        with ThreadPoolExecutor(4) as pool:results=list(pool.map(scores,tasks))
        expected=[{('even',101):16,('even',100):9},{},{('target',100):39,('other',100):1},{('target',100):35}]
        for (p,_),rows,want in zip(tasks,results,expected,strict=True):
            assert len(rows)==(len(x)-2320)//640+1==7435
            a=replay(stock,rows);b=replay(trial,rows);assert a==b
            counts=Counter((next(g for i,k,_,_,_,g in labels if i<=t<k),payload[0]) for t,_,payload in a)
            assert counts==want,(counts,want)
            assert len({next(i for i,k,*_ in labels if i<=t<k) for t,_,_ in a})==len(a)
            if p==trial:
                wrong=[s for i,k,_,_,s,g in labels if g!='target' and any(i<=t<k for t,_,_ in a)]
                assert wrong==(['오래야'] if ('other',100) in want else [])
            print(p.name,len(rows),len(a),counts,flush=True)
if __name__=='__main__':main()
