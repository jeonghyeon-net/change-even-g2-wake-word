"""Cross-check the inferred XIP/RAM mapping; conditional on startup settings."""
from dynamic50 import Adaptive, verify, stock, tp, Path, apply, tempfile


def interval(path):
    verify(path)
    old=tp.image
    try:
        tp.image=path
        ins={a-tp.base:(op,args) for lo,hi in [(0x6df8,0x6e06),(0x6f50,0x6f7a),(0x879e,0x87a8),
             (0x8882,0x8890),(0x8b78,0x8ba2),(0xecd2,0xecdc),(0xef64,0xef68)]
             for a,(_,op,args) in tp.decode(lo,hi)}
    finally:tp.image=old
    def check(addr,op,*args):
        assert ins[addr]==(op,list(args)),(hex(addr),ins[addr])
    check(0x8882,'lrw','r4','0x2002e744')
    check(0x8884,'movi','r1','2')
    check(0x8886,'lrw','r3','0x20026c7c')
    check(0x888c,'st.w','r1','r4','0x58')
    check(0x888e,'st.w','r3','r4','0x5c')
    count=int(ins[0x8884][1][1])
    delta=0x1020f704-(int(ins[0x8886][1][1],16)-0x10000000)
    assert path.read_bytes()[0x958c+0xf704:][:9]==b'hey_even\0'
    for addr,entry,field in [(0xecd2,0x6f74,'0x30'),(0xecd8,0x6f50,'0x24')]:
        check(addr,'bsr',hex(tp.base+entry+delta))
        check(entry,'lrw','r3','0x20027b60');check(entry+2,'ld.w','r0','r3',field)
    check(0x879e,'mov','r0','r6');check(0x87a4,'bsr','0x10208b78')
    check(0x8b7a,'ld.w','r3','r0','0x0');check(0x8b7c,'ld.w','r4','r3','0x1c')
    check(0x8b7e,'ld.w','r3','r3','0x24');check(0x8b80,'mult','r4','r3')
    check(0x8b82,'bsr',hex(tp.base+0xef64-delta))
    check(0xef64,'lrw','r0',hex(0x2002e744+0x58));check(0xef66,'jmp','r15')
    check(0x6df8,'movi','r2','10');check(0x6dfa,'st.w','r2','r4','0x1c')
    check(0x6e02,'movi','r2','4');check(0x6e04,'st.w','r2','r4','0x24')
    check(0x8b86,'movi','r3','62500');check(0x8b8a,'rotli','r3','r3','4')
    check(0x8b8e,'ld.w','r2','r0','0x0');check(0x8b90,'mult','r2','r3')
    check(0x8b94,'lsri','r2','r2','2');check(0x8b98,'addi','r1','1')
    check(0x8b9a,'mult','r4','r1');check(0x8b9c,'cmplt','r2','r4')
    check(0x8ba0,'bf','0x10208be0')
    limit=((count*(62500<<4))&0xffffffff)>>2
    return limit//(10*4)+1


def main():
    with tempfile.TemporaryDirectory() as tmp:
        for name in ('stock','mix45','margin56'):
            p=Path(tmp)/name
            raw=stock.read_bytes()
            p.write_bytes(raw if name=='stock' else apply(raw,Path('patches/'+name+'.raw').read_bytes(),True,True))
            n=interval(p);assert n==12501
            probe=Adaptive(p)
            for _ in range(6250):assert not probe.step([0,0],interval=n)
            assert (probe.offset,probe.count)==(0,12500)
            assert not probe.step([.57,0],interval=n)
            assert (probe.offset,probe.count)==(5,1)
            assert [e[1] for e in probe.step([.8,0],interval=n)]==[100]
            assert (probe.offset,probe.count)==(0,1)
            print(name,n,'slot boundary and reset OK')

if __name__=='__main__':main()
