"""Interpret the test image's exact bridge disassembly, not the NPU or SoC.
Assumes XIP and SRAM mapping; push/pop use a logical return stack.
"""
from pathlib import Path
import ctypes as c, re, struct, subprocess, tempfile, hashlib
import decision_probe as dp

root=Path(__file__).resolve().parent
image=root/'LAB_ONLY_74090425f09a.fwpk.test'
base=0x10200000
slot=0x20026cac
buf=0x20000000

def decode(lo,hi):
    text=subprocess.check_output(['/tmp/csky-tc/bin/csky-abiv2-elf-objdump','-D','-b','binary','-m','csky','-EL','--adjust-vma=0x101f6a74',f'--start-address={base+lo}',f'--stop-address={base+hi}',image],text=True)
    for line in text.splitlines():
        m=re.match(r'([0-9a-f]+):\s+([0-9a-f]+)\s+(\S+)\s+(.*)',line)
        if m:
            addr=int(m[1],16); args=re.findall(r'fr\d+|r\d+|0x[0-9a-f]+|\d+',m[4].split('//')[0])
            yield addr,(addr+len(m[2])//2,m[3],args)

def step(code,mem,probs,seen):
    r={'r0':buf}; pc=base+0x8710; stack=[]; flag=False
    for _ in range(1200):
        if pc==base+0x8714:
            assert not stack and r['r0']==slot+12
            return tuple(mem[slot+i] for i in (12,16))
        seen.add(pc); nxt,op,args=code[pc]; d,*a=args
        if op=='bsr': r['r15']=nxt; nxt=int(d,0)
        elif op=='push': stack.append(r[d])
        elif op=='pop': nxt=stack.pop()
        elif op=='jmp': nxt=r[d]
        elif op=='mov': r[d]=r[a[0]]
        elif op in ('lrw','movi'): r[d]=int(a[0],0)
        elif op=='movih': r[d]=int(a[0])<<16
        elif op=='addi': r[d]=r[a[0] if len(a)>1 else d]+int(a[-1])
        elif op=='fmtvrl': r[d]=struct.unpack('<f',struct.pack('<I',r[a[0]]))[0]
        elif op=='fldrs':
            assert r[a[0]]==buf+2032 and int(a[2])==2
            r[d]=probs[r[a[1]]]
        elif op in ('ld.w','st.w','fsts'):
            adr=r[a[0]]+int(a[1],0)
            assert adr in mem
            if op=='ld.w': r[d]=mem[adr]
            else: mem[adr]=r[d]
        elif op=='fcmpzhss': flag=r[d]>=0
        elif op=='fcmphss': flag=r[d]>=r[a[0]]
        elif op=='fcmplts': flag=r[d]<r[a[0]]
        elif op=='cmphsi': flag=r[d]>=int(a[0])
        elif op=='cmpnei': flag=r[d]!=int(a[0])
        elif op=='cmpne': flag=r[d]!=r[a[0]]
        elif op in ('br','bf','bt'):
            if op=='br' or flag==(op=='bt'): nxt=int(d,0)
        elif op=='bez':
            if not r[d]: nxt=int(a[0],0)
        elif op=='bnezad':
            r[d]-=1
            if r[d]!=0: nxt=int(a[0],0)
        else: raise ValueError((pc,op))
        pc=nxt
    raise RuntimeError('execution limit')

def cases():
    for x in (10,29):
        seq=[16,26,x,12,38,2]
        yield seq,0.94,1
        yield [k for j in seq for k in (j,j,41)],0.94,1
        yield [16]+[41]*19+seq[1:],0.94,1
        yield [16]+[41]*20+seq[1:],0.94,0
        yield seq,0.49,0
        yield seq,0.5,1
        for i in range(6):
            for j in range(42):
                if j==seq[i] or (i==2 and j in (10,29)): continue
                yield seq[:i]+[j]+seq[i+1:],0.94,0

def main():
    raw=image.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='74090425f09aa6b354dc34bd24352f519ff69960aa06a6c5e59b04a41f112356'
    code=dict(decode(0x8710,0x8714));code.update(decode(0x2e760,0x2e772));code.update(decode(0x2e77c,0x2e85a))
    threshold=list(dp.instructions(raw)); seen=set();frames=pos=neg=0
    with tempfile.TemporaryDirectory() as t:
        so=Path(t)/'host.so'
        subprocess.run(['cc','-fPIC','-shared','-Os',root/'ctc_bridge.c','-o',so],check=True)
        fn=c.CDLL(str(so)).bridge;fn.restype=None
        for seq,conf,expected in cases():
            mem=dict.fromkeys(range(slot,slot+20,4),0);state=(c.c_uint*3)(); hits=0
            for sym in seq:
                p=(c.c_float*42)(*([(1-conf)/41]*42));p[sym]=conf
                out=(c.c_float*2)(); fn(state,p,out)
                result=step(code,mem,p,seen)
                assert result==tuple(out) and list(mem.values())[:3]==list(state),(seq,sym,mem,list(state))
                hits+=dp.run(raw,threshold,0,result)[0]; frames+=1
            assert hits==expected,(seq,hits)
            pos+=expected;neg+=1-expected
        for value in (-0.1,1.01):
            for index in (0,20,41):
                state=(c.c_uint*3)(5,39,9);mem=dict(zip(range(slot,slot+20,4),[5,39,9,1,1]))
                p=(c.c_float*42)();p[2]=1;p[index]=value
                out=(c.c_float*2)();fn(state,p,out)
                assert step(code,mem,p,seen)==tuple(out)==(0,0)
                assert list(state)==list(mem.values())[:3]==[0,0,0]
    assert seen==set(code)
    print('PASS malformed reset 6/6')
    print('PASS host vs interpreted C-SKY:',frames,'frames, positives',pos,'negatives',neg,'instructions visited',len(seen),'of',len(code))
    print('Unvisited:',[hex(k) for k in code if k not in seen])

if __name__=='__main__':main()
