"""Replay the representative decoder with hypothetical strategy intervals."""
from adjust49 import Probe, stock, tp, constants, struct, Path, apply, scores, fixed, Counter, tempfile
import decision_probe as dp


def verify(path):
    assert constants(path)==(5.,150.)
    prev=tp.image
    try:
        tp.image=path
        ins={a-tp.base:(op,args) for a,(_,op,args) in tp.decode(0x882e,0x8866)}
    finally:
        tp.image=prev
    assert ins[0x882e]==('bsr',['0x10208980'])
    assert ins[0x885c]==('ld.w',['r3','r3','0x54'])
    assert ins[0x885e]==('bez',['r3','0x10208866'])
    assert ins[0x8862]==('bsr',['0x10208b68'])
    raw=path.read_bytes()
    assert all(struct.unpack_from('<I',raw,dp.TABLE+88*j+84)[0]==1 for j in range(2))


class Adaptive(Probe):
    def reset(self):
        super().reset()
        self.offset=self.count=self.peak=0

    def step(self,row,*,interval):
        # interval = floor(limit / product) + 1 for positive, non-overflowing inputs.
        events=[]
        for slot in range(2):
            self.count+=1
            if self.count>=interval and self.offset<150:
                self.count=0
                self.offset+=5
                self.peak=max(self.peak,self.offset)
            event=dp.run(self.raw,self.pre,slot,row,continuation=self.post,adjustment=self.offset)
            if event:
                events.append(event)
                self.offset=self.count=0
        self.n+=1
        return events


def main():
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'mix45'
        p.write_bytes(apply(stock.read_bytes(),Path('patches/mix45.raw').read_bytes(),True,True))
        for path in (stock,p):verify(path)
        a,b=Adaptive(stock),Adaptive(p)
        for q in (a,b):
            for _ in range(30):q.step([0,0],interval=2)
            assert q.offset==150
            assert [e[1] for e in q.step([1,.47],interval=2)]==[100,101]
            assert q.offset==q.count==0
            assert not q.step([1,1],interval=2) and q.offset==5
        for path in (stock,p):
            streams=[(scores((path,x)),labels) for x,labels in fixed()]
            for interval in (20000,500,50,5):
                counts=Counter();peaks=[]
                for rows,labels in streams:
                    a.reset();b.reset()
                    for j,row in enumerate(rows):
                        ev=a.step(row,interval=interval)
                        assert ev==b.step(row,interval=interval)
                        assert (a.hist,a.offset,a.count)==(b.hist,b.offset,b.count)
                        for event in ev:
                            g=next(g for i,k,g in labels if i<=j+3<k)
                            counts[g,event[1]]+=1
                    peaks.append(a.peak)
                print(path.name,interval,peaks,counts)

if __name__=='__main__':main()
