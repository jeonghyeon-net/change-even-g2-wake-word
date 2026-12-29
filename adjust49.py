"""Fixed adjustment sensitivity, not a prediction of live adjustment timing."""
from event12 import Probe,stock,tp
from cal43 import Path,apply,scores,fixed,Counter,tempfile
import struct


def constants(path):
    prev=tp.image
    try:
        tp.image=path
        code={a-tp.base:(op,args) for a,(_,op,args) in tp.decode(0x8b58,0x8bec)}
    finally:tp.image=prev
    assert code[0x8b5a]==('flds',['fr0','r3','0x4'])
    assert code[0x8b70]==('st.w',['r2','r3','0x4'])
    assert code[0x8bc0]==('fadds',['fr0','fr0','fr2'])
    def value(pc):
        op,args=code[pc];assert op=='movih'
        return struct.unpack('<f',struct.pack('<I',int(args[1])<<16))[0]
    return value(0x8bb8),value(0x8ba2)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'mix45';p.write_bytes(apply(stock.read_bytes(),Path('patches/mix45.raw').read_bytes(),True,True))
        assert constants(stock)==constants(p)==(5.,150.)
        probes=[Probe(stock),Probe(p)]
        for path in (stock,p):
            streams=[(scores((path,x)),labels) for x,labels in fixed()]
            for adj in (0,5,50,100,150):
                counts=Counter()
                for rows,labels in streams:
                    for probe in probes:probe.reset()
                    for j,row in enumerate(rows):
                        a,b=[q.step(row,adjustment=adj) for q in probes]
                        assert a==b and probes[0].hist==probes[1].hist
                        for event in a:
                            g=next(g for i,k,g in labels if i<=j+3<k)
                            counts[g,event[1]]+=1
                print(path.name,adj,counts,flush=True)

if __name__=='__main__':main()
