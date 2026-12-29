"""Check representative context -> event -> handler with mocked FIFO transport."""
from notify15 import tp, stock, instructions, dispatch, get, execute, Probe
from check31 import apply
from pathlib import Path
from tempfile import TemporaryDirectory
from struct import unpack_from


def bridge(path,transport=bytes):
    raw=path.read_bytes();old=tp.image
    try:
        tp.image=path
        code={a-tp.base:(op,*args) for lo,hi in [(0xee0c,0xee20),(0x8cc2,0x8cca),
              (0x8cd8,0x8ce4),(0x8d4c,0x8d72),(0x8f08,0x8f0a),(0x8f32,0x8f34)]
              for a,(_,op,args) in tp.decode(lo,hi)}
    finally:tp.image=old
    def check(pc,*args):assert code[pc]==args,(hex(pc),code[pc])
    delta=0x1e8a88
    check(0xee0c,'ld.w','r3','r14','0x4');check(0xee0e,'ld.b','r2','r3','0xd')
    check(0xee10,'bez','r2','0x1020ee20');check(0xee14,'ld.w','r3','r3','0x8')
    check(0xee16,'addi','r0','r14','8');check(0xee18,'st.w','r2','r14','0x8')
    check(0xee1a,'st.w','r3','r14','0xc');check(0xee1c,'bsr',hex(tp.base+0x8cc0+delta))
    check(0x8cc2,'mov','r1','r0');check(0x8cc4,'lrw','r0','0x2002ecd8')
    check(0x8cc6,'bsr',hex(tp.base+0xec40-delta))
    check(0x8cd8,'movi','r3','8');check(0x8cda,'movi','r2','64')
    check(0x8cde,'lrw','r0','0x2002ecd8');check(0x8ce0,'bsr','0x10206f9c')
    check(0x8d4c,'mov','r1','r14');check(0x8d52,'lrw','r0','0x2002ecd8')
    check(0x8d58,'bsr','0x10206fb0');check(0x8d5c,'lrw','r4','0x20026d38')
    check(0x8d5e,'bez','r0','0x10208d72');check(0x8d62,'ld.w','r3','r4','0x0')
    check(0x8d64,'bez','r3','0x10208d72');check(0x8d68,'ld.w','r3','r3','0x8')
    check(0x8d6a,'bez','r3','0x10208d72');check(0x8d6e,'mov','r0','r14');check(0x8d70,'jsr','r3')
    def word(addr):return unpack_from('<I',raw,0x958c+addr-0x10000000+delta-tp.base)[0]
    assert word(0x20026d38)==0x20026d3c and word(0x20026d3c+8)==tp.base+0x8f04
    check(0x8f08,'mov','r4','r0');check(0x8f32,'ld.w','r3','r4','0x0')
    notify=instructions(path)
    def send(ctx):
        value=ctx[int(code[0xee0e][-1],0)]
        if not value:return None
        event=bytearray(int(code[0x8cd8][-1]))
        for pc,v in [(0xee18,value),(0xee1a,unpack_from('<I',ctx,8)[0])]:
            off=int(code[pc][-1],0)-int(code[0xee16][-1]);event[off:off+4]=v.to_bytes(4,'little')
        assert unpack_from('<II',event)==(value,unpack_from('<I',ctx,8)[0])
        received=transport(event)
        assert received==event
        return dispatch(notify,unpack_from('<I',received)[0])
    return send


def test(path,transport=bytes):
    send=bridge(path,transport);ctx=bytearray(16);q=get(path);probe=Probe(path)
    for seq in (0,17,0xffffffff):
        ctx[8:12]=seq.to_bytes(4,'little')
        for i in range(256):
            ctx[13]=i
            assert send(ctx)==((780,1,bytes((i,0))) if i in (100,101) else None)
    ctx[8:12]=(17).to_bytes(4,'little')
    for slot in (0,1):
        for n in range(1001):
            probe.reset();row=[0.,0.];row[slot]=n/1000;ev=probe.step(row)
            ctx[13]=execute(q,probe.raw,ev[0] if ev else None)
            assert send(ctx)==((780,1,bytes((100+slot,0))) if n>(567,460)[slot] else None)
    print(path.name,'768 context cases and 2002 score cases OK')

if __name__=='__main__':
    test(stock)
    with TemporaryDirectory() as tmp:
        for name in ('mix45','margin56'):
            p=Path(tmp)/name;p.write_bytes(apply(stock.read_bytes(),Path('patches/'+name+'.raw').read_bytes(),True,True));test(p)
