from tap25 import *
from concurrent.futures import ThreadPoolExecutor
from g2lab.portable import process

def gather():
    raw=stock.read_bytes();assert process(raw,process(raw))==raw
    clips=[];groups=[]
    for voice in ('ko','ko+m1','ko+f1','ko+m2'):
        for rate in (135,175):
            for text in ('고래야','오래야','고래야','그래야','거래야','Hey Even','Hi Even'):
                w=features(say('en-us' if text.isascii() else voice,text,rate));clips.append(w);groups.append((text,len(w)))
    w=np.vstack(clips)
    with tempfile.TemporaryDirectory() as td:
        exe=build(Path(td))
        def job(j):
            with tempfile.TemporaryDirectory(dir=td) as d:
                local=Path(d)/'run';local.hardlink_to(exe);a=bytearray(766);a[4+4*j]=128;a[8+4*j]=64;a[516:518]=b'\xff\xff'
                y=variant(local,w,a).astype(float);assert ((y>0)&(y<1)).all();return np.log(y/(1-y))/128
        with ThreadPoolExecutor(12) as pool:x=np.hstack(list(pool.map(job,range(0,128,2))))
        np.savez('/tmp/g2train26.npz',x=x,groups=groups)
        print(x.shape)
if __name__=='__main__':gather()
