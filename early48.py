"""Early 0x200 score/debounce interpreter. Strategy calls mocked as in event12."""
from check31 import Path,evenota,KEY,apply,locate,json,hashlib
from event12 import Probe,stock,dp,tp
from tempfile import TemporaryDirectory
import random,struct


class Early:
    def __init__(self,fw,tmp):
        self.fw=fw;self.table=fw.index(stock.read_bytes()[dp.TABLE:dp.TABLE+176])
        prev=tp.image
        try:
            tp.image=Path(tmp)/'host';tp.image.write_bytes(bytes(dp.FW)+fw)
            self.code=dict(tp.decode(0x7f96,0x8058))
        finally:tp.image=prev
        self.reset()

    def reset(self):self.n=0;self.hist=[0]*20

    def step(self,scores):
        events=[]
        for slot in range(2):
            e=self.one(slot,scores)
            if e:events.append(e)
        self.n+=1;return events

    def one(self,j,scores):
        state=0x80000;ring=state+8;out=0xa0000
        r=dict(r1=self.table+j*88,r4=state,r5=ring+self.n%10*8,r6=j,r7=0,r8=ring,r9=1,r10=out,r11=j*88,r14=0x90000,r16=0,r17=1,fr10=1000.,fr11=10.)
        mem={state+92:self.table,state+j:0,out:dp.f32(scores[0]),out+4:dp.f32(scores[1])}
        mem.update({ring+4*i:v for i,v in enumerate(self.hist)})
        pc=tp.base+0x7f96;event=None
        for _ in range(160):
            if pc==tp.base+0x804a:break
            nxt,op,args=self.code[pc];d,*a=args
            if op in ('fldrs','ldr.b','ldr.w','str.b','str.w','ld.w','st.w','flds','fsts'):
                addr=r[a[0]]+(int(a[1],0) if len(a)==2 else r[a[1]]<<int(a[2]))
                if op.startswith(('str','st.','fst')):mem[addr]=r[d]
                elif addr in mem:r[d]=mem[addr]
                else:
                    assert addr-self.table-88*j in (76,80,84)
                    r[d]=struct.unpack_from('<I',self.fw,addr)[0]
            elif op=='addu':r[d]=(r[d] if len(a)==1 else r[a[0]])+r[a[-1]]
            elif op in ('fmovs','mov','fmtvrl'):r[d]=r[a[0]]
            elif op=='movi':r[d]=int(a[0])
            elif op=='fmuls':r[d]=dp.f32(r[a[0]]*r[a[1]])
            elif op=='fadds':r[d]=dp.f32(r[a[0]]+r[a[1]])
            elif op=='fdivs':r[d]=dp.f32(r[a[0]]/r[a[1]])
            elif op=='fstosi.rz':r[d]=int(r[a[0]])
            elif op=='fsitos':r[d]=dp.f32(r[a[0]])
            elif op=='lsli':r[d]=r[a[0]]<<int(a[1])
            elif op=='andi':r[d]=r[a[0]]&int(a[1])
            elif op=='addi':r[d]=r[a[0]]+int(a[1])
            elif op=='zextb':r[d]=r[a[0]]&255
            elif op=='cmplt':flag=r[d]<r[a[0]]
            elif op=='cmpne':flag=r[d]!=r[a[0]]
            elif op=='cmpnei':flag=r[d]!=int(a[0])
            elif op=='bez':assert r[d]!=0
            elif op=='bnezad':
                r[d]-=1
                if r[d]:nxt=int(a[0],0)
            elif op in ('bf','bt','br'):
                if op=='br' or flag==(op=='bt'):nxt=int(d,0)
            elif op=='bsr':
                target=int(d,0)-tp.base
                if target==0x80e0:
                    event=(r['r0'],r['r1'],r['r2'],r['fr0']);break
                if target==0x8240:r['fr0']=0.
                else:assert target==0x8260
            else:raise ValueError(op)
            pc=nxt
        else:raise RuntimeError('loop')
        self.hist=[mem[ring+4*i] for i in range(20)]
        return event


def main():
    raws=set()
    for row in json.loads(Path('firmware/index.json').read_text())[:5]:
        ota=Path('firmware/'+row['version']+'.bin').read_bytes()
        assert hashlib.sha256(ota).hexdigest()==row['sha256']
        raws.add(evenota.extract(ota,KEY))
    raw,=raws;fw=locate(raw)[0].by_type(2);assert raw[4:8]==bytes.fromhex('00020000')
    trial=apply(raw,Path('patches/mix45.raw').read_bytes(),True,True)
    with TemporaryDirectory() as tmp:
        probes=[Probe(stock),Early(fw.data,tmp),Early(trial[fw.offset:fw.offset+len(fw.data)],tmp)]
        def compare(scores):
            a,b,c=[p.step(scores) for p in probes]
            assert a==b==c and probes[0].hist==probes[1].hist==probes[2].hist
            return len(a)
        for slot in range(2):
            count=0
            for i in range(1001):
                for p in probes:p.reset()
                s=[0.,0.];s[slot]=i/1000;count+=compare(s)
            print(slot,count);assert count==(433,540)[slot]
        for p in probes:p.reset()
        rng=random.Random(48)
        print('4096 steps, events',sum(compare([rng.random() if rng.random()<.2 else 0 for _ in range(2)]) for _ in range(4096)))
        from releases46 import run,features,np,CMD
        from collections import Counter
        x=np.load('frozen20.npz')['x'];noise=np.random.default_rng(19)
        inputs=[features(x+n*noise.normal(size=len(x))) for n in (0,100)]
        rows=run((fw.offset+locate(raw)[1]-CMD,(raw,trial),inputs))
        for stream,want in zip(rows,({101:16,100:9},{},{100:60},{100:47}),strict=True):
            for p in probes:p.reset()
            counts=Counter()
            for row in stream:
                a,b,c=[p.step(row) for p in probes]
                assert a==b==c and probes[0].hist==probes[1].hist==probes[2].hist
                counts.update(e[1] for e in a)
            assert len(stream)==7435 and counts==want
            print(len(stream),counts)

if __name__=='__main__':main()
