"""Synthetic posteriors -> host C bridge -> stock threshold interpreter.
Only models the first activation after an empty ten-frame window, major=1.
No hardware, acoustic inference, UART, or execution of target object code.
"""
from ctypes import CDLL, POINTER, c_uint, c_float
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import check_output, run
from struct import unpack_from
from window_probe import ROOT, place, adapt, arrays, main as gate, check
import decision_probe as dp


def main():
    gate()
    stock=(ROOT/'data/codec.bin').read_bytes()
    img=adapt(place(stock,arrays()))
    code=list(dp.instructions(img))
    check(code==list(dp.instructions(stock)), 'stock threshold changed')
    event=unpack_from('<I',img,dp.TABLE+80)[0]
    check(event==100 and unpack_from('<I',img,dp.TABLE+84)[0]==1,'event fields')
    with TemporaryDirectory() as d:
        lib=Path(d)/'bridge.so'; obj=Path(d)/'bridge.o'
        tc='/tmp/csky-tc/bin/csky-abiv2-elf-'
        src=ROOT/'ctc_bridge.c'
        run(['cc','-shared','-fPIC','-Wall','-Werror','-Os',src,'-o',lib],check=True)
        run([tc+'gcc','-std=c99','-Os','-ffreestanding','-mcpu=ck804ef','-mhard-float','-c',src,'-o',obj],check=True)
        print(check_output([tc+'size',obj],text=True))
        check(not check_output([tc+'nm','-u',obj]).strip(),'external dependencies')
        fn=CDLL(str(lib)).bridge
        fn.argtypes=[POINTER(c_uint),POINTER(c_float),POINTER(c_float)]
        fn.restype=None
        def simulate(seq,confidence=0.94):
            state=(c_uint*3)(); hits=[]
            for token in seq:
                p=(c_float*42)(*([(1-confidence)/41]*42));p[token]=confidence
                scores=(c_float*2)(); fn(state,p,scores)
                for i in range(2):
                    passed,_=dp.run(img,code,i,scores)
                    if passed:
                        check(i==0,'second activation slot')
                        hits.append(event)
            return hits
        pos=neg=0
        for sound in (29,10):
            seq=[16,26,sound,12,38,2]
            for example in [seq,[41]+[v for x in seq for v in (x,x,41)], [16]+[41]*19+seq[1:]]:
                check(simulate(example)==[100], 'positive');pos+=1
            check(not simulate(seq,0.40),'ambiguous');neg+=1
            for example in [seq[::-1],seq[:-1],[16]+[41]*20+seq[1:],[41]*30]:
                check(not simulate(example),'negative');neg+=1
            for idx in range(6):
                for sym in range(42):
                    if sym==seq[idx] or (idx==2 and sym in (10,29)): continue
                    check(not simulate(seq[:idx]+[sym]+seq[idx+1:]),'substitution');neg+=1
        print('PASS synthetic sequences',pos,'positive,',neg,'negative; threshold slot 0, record ID',event)
        print('Not a speech test. Host function connected externally, not installed in firmware.')

if __name__=='__main__': main()
