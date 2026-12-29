"""Interpret representative FIFO routines with nonnegative, aligned inputs."""
from handoff61 import tp, stock, apply, Path, TemporaryDirectory, test
from struct import pack

Q,BUF,IO=0x2002ecd8,0x2002e880,0x60000


class FIFO:
    def __init__(self,path):
        old=tp.image
        try:
            tp.image=path
            self.code={a:v for lo,hi in [(0x8cd8,0x8ce4),(0x6f9c,0x6ffa),(0xec40,0xec9a)]
                       for a,v in tp.decode(lo,hi)}
        finally:tp.image=old
        self.reset()

    def reset(self):
        self.words={};self.data=dict.fromkeys(range(BUF,BUF+64),0xaa)
        self.run(0x8cd8)
        assert self.words=={Q:0,Q+4:0,Q+8:BUF,Q+12:64,Q+16:8}

    def run(self,entry):
        r={} if entry==0x8cd8 else {'r0':Q,'r1':IO}
        pc=tp.base+entry
        for _ in range(256):
            pc,op,args=self.code[pc];d,*a=args
            if op=='jmp':
                assert d=='r15';return r['r0']
            if op in ('movi','lrw'):r[d]=int(a[0],0)
            elif op=='bsr':
                pc=int(d,0);assert pc==tp.base+0x6f9c
            elif op=='mov':r[d]=r[a[0]]
            elif op in ('ld.w','st.w'):
                addr=r[a[0]]+int(a[1],0)
                if op=='ld.w':r[d]=self.words[addr]
                else:self.words[addr]=r[d]
            elif op in ('ldr.b','str.b'):
                addr=r[a[0]]+(r[a[1]]<<int(a[2]))
                assert BUF<=addr<BUF+64
                if op=='ldr.b':r[d]=self.data[addr]
                else:self.data[addr]=r[d]
            elif op in ('ldbi.b','stbi.b'):
                addr=r[a[0]];assert IO<=addr<IO+8
                if op=='ldbi.b':r[d]=self.data[addr]
                else:self.data[addr]=r[d]
                r[a[0]]+=1
            elif op in ('addu','subu','mult','divs'):
                x,y=(r[d],r[a[0]]) if len(a)==1 else map(r.get,a)
                assert 0<=min(x,y)<=max(x,y)<2**31
                r[d]=x+y if op=='addu' else x-y if op=='subu' else x*y if op=='mult' else x//y
            elif op=='cmpne':flag=r[d]!=r[a[0]]
            elif op=='cmplt':flag=r[d]<r[a[0]]
            elif op in ('br','bt','bf'):
                if op=='br' or flag==(op=='bt'):pc=int(d,0)
            else:raise ValueError(op)
        raise RuntimeError('step limit')

    def put(self,event):
        assert len(event)==8
        self.data.update(enumerate(event,IO))
        return self.run(0xec40)

    def pop(self):
        self.data.update(dict.fromkeys(range(IO,IO+8),0xcc))
        ok=self.run(0x6fb0)
        out=bytes(self.data[IO+i] for i in range(8))
        if not ok:assert out==b'\xcc'*8
        return out if ok else None

    def transfer(self,event):
        assert self.put(event)==1
        return self.pop()


def check(path):
    f=FIFO(path)
    for read in range(8):
        for count in range(8):
            f.reset()
            for i in range(read):assert f.transfer(pack('<II',100,i))==pack('<II',100,i)
            pending=[pack('<II',100+i%2,0xff007000+i) for i in range(count)]
            for event in pending:assert f.put(event)==1
            assert (f.words[Q],f.words[Q+4])==((read+count)%8*8,read*8)
            extra=bytes(range(8));before=f.words.copy(),f.data.copy()
            if count==7:
                assert f.put(extra)==0 and f.words==before[0]
                assert all(f.data[k]==before[1][k] for k in range(BUF,BUF+64))
            else:
                assert f.put(extra)==1;pending.append(extra)
            for event in pending:assert f.pop()==event
            assert f.pop() is None and f.words[Q]==f.words[Q+4]
    f.reset();test(path,f.transfer)
    print(path.name,'64 FIFO states OK')


if __name__=='__main__':
    check(stock)
    with TemporaryDirectory() as tmp:
        for name in ('mix45','margin56'):
            p=Path(tmp)/name
            p.write_bytes(apply(stock.read_bytes(),Path('patches/'+name+'.raw').read_bytes(),True,True))
            check(p)
