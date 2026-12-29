"""Candidate batches, with mocked getter/log calls and fresh queue. Not UART."""
from event12 import tp,dp,Probe,trial,stock
import struct
B=tp.base
Q=0x2002e7a8
CTX=0x51000

def get(path):
    old=tp.image
    try:
        tp.image=path;code={}
        for lo,hi in [(0x8982,0x8a08),(0x8a26,0x8aa2),(0x8ab8,0x8b48),(0x8926,0x892e)]:code.update(tp.decode(lo,hi))
        return code
    finally:tp.image=old

def execute(code,raw,event):
    records,value=batch(code,raw,[event] if event else [])
    if event:assert records==[(event[0],event[1],event[3],0,0)]
    return value

def batch(code,raw,events,*,insert_only=False):
    mem={Q:0,CTX+8:17,CTX+13:0,0x52004:dp.TABLE}
    r={'r14':0x53000}
    def load(addr):
        if addr in mem:return mem[addr]
        assert dp.TABLE<=addr<dp.TABLE+176
        return struct.unpack_from('<I',raw,addr)[0]
    def block(start,end):
        pc=B+start;flag=False
        for _ in range(512):
            if pc==B+end:return
            nxt,op,args=code[pc];d,*a=args
            if op in ('ld.w','flds','ld.b','st.w','fsts','st.b'):
                addr=r[a[0]]+int(a[1],0)
                if op in ('ld.w','flds','ld.b'):r[d]=load(addr) if op!='ld.b' else load(addr)&255
                else:mem[addr]=r[d] if op!='st.b' else r[d]&255
            elif op=='ldbi.w':r[d]=load(r[a[0]]);r[a[0]]+=4
            elif op=='str.w':mem[r[a[0]]+(r[a[1]]<<int(a[2]))]=r[d]
            elif op in ('lrw','movi','movih'):r[d]=int(a[0],0)<<(16 if op=='movih' else 0)
            elif op=='fmtvrl':r[d]=struct.unpack('<f',struct.pack('<I',r[a[0]]))[0]
            elif op in ('mov','fmovs','fmfvrl'):r[d]=r[a[0]]
            elif op=='lsli':r[d]=r[a[0]]<<int(a[1])
            elif op=='addi':r[d]=r[a[0] if len(a)==2 else d]+int(a[-1],0)
            elif op in ('mult','mula.32.l'):r[d]=(r[d] if op!='mult' else 0)+r[a[0]]*r[a[1]]
            elif op in ('cmplt','fcmplts'):flag=r[d]<r[a[0]]
            elif op=='cmpne':flag=r[d]!=r[a[0]]
            elif op=='cmphsi':flag=r[d]>=int(a[0])
            elif op=='fcmpzhss':flag=r[d]>=0
            elif op=='fstosi.rz':r[d]=int(r[a[0]])
            elif op=='fsitos':r[d]=float(r[a[0]])
            elif op in ('fmuls','fdivs','fsubs'):
                x,y=map(r.get,a);r[d]=dp.f32(x*y if op=='fmuls' else x/y if op=='fdivs' else x-y)
            elif op=='bez':
                if r[d]==0:nxt=int(a[0],0)
            elif op in ('bf','bt','br'):
                if op=='br' or flag==(op=='bt'):nxt=int(d,0)
            elif op=='bsr':
                if int(d,0)==0x100264dc:r['r0']=0x52000
                else:assert int(d,0)==B+0x6c24
            else:raise ValueError(hex(pc),op)
            pc=nxt
        raise AssertionError('step limit')
    for event in events:
        r.update(r0=event[0],r1=event[1],r2=event[2],r3=0,fr0=event[3])
        block(0x8982,0x89ce)
        assert 0<=mem[Q]<=8 and set(mem)=={CTX+8,CTX+13,0x52004,*range(Q,Q+20*mem[Q]+4,4)}
    records=[tuple(mem[Q+20*i+4*j] for j in range(1,6)) for i in range(mem[Q])]
    if insert_only:return records,None
    assert all(0<=row[0]<2 for row in records)
    r['r0']=CTX;block(0x8a26,0x8aa2);r['r4']=CTX
    block(0x8926,0x892e if records else 0x8936)
    return records,mem[CTX+13]

if __name__=='__main__':
    codes=[get(p) for p in (stock,trial)];assert codes[0]==codes[1]
    for p,code in zip((stock,trial),codes):
        probe=Probe(p);counts={}
        for j in range(2):
            for n in range(1001):
                probe.reset();scores=[0.,0.];scores[j]=n/1000;ev=probe.step(scores)
                value=execute(code,probe.raw,ev[0] if ev else None)
                assert value==(100+j if n>(567,460)[j] else 0),(j,n,value)
                counts[value]=counts.get(value,0)+1
        print(p.name,counts)
