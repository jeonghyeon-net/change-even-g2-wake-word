"""Interpret stock debounce up to activation function entry. Not UART."""
import decision_probe as dp
from target_probe import decode
import target_probe as tp
from hashlib import sha256
from itertools import product

stock=dp.ROOT/'data/codec.bin'
trial=dp.ROOT/'LAB_ONLY_f2ef0e6b8662.fwpk.test'
assert sha256(trial.read_bytes()).hexdigest()=='f2ef0e6b8662456edb7f9437dda20898d20807e2c95cbb1cad662bf71e0b4c2f'
class Probe:
    def __init__(self,path):
        self.raw=path.read_bytes();self.pre=list(dp.instructions(self.raw));prev=tp.image
        try:
            tp.image=path;self.code=dict(decode(0x87e2,0x8832));self.code.update(decode(0x8870,0x8876))
        finally:tp.image=prev
        self.reset()
    def reset(self):self.hist=[0]*20;self.n=0
    def step(self,scores,*,adjustment=0.):
        events=[]
        for j in range(2):
            e=dp.run(self.raw,self.pre,j,scores,continuation=self.post,adjustment=adjustment)
            if e:events.append(e)
        self.n+=1;return events
    def post(self,passed,r,mem,load):
        base=r['r4'];ring=base+8
        r.update(r5=ring+self.n%10*8,r7=ring,r8=1,r9=0,fr11=10.)
        mem[base+r['r11']]=0
        for i,x in enumerate(self.hist):mem[ring+4*i]=x
        pc=tp.base+(0x87e2 if passed else 0x8870);event=None
        for _ in range(120):
            if pc==tp.base+0x8866:break
            nxt,op,args=self.code[pc];d,*a=args
            if op in ('ld.w','st.w'):
                addr=r[a[0]]+int(a[1],0)
                if op=='ld.w':r[d]=load(addr)
                else:mem[addr]=r[d]
            elif op in ('ldr.w','str.w','ldr.b','str.b'):
                addr=r[a[0]]+(r[a[1]]<<int(a[2]))
                assert addr in mem
                if op.startswith('ldr'):r[d]=mem[addr]
                else:mem[addr]=r[d]
            elif op=='addu':r[d]=r[a[0]]+r[a[1]] if len(a)==2 else r[d]+r[a[0]]
            elif op=='andi':r[d]=r[a[0]]&int(a[1])
            elif op=='addi':r[d]=r[a[0]]+int(a[1])
            elif op=='zextb':r[d]=r[a[0]]&255
            elif op=='movi':r[d]=int(a[0])
            elif op=='mov':r[d]=r[a[0]]
            elif op=='cmpne':flag=r[d]!=r[a[0]]
            elif op=='cmpnei':flag=r[d]!=int(a[0])
            elif op=='bnezad':
                r[d]-=1
                if r[d]:nxt=int(a[0],0)
            elif op in ('bt','br'):
                if op=='br' or flag:nxt=int(d,0)
            elif op=='fdivs':r[d]=dp.f32(r[a[0]]/r[a[1]])
            elif op=='bsr':
                assert int(d,0)==tp.base+0x8980
                event=(r['r0'],r['r1'],r['r2'],r['fr0']);break
            else:raise ValueError(op)
            pc=nxt
        else:raise RuntimeError('loop')
        self.hist=[mem[ring+i*4] for i in range(20)]
        return event

def main():
    a,b=Probe(stock),Probe(trial);assert a.code==b.code and a.pre==b.pre
    for j in range(2):
        for bits in product((0,1),repeat=10):
            for p in (a,b):
                p.reset();p.hist[j::2]=bits;p.n=10
            x=[0.,0.];x[j]=1.
            e=a.step(x);assert e==b.step(x) and bool(e)==(sum(bits[1:])==0)
            if e:assert e[0][:3]==(j,100+j,0)
    print('PASS 2048 ring patterns, two slots')
    a.reset();b.reset();events=[]
    for i in range(40):
        scores=(float(i in (0,1,10,20,31)),0.)
        e=a.step(scores);assert e==b.step(scores)
        if e:events.append((i,e))
    print(events);assert [i for i,e in events]==[0,20,31]
if __name__=='__main__':main()
