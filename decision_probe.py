"""Offline differential probe. No device, model inference or flash operation.
Interpret only fw+8780..87e0, with synthetic model outputs, mocked strategy
calls (no bionic side effects, zero threshold adjustment). Stop before debounce.
"""
from pathlib import Path
import hashlib, struct, zlib, subprocess, tempfile, re

ROOT = Path(__file__).parent
FW = 0x958c
TABLE = FW + 0xf704

def variant(stock, control=False):
    image = bytearray(stock)
    for i, (name, consonant) in enumerate([(b'go-reh-ya',29),(b'go-deh-ya',10)]):
        p = TABLE + i*88
        if control:
            struct.pack_into('<I',image,p+76,850)
        else:
            struct.pack_into('<40s16hI',image,p,name,16,26,consonant,12,38,2,*([0]*10),6)
    struct.pack_into('<I',image,44,zlib.crc32(image[FW:]))
    return bytes(image)

def instructions(image):
    with tempfile.NamedTemporaryFile() as f:
        f.write(image[FW:]); f.flush()
        listing = subprocess.check_output(['/tmp/csky-tc/bin/csky-abiv2-elf-objdump','-D','-b','binary','-m','csky','-EL','--start-address=0x8780','--stop-address=0x87e2',f.name],text=True)
    for line in listing.splitlines():
        m = re.match(r'\s*([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s+(.*)',line)
        if m:
            args = re.findall(r'fr\d+|r\d+|0x[\da-f]+|\d+',m[3].split('//')[0])
            yield int(m[1],16),m[2],args

def f32(x): return struct.unpack('<f',struct.pack('<f',x))[0]

def run(image, code, idx, scores, *, continuation=None, adjustment=0.):
    state, stack, out = 0x80000,0x90000,0xa0000
    r = dict(r1=TABLE+88*idx,r4=state,r6=0,r10=out,r11=idx,r14=stack,r16=idx*88,fr10=1000.)
    mem = {state+92:TABLE,out:f32(scores[0]),out+4:f32(scores[1])}
    reads=[]
    def load(addr):
        if addr in mem: return mem[addr]
        reads.append(addr-TABLE-idx*88)
        return struct.unpack_from('<I',image,addr)[0]
    for pc,op,args in code:
        d,*a=args
        if op=='fldrs': r[d]=load(r[a[0]]+(r[a[1]]<<int(a[2])))
        elif op in ('ld.w','flds'): r[d]=load(r[a[0]]+int(a[1],0))
        elif op in ('st.w','fsts'): mem[r[a[0]]+int(a[1],0)]=r[d]
        elif op=='fmuls': r[d]=f32(r[a[0]]*r[a[1]])
        elif op=='fadds': r[d]=f32(r[a[0]]+r[a[1]])
        elif op=='fstosi.rz': r[d]=int(r[a[0]])
        elif op=='fsitos': r[d]=f32(r[a[0]])
        elif op in ('mov','fmovs','fmtvrl'): r[d]=r[a[0]]
        elif op=='movi': r[d]=int(a[0],0)
        elif op=='addu': r[d]=r[a[0]]+r[a[1]]
        elif op=='lsli': r[d]=r[a[0]]<<int(a[1])
        elif op=='bsr' and d=='0x8b78': pass
        elif op=='bsr' and d=='0x8b58': r['fr0']=f32(adjustment)
        elif op=='bez': assert r[d]!=0 # both stock records major=1
        elif op=='cmplt': flag=r[d]<r[a[0]]
        elif op=='bf' and pc==0x87e0:
            if continuation is not None: return continuation(flag,r,mem,load)
            return flag,tuple(reads)
        else: raise RuntimeError((pc,op,args))
    raise RuntimeError('missing branch')

def main():
    stock=(ROOT/'data/codec.bin').read_bytes()
    assert hashlib.sha256(stock).hexdigest()=='b06dfef7faa2f1e52d2aacd07958d4b96ffc36dca5077ac9149e48f19fc9c4d0'
    images=[stock,variant(stock),variant(stock,True)]
    codes=[list(instructions(b)) for b in images]
    assert codes[0]==codes[1]==codes[2]
    for b in images:
        assert zlib.crc32(b[FW:])==struct.unpack_from('<I',b,44)[0]
    diff={i for i,(x,y) in enumerate(zip(stock,images[1])) if x!=y}
    assert diff <= set(range(44,48)) | {TABLE+j*88+k for j in range(2) for k in range(76)}
    counts=[0,0]; controls=[0,0]
    for idx in range(2):
        for n in range(1001):
            scores=[0.,0.]; scores[idx]=n/1000
            (s,reads),(p,_),(c,_)=[run(b,code,idx,scores) for b,code in zip(images,codes)]
            assert set(reads)=={76,84} and s==p
            assert s==(int(f32(f32(n/1000)*1000))>(567,460)[idx])
            counts[idx]+=s; controls[idx]+=s!=c
    assert min(controls)>0
    print('changed bytes',len(diff),'instructions',len(codes[0]),'record reads',reads)
    print('2002 cases, label-only differences 0; threshold-control differences',controls,'stock passing',counts)

if __name__=='__main__': main()
