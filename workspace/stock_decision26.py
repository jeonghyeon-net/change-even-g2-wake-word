"""Stock 2.5.1.12 vs representative host probes, score input only. Run from project root."""
from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
import os
import struct
from collections import Counter
from hashlib import sha256
from pathlib import Path

if not __debug__:
    raise RuntimeError('Assertions required')
os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
from g2lab import evenota, fwpk
import queue13 as q

F=q.dp.f32

def digest(data, expected):
    assert sha256(data).hexdigest()==expected

def check_code():
    ota=Path('firmware/2.5.1.12.bin').read_bytes()
    digest(ota,'1d839251ef2e765e5a67c6316e7154860a2c60978ef3fa3710488d1a2c5ba5ce')
    cur=evenota.extract(ota,'firmware/codec.bin')
    digest(cur,'e5991247f9119b3f18d79af71f38c7ec744b323adea8ae01853fe3debaa0d4eb')
    old=q.stock.read_bytes()
    digest(old,'b06dfef7faa2f1e52d2aacd07958d4b96ffc36dca5077ac9149e48f19fc9c4d0')
    assert fwpk.Container.parse(cur).by_type(2).offset==q.dp.FW==0x958c
    table=cur[0x1954c:][:176]
    digest(table,'2cd8ce5f9d52d8970e10cc44c6deb329a44a962b8754ce5b350a740067ad5c53')
    assert old[q.dp.TABLE:][:176]==table
    assert [struct.unpack_from('<III',table,i*88+76) for i in range(2)]==[(567,100,1),(460,101,1)]
    print('stock table and reference:',len(table),'bytes identical')
    # The existing decoder uses the reference firmware's fixed base. Current type-2 offset is identical.
    regions=[(0x8780,0x87e2),(0x87e2,0x8832),(0x8870,0x8876),(0x8982,0x8a08),
             (0x8a26,0x8aa2),(0x8ab8,0x8b46),(0x8926,0x892e),(0x8b58,0x8b66),(0x8b68,0x8bea)]
    shift=0x78
    fd=os.memfd_create('stock-codec');prior=q.tp.image
    counts=[]
    try:
        assert os.write(fd,cur)==len(cur)
        for lo,hi in regions:
            q.tp.image=q.stock; ref=list(q.tp.decode(lo,hi))
            q.tp.image=f'/proc/{os.getpid()}/fd/{fd}'; new=list(q.tp.decode(lo+shift,hi+shift))
            assert ref and ref[0][0]==q.B+lo and ref[-1][1][0]==q.B+hi
            counts.append(len(ref))
            for (i,(u,op,args)),(j,(v,op2,args2)) in zip(ref,new,strict=True):
                assert (j,v,op2)==(i+shift,u+shift,op)
                expected=args.copy()
                if op in ('bsr','bez','bt','bf','bnezad','br') and int(args[-1],0)>=q.B:
                    expected[-1]=hex(int(args[-1],0)+shift)
                if op=='lrw' and i-q.B in (0x899e,0x8a52,0x8a9a,0x8bda):
                    ptr=int(args[-1],0)-q.B+q.dp.FW
                    assert old[ptr:].split(b'\0',1)[0]==cur[ptr+0x3e8:].split(b'\0',1)[0]
                    expected[-1]=hex(int(args[-1],0)+0x3e8)
                assert expected==args2,(hex(i),args,args2)
    finally:
        q.tp.image=prior;os.close(fd)
    print('relocation checks',counts,'total',sum(counts))


def test():
    probe=q.Probe(q.stock);code=q.get(q.stock)
    def pick(events):
        return q.batch(code,probe.raw,events)[1]
    def step(a,b,adj=0):
        return probe.step((a/1000,b/1000),adjustment=adj)
    def margin(e):
        return F(e[3]-F((567,460)[e[0]]/10))
    for adj in (0,150):
        one=Counter()
        for slot,t in enumerate((567,460)):
            for n in range(1001):
                probe.reset();ev=step(n,0,adj) if slot==0 else step(0,n,adj)
                assert len(ev)==int(int(F(F(n/1000)*1000))>t+adj)==int(n>t+adj)
                out=pick(ev); assert out==(100+slot if ev else 0)
                one[out]+=1
        print('single',adj,one)
        dual=Counter();n=0
        for a in range(570+adj,1001,10):
            for b in range(470+adj,1001,10):
                probe.reset();ev=step(a,b,adj)
                assert [e[1] for e in ev]==[100,101]
                assert [e[3] for e in ev]==[F(a/10),F(b/10)]
                for order in (ev,ev[::-1]):
                    winner=pick(order);assert winner==max(order,key=margin)[1]
                    dual[winner]+=1;n+=1
        print('simultaneous',adj,n,dual)
        ties=Counter()
        for a in range(568+adj,1001):
            # Place nominally tied scores inside their integer bins (not on a truncation edge).
            probe.reset();ev=step(a,a-107+.125,adj)
            assert len(ev)==2 and [e[3] for e in ev]==[F(a/10),F((a-107)/10)]
            x,y=map(margin,ev)
            wins=(pick(ev),pick(ev[::-1]))
            assert wins==((100,101) if x==y else (100,100) if x>y else (101,101))
            ties[wins]+=1
        print('equal integer margins: order and reverse',adj,ties)
        for first in (0,1):
            for other in (0,1):
                for gap in range(1,12):
                    probe.reset();p=[0,0];p[first]=950
                    assert pick(step(*p,adj))==100+first
                    for _ in range(gap-1):assert not step(0,0,adj)
                    p=[0,0];p[other]=950
                    assert pick(step(*p,adj))==(100+other if first!=other or gap>=10 else 0)
        for gap in range(1,12):
            probe.reset();ev=step(900,850,adj);assert len(ev)==2 and pick(ev)==101
            for _ in range(gap-1):assert not step(0,0,adj)
            assert pick(step(900,0,adj))==(100 if gap>=10 else 0)
        print('ring: 44 single and 11 dual-then-loser sequences passed',adj)
    for a,b in [(900,850),(900,500),(700,593),(800,693),(568,461)]:
        probe.reset();ev=step(a,b)
        print('example',a,b,[margin(e) for e in ev],pick(ev),pick(ev[::-1]))

if __name__=='__main__':
    check_code();test()
