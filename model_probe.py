"""Host-only model placement experiment. Not a functional codec or flash image.
No NPU execution. Stock MAX decoder cannot consume these CTC outputs.
"""
from pathlib import Path
from hashlib import sha256
from struct import unpack_from, pack_into
from tempfile import TemporaryDirectory
from subprocess import run
import re
from g2lab import evenota, fwpk

ROOT = Path(__file__).resolve().parent
KEY = 'firmware/codec.bin'
START, END = 0xf804, 0x2f3b0
HEADER = Path('/tmp/lvp_kws/lvp/vui/kws/models/alexa/v0.1.4/model.h')

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def arrays():
    source = HEADER.read_text()
    result = []
    for key, size in [('cmd',3944),('weight',122868)]:
        match = re.search(r'kws_'+key+r'_content\[(\d+)\][^;]*?=\s*\{([^}]*)\}',source)
        data = bytes(int(x.strip(),0) for x in match[2].split(',') if x.strip())
        check(len(data)==int(match[1])==size,'array length')
        result.append(data)
    return tuple(result)

def load(f):
    # Limited semantics of stock movi / bseti size getters and two aligned reads.
    check(f[0x8bf4:0x8bf6]==f[0x8bfc:0x8bfe]==bytes.fromhex('00ea'),'movi r0')
    check(f[0x8c00:0x8c02]==bytes.fromhex('b038'),'bseti 16')
    a=unpack_from('<H',f,0x8bf6)[0]
    b=unpack_from('<H',f,0x8bfe)[0] | 65536
    off=unpack_from('<I',f,0x6d84)[0]
    check(off==START and a%4==b%4==0 and off+a+b<=END,'loader range')
    check(f[END:END+4]==b'BINH','second header')
    return f[off:off+a], f[off+a:off+a+b]

def place(codec,pair):
    container=fwpk.Container.parse(codec)
    sec=container.by_type(2)
    f=bytearray(sec.data)
    a,b=map(len,pair)
    check(0<a<65536<=b<131072 and a+b<=END-START,'model size')
    pack_into('<H',f,0x8bf6,a)
    pack_into('<H',f,0x8bfe,b-65536)
    f[START:START+a+b]=b''.join(pair)
    check(load(f)==pair,'loader readback')
    sec.data=bytes(f)
    return container.build()

def main():
    stock=(ROOT/'data/stock.bin').read_bytes()
    check(sha256(stock).hexdigest()=='187ccf2bcc5c17a212106e8a376745511e8289c4232b634a7ea94b9bf25a0979','stock identity')
    seg=next(s for s in evenota.validate(stock) if s.name==KEY)
    codec=evenota.extract(stock,KEY)
    check(codec==(ROOT/'data/codec.bin').read_bytes(),'codec identity')
    section=fwpk.Container.parse(codec).by_type(2)
    original=load(section.data)
    check(tuple(map(len,original))==(9164,120800),'old lengths')
    same=place(codec,original)
    rebuilt=evenota.replace_component(stock,KEY,same)
    with TemporaryDirectory() as td:
        for name,data in [('codec.bin',same),('stock.bin',rebuilt)]:
            path=Path(td)/name
            path.write_bytes(data)
            run(['cmp',ROOT/'data'/name,path],check=True)
            print('PASS unchanged model reinsert',name,len(data),sha256(data).hexdigest(),flush=True)
    # No replacement before passing both byte gates.
    pair=arrays()
    candidate=place(codec,pair)
    ota=evenota.replace_component(stock,KEY,candidate)
    evenota.validate(ota)
    parsed=fwpk.Container.parse(evenota.extract(ota,KEY))
    check(all(s.crc_ok() for s in parsed.sections),'section CRC')
    check(load(parsed.by_type(2).data)==pair,'final model readback')
    base=seg.payload_offset+section.offset
    ranges={'toc':(evenota.TOC_OFFSET+seg.index*16+12,4),'sub':(seg.offset+12,4),
            'fwpk':(seg.payload_offset+44,4),'cmd_size':(base+0x8bf6,2),
            'weight_size':(base+0x8bfe,2),'model':(base+START,sum(map(len,pair)))}
    check(len(ota)==len(stock),'length')
    counts={k:0 for k in ranges}
    for i,(x,y) in enumerate(zip(stock,ota)):
        if x==y: continue
        for key,(start,n) in ranges.items():
            if start<=i<start+n:
                counts[key]+=1
                break
        else: raise ValueError(f'unexpected difference at {i:#x}')
    print('PASS complete OTA diff',counts,'outside=0, unused tail unchanged',END-START-sum(map(len,pair)))
    print('LAB ONLY; not runnable: 11 vs 13 frames, output +2032 vs +8464, 42-way CTC vs MAX')
    print('In-memory experiment only; no flashable output written')

if __name__=='__main__': main()
