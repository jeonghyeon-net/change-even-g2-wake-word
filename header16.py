"""Interpret descriptor formatting only. Channel prefix supplied by test, not a wire capture."""
from notify15 import instructions,dispatch,stock,trial,tp
import struct,zlib

def extract(path):
    prev=tp.image;tp.image=path
    try:code=dict(tp.decode(0x83f6,0x8436))
    finally:tp.image=prev
    raw=path.read_bytes()[0x958c:]
    return code,struct.unpack_from('<256I',raw,0xb908),raw[0x97f4:0x98b4]

def format_header(bundle,msg,seq,prefix):
    code,table,_=bundle;cmd,flag,data=msg
    buf=bytearray(128);r={'r4':0,'r5':64};pc=tp.base+0x83f6
    struct.pack_into('<HBB',buf,4,cmd,0,flag);struct.pack_into('<I',buf,24,len(data));struct.pack_into('<I',buf,64,prefix);buf[84]=seq
    while pc!=tp.base+0x8436:
        nxt,op,args=code[pc];d,*a=args
        if op.startswith(('ld.','st.')):
            i=r[a[0]]+int(a[1],0);size={'b':1,'h':2,'w':4}[op[-1]]
            if op.startswith('ld'):r[d]=int.from_bytes(buf[i:i+size],'little')
            else:buf[i:i+size]=r[d].to_bytes(4,'little')[:size]
        elif op=='cmpnei':cond=r[d]!=int(a[0])
        elif op=='mvc':r[d]=int(cond)
        elif op=='lsli':r[d]=r[a[0]]<<int(a[1])
        elif op=='lsri':r[d]=r[a[0]]>>int(a[1])
        elif op=='addu':r[d]+=r[a[0]]
        elif op=='addi':r[d]=r[a[0]]+int(a[1])
        elif op=='and':r[d]&=r[a[0]]
        elif op=='mov':r[d]=r[a[0]]
        elif op=='movi':r[d]=int(a[0])
        elif op=='bnez':
            if r[d]:nxt=int(a[0],0)
        elif op=='bf':
            if not cond:nxt=int(d,0)
        elif op=='bsr':
            assert int(d,0)==tp.base+0x98a8 and (r['r0'],r['r1'],r['r2'])==(0,0,10)
            crc=0xffffffff
            for b in buf[:10]:crc=table[(crc^b)&255]^(crc>>8)
            r['r0']=crc^0xffffffff
        else:raise ValueError(op)
        pc=nxt
    return bytes(buf[:14]),buf[84],data

if __name__=='__main__':
    a,b=map(extract,(stock,trial));assert a==b
    ca,cb=map(instructions,(stock,trial));count=0
    for value in (100,101):
        ma,mb=dispatch(ca,value),dispatch(cb,value)
        for seq in range(256):
            for prefix in (0,0x12345678,0xffffffff):
                first=struct.pack('<IHBBH',prefix,0x30c,seq,1,6)
                expected=(first+struct.pack('<I',zlib.crc32(first)),(seq+1)%256,bytes([value,0]))
                assert format_header(a,ma,seq,prefix)==format_header(b,mb,seq,prefix)==expected
                count+=1
    print('PASS',count,'descriptor header, CRC, sequence and referenced payload comparisons; channel prefix simulated')
