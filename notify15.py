"""Dispatch event word -> descriptor at entry to 83bc. No scheduler or wire emulation."""
from event12 import stock,trial,tp
from queue13 import get,execute,Probe

def instructions(path):
    prev=tp.image;tp.image=path
    try:return dict(item for lo,hi in [(0x8f32,0x8f5a),(0x975c,0x9770),(0x93f4,0x9422)] for item in tp.decode(lo,hi))
    finally:tp.image=prev

def dispatch(code,value):
    event=0x60000;mem={};r={'r4':event};stack=[];pc=tp.base+0x8f32
    def store(addr,size,val):
        for i in range(size):mem[addr+i]=(val>>(8*i))&255
    def read(addr,size):return bytes(mem[addr+i] for i in range(size))
    store(event,4,value)
    for _ in range(80):
        if pc==tp.base+0x8f5a:return None
        nxt,op,args=code[pc];d,*a=args
        if op=='ld.w':r[d]=int.from_bytes(read(r[a[0]]+int(a[1],0),4),'little')
        elif op in ('st.w','st.h','st.b'):store(r[a[0]]+int(a[1],0),{'st.w':4,'st.h':2,'st.b':1}[op],r[d])
        elif op=='cmpnei':flag=r[d]!=int(a[0])
        elif op=='bt':
            if flag:nxt=int(d,0)
        elif op=='br':nxt=int(d,0)
        elif op=='mov':r[d]=r[a[0]]
        elif op in ('lrw','movi'):r[d]=int(a[0],0)
        elif op=='ori':r[d]=r[a[0]]|int(a[1])
        elif op=='push':stack.append(r['r4'])
        elif op=='bsr':
            dest=int(d,0)-tp.base
            if dest==0x83bc:
                p=r['r0'];ptr=int.from_bytes(read(p+16,4),'little');n=int.from_bytes(read(p+24,4),'little')
                assert p==0x20026d5c and ptr==0x2002e914 and n==2
                return (int.from_bytes(read(p+4,2),'little'),mem[p+7],read(ptr,n))
            if dest in (0x975c,0x93f4):nxt=int(d,0)
            else:assert dest in (0x6c24,0x93dc) # log and pre-send side effects mocked
        else:raise ValueError(hex(pc),op)
        pc=nxt
    raise RuntimeError('loop')

if __name__=='__main__':
    assert instructions(stock)==instructions(trial)
    for path in (stock,trial):
        code=instructions(path);probe=Probe(path);q=get(path);counts={}
        for i in range(256):
            assert dispatch(code,i)==((0x30c,1,bytes((i,0))) if i in (100,101) else None)
        for j in range(2):
            for n in range(1001):
                probe.reset();scores=[0.,0.];scores[j]=n/1000;events=probe.step(scores)
                value=execute(q,probe.raw,events[0] if events else None)
                # Explicit handoff assumption: context +13 becomes event word.
                msg=dispatch(code,value);counts[msg]=counts.get(msg,0)+1
        assert counts=={None:1029,(780,1,b'd\x00'):433,(780,1,b'e\x00'):540}
        print(path.name,counts)
