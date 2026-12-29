"""Compare saved detector code on identical synthesized clips. No hardware transport."""
from target14 import compile_target,trial,root,Probe,get,execute,c,tempfile,Path
from fit17 import features,scan,windows,np,say,TEST
from notify15 import dispatch,instructions,stock
from header16 import extract,format_header
import hashlib,zlib
new=root/'LAB_ONLY_9bb9915dc3b0.fwpk.test'

def run():
    raw=new.read_bytes();old=trial.read_bytes();offset=0x958c+0x2e760
    assert hashlib.sha256(raw).hexdigest().startswith('9bb9915dc3b0') and len(raw)==len(old)
    assert zlib.crc32(raw[0x958c:])==int.from_bytes(raw[44:48],'little')
    delta={i for i,(a,b) in enumerate(zip(old,raw)) if a!=b}
    assert delta<=set(range(44,48))|{offset+i for i in [0x14e,0x14f,0x242,0x243]}|set(range(offset+588,offset+1228))
    print('changed bytes vs prior',len(delta));p=Probe(new);queue=get(new);code=instructions(new);header=extract(new)
    assert code==instructions(stock) and header==extract(stock) and queue==get(stock) and p.code==Probe(stock).code
    with tempfile.TemporaryDirectory() as a,tempfile.TemporaryDirectory() as b:
        fns=[compile_target(Path(a)),compile_target(Path(b),new,'candidate17.npz')]
        models=[np.load(root/name) for name in ('direct9.npz','candidate17.npz')];q=np.stack([m['q'] for m in models],1).astype('f4');th=[int(m['t']) for m in models]
        j=n=0;totals=np.zeros((3,2),int)
        for v in ('ko','ko+m3','ko+f3','ko+m5','ko+f5','ko+m6','ko+m7'):
            stats=np.zeros_like(totals)
            for speed in (125,155,185):
                for text in TEST:
                    if text=='고래야말로':continue
                    j+=1;x=say(v,text,speed);w=windows(x);ref=(scan(features(x)).astype('f4')@q).reshape(-1,16,2).max(1);assert len(w)==len(ref)
                    group=0 if text=='고래야' else 1 if text in ('헤이 이븐','하이 이븐') else 2
                    hits=[False,False];p.reset();calls=0
                    for i,row in enumerate(w):
                        n+=1
                        for k,fn in enumerate(fns):
                            s=c.c_int();value=fn(j*1000+i,row.ctypes.data,c.byref(s));assert s.value==ref[i,k] and value==int(s.value>=th[k]);hits[k]|=bool(value)
                        ev=p.step([value,0])
                        if ev:
                            word=execute(queue,p.raw,ev[0]);msg=dispatch(code,word);assert msg==(780,1,b'd\x00')
                            assert format_header(header,msg,0,0)==format_header(extract(stock),dispatch(instructions(stock),100),0,0);calls+=1
                    assert bool(calls)==hits[1];stats[group]+=hits
                    if group and calls:print('false',v,speed,text,calls)
            print(v,stats.tolist());totals+=stats
        print('clips',j,'windows per build',n,'totals',totals.tolist());assert j==420
if __name__=='__main__':run()
