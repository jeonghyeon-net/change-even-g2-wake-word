"""Interpret selected 2.3.0.24 strategy instructions, not the full CPU."""
from interval58 import interval, tp, stock, Path, tempfile, apply
from dynamic50 import Adaptive, Probe, dp, struct, scores, fixed, Counter

MASK=0xffffffff
BASE=0x2002e84c


def signed(x):return x if x<2**31 else x-2**32

def floating(x):return struct.unpack('<f',struct.pack('<I',x))[0]

def bits(x):return struct.unpack('<I',struct.pack('<f',x))[0]


class Machine(Probe):
    def __init__(self,path):
        super().__init__(path)
        assert interval(path)==12501
        old=tp.image
        try:
            tp.image=path
            self.strategy=dict(tp.decode(0x8b58,0x8bec))
            self.strategy.update(tp.decode(0xef64,0xef68))
        finally:tp.image=old
        # Synthetic context pointer and assumed startup configuration.
        self.mem={0x80000:0x20027b60,0x20027b7c:10,0x20027b84:4,0x2002e79c:2}
        self.call(0x8b68)

    def call(self,entry):
        pc=tp.base+entry
        r={'r0':0x80000};ret=None
        for _ in range(80):
            pc,op,args=self.strategy[pc]
            d,*src=args
            if op=='push':continue
            if op in ('jmp','pop'):
                if ret is None:return r.get('fr0')
                pc,ret=ret,None
            elif op=='bsr':
                if d=='0x100264dc':ret,pc=pc,tp.base+0xef64
                else:assert d=='0x10206c24'  # omit log transport
            elif op in ('lrw','movi'):r[d]=int(src[0],0)
            elif op=='movih':r[d]=int(src[0])<<16
            elif op in ('ld.w','st.w','flds','fsts'):
                addr=r[src[0]]+int(src[1],0)
                if op=='ld.w':r[d]=self.mem[addr]
                elif op=='st.w':self.mem[addr]=r[d]
                elif op=='flds':r[d]=floating(self.mem[addr])
                else:self.mem[addr]=bits(r[d])
            elif op=='mult':r[d]=(r[d]*r[src[0]])&MASK
            elif op=='addi':r[d]=(r[d]+int(src[0]))&MASK
            elif op=='lsri':r[d]=r[src[0]]>>int(src[1])
            elif op=='rotli':
                x,n=r[src[0]],int(src[1]);r[d]=((x<<n)|(x>>(32-n)))&MASK
            elif op=='cmplt':flag=signed(r[d])<signed(r[src[0]])
            elif op=='fcmplts':flag=r[d]<r[src[0]]
            elif op=='bf':
                if not flag:pc=int(d,0)
            elif op=='br':pc=int(d,0)
            elif op=='fmtvrl':r[d]=floating(r[src[0]])
            elif op=='fadds':r[d]=floating(bits(r[src[0]]+r[src[1]]))
            elif op in ('fstosi.rz','fmfvrl'):r[d]=int(r[src[0]])&MASK
            else:raise ValueError(op)
        raise RuntimeError('no return')

    def step(self,row):
        events=[]
        for slot in range(2):
            self.call(0x8b78)
            event=dp.run(self.raw,self.pre,slot,row,continuation=self.post,adjustment=self.call(0x8b58))
            if event:
                events.append(event);self.call(0x8b68)
        self.n+=1
        return events


def main():
    with tempfile.TemporaryDirectory() as tmp:
        for name in ('stock','mix45','margin56'):
            p=Path(tmp)/name;raw=stock.read_bytes()
            p.write_bytes(raw if name=='stock' else apply(raw,Path('patches/'+name+'.raw').read_bytes(),True,True))
            m=Machine(p)
            for count,offset,result in [(12499,0,(12500,0)),(12500,0,(0,5)),(12500,149,(0,150)),
                                        (12500,150,(12501,150)),(MASK,5,(0,5)),(53687091,0,(53687092,0))]:
                m.mem[BASE+12]=count;m.mem[BASE+4]=bits(offset);m.call(0x8b78)
                assert (m.mem[BASE+12],m.call(0x8b58))==result
            for audio,labels in fixed():
                rows=scores((p,audio))
                for start in (0,145):
                    m=Machine(p);a=Adaptive(p);hits=Counter()
                    m.mem[BASE+12]=a.count=12500;m.mem[BASE+4]=bits(start);a.offset=start
                    for j,row in enumerate(rows):
                        events=m.step(row)
                        assert events==a.step(row,interval=12501)
                        assert (m.mem[BASE+12],m.call(0x8b58),m.hist)==(a.count,a.offset,a.hist)
                        for e in events:
                            g=next(g for i,k,g in labels if i<=j+3<k)
                            if name!='stock':assert g!='old' and e[1]==100
                            hits[g]+=1
                    print(name,start,hits,flush=True)

if __name__=='__main__':main()
