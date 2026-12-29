"""Continuous zero input, not a simulation of physical sleep or VAD."""
from pause37 import trials, apply, stock, Path, np, scores, replay, ThreadPoolExecutor, tempfile, Counter
from dynamic50 import Adaptive
import hashlib


def main():
    gap,x,labels=next(trials())
    # Recover padded clips and preserve the first 36 target trials.
    clips=[x[a*640:(b-4)*640] for a,b,s in labels if s=='고래야']
    assert len(clips)==36
    print(hashlib.sha256(np.concatenate(clips).tobytes()).hexdigest())
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(6) as pool:
        paths=[]
        for name in ('mix45','margin56'):
            path=Path(tmp)/name
            path.write_bytes(apply(stock.read_bytes(),Path('patches/'+name+'.raw').read_bytes(),True,True))
            paths.append(path)
        jobs=[]
        # Independent recordings with a shared end phase; only the idle length changes.
        for seconds in (10,30,60):
            for i,clip in enumerate(clips[::3]):
                audio=np.pad(clip,(seconds*16000,16000))
                for p in paths:jobs.append((seconds,i,p,pool.submit(scores,(p,audio))))
        counts=Counter();refs={}
        for seconds,i,p,job in jobs:
            rows=job.result();events=replay(p,rows)
            assert events==replay(stock,rows)
            assert all(t+.625>=seconds*25 and v==b'd\0' for t,_,v in events)
            assert len(events)<=1
            counts[seconds,p.name,'base']+=len(events)
            tail=rows[seconds*25-4:].tobytes()
            assert refs.setdefault((i,p),tail)==tail
            probe=Adaptive(p)
            hits=[j for j,row in enumerate(rows) if probe.step(row,interval=50)]
            assert len(hits)<=1 and all(j+3.625>=seconds*25 for j in hits)
            counts[seconds,p.name,'interval50']+=len(hits)
        print(counts)

if __name__=='__main__':main()
