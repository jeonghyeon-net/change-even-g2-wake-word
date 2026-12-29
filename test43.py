from cal43 import Path,stock,apply,scores,replay,np,ThreadPoolExecutor,hashlib,tempfile,Counter,group,fixed,say
from check31 import audit


def fresh():
    rng=np.random.default_rng(43);parts=[];labels=[];n=0
    daily=['커피 한 잔 할래','저녁에 다시 전화할게','지하철이 늦었어','이거 얼마야','잠깐 기다려','내일 같이 가자','점심은 뭐 먹지','문 좀 닫아 줘']
    for v in ('ko+m3','ko+f3','ko+m6','ko+f5'):
        for speed in (128,153,183):
            for t in rng.permutation(daily+['고래야']*4+['오래야','거래야','그래야','고래 사진 찍었어','Hey Even','Hi Even','헤이 이븐','하이 이븐']):
                a=say('en-us' if t.isascii() else v,str(t),speed);u=np.flatnonzero(abs(a)>100);a=a[u[0]:u[-1]+1]
                gap=int(rng.choice([4800,12800,32000])+rng.integers(640));i=n+gap;n=i+len(a)
                parts.extend([np.zeros(gap),a]);labels.append((i/640,n/640+5,group(t)))
    x=np.concatenate(parts+[np.zeros(16000)])
    print('fresh',hashlib.sha256(x.tobytes()).hexdigest(),Counter(g for _,_,g in labels))
    return [(x,labels),(x+100*rng.normal(size=len(x)),labels)]


def save(p,b):
    if not p.exists():
        with p.open('xb') as f:f.write(b)
    assert p.read_bytes()==b


def main():
    raw=stock.read_bytes();base=Path('patches/tail42.raw').read_bytes()
    before=apply(raw,base,True,True);patch=bytearray(base);bias=np.frombuffer(patch,'<f2',1);bias[0]+=3
    trial=apply(raw,patch,True,True);digest=hashlib.sha256(trial).hexdigest()
    print(digest,[j for j,(a,b) in enumerate(zip(before,trial,strict=True)) if a!=b])
    p=Path('LAB_ONLY_'+digest[:12]+'.fwpk.test');save(p,trial);save(Path('patches/cal43.raw'),patch)
    with tempfile.TemporaryDirectory() as tmp,ThreadPoolExecutor(6) as pool:
        ref=Path(tmp)/'deep40';ref.write_bytes(apply(raw,Path('patches/deep40.raw').read_bytes(),True,True))
        jobs=[(i,path,l,pool.submit(scores,(path,x))) for i,(x,l) in enumerate([*fixed(),*fresh()]) for path in ([p] if i<2 else [ref,p])]
        for i,path,l,job in jobs:
            rows=job.result();ev=replay(path,rows);assert ev==replay(stock,rows) and all(b==b'd\0' for _,_,b in ev)
            times=[t+(0 if i<2 else .625) for t,_,_ in ev]
            hits=Counter(g for a,b,g in l if any(a<=t<b for t in times))
            idle=sum(not any(a<=t<b for a,b,_ in l) for t in times)
            print(i,path.name,hits,'idle',idle,'duplicates',len(ev)-idle-sum(hits.values()),flush=True)
    audit('cal43',digest,early=True)

if __name__=='__main__':main()
