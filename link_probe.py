"""Offline integration. Flash mapping, cache and live state lifetime unverified."""
from bridge_probe import gate
from window_probe import ROOT, check, place, arrays, adapt, fwpk, evenota, KEY, load
from subprocess import run,check_output
from tempfile import TemporaryDirectory
from pathlib import Path
from struct import unpack_from,pack_into
from hashlib import sha256

TC='/tmp/csky-tc/bin/csky-abiv2-elf-'
BASE=0x10200000
ENTRY=0x2e760
SITE=0x8710

def build(d):
    src=d/'adapter.c'; elf=d/'test.elf'; blob=d/'code'
    src.write_text('''#include "ctc_bridge.c"
__attribute__((section(".text.entry"))) float *entry(unsigned char *buf) {
    Stream *state=(Stream *)0x20026cac;
    float *scores=(float *)0x20026cb8;
    bridge(state,(const float *)(buf+2032),scores);
    return scores;
}
''')
    ld=d/'layout.ld'
    ld.write_text('SECTIONS { . = 0x1022e760; .text : { *(.text.entry) *(.text*) *(.rodata*) } }')
    run([TC+'gcc','-I',ROOT,'-std=c99','-Os','-ffreestanding','-fno-strict-aliasing','-mcpu=ck804ef','-mhard-float','-nostdlib','-T',ld,src,'-o',elf],check=True)
    check(not check_output([TC+'nm','-u',elf]).strip(),'undefined symbol')
    listing=check_output([TC+'objdump','-d',elf],text=True)
    check('1022e760 <entry>:' in listing,'entry address')
    print(listing.split('<entry>:')[1].split('<bridge>:')[0][:850])
    run([TC+'objcopy','-O','binary','-j','.text',elf,blob],check=True)
    return blob.read_bytes()

def main(builder=build):
    gate()
    with TemporaryDirectory() as t: body=builder(Path(t))
    orig=(ROOT/'data/stock.bin').read_bytes()
    before=adapt(place(evenota.extract(orig,KEY),arrays()))
    c=fwpk.Container.parse(before); sec=c.by_type(2); f=bytearray(sec.data)
    check(f[SITE:SITE+4]==bytes.fromhex('00e0a802'),'old BSR')
    check(unpack_from('<I',f,0x88e0)[0]+48==0x20026cac and f[0xf734:0xf748]==bytes(20),'initial state')
    check(ENTRY==0xf804+sum(map(len,arrays())) and ENTRY+len(body)<=0x2f3b0,'overlap')
    f[ENTRY:ENTRY+len(body)]=body
    delta=(ENTRY-SITE)//2
    pack_into('<HH',f,SITE,0xe000|(delta>>16),delta&65535)
    sec.data=bytes(f); after=c.build()
    a,b=[evenota.replace_component(orig,KEY,x) for x in (before,after)]
    sg=next(s for s in evenota.validate(b) if s.name==KEY)
    read=fwpk.Container.parse(evenota.extract(b,KEY)); fw=read.by_type(2).data
    check(all(z.crc_ok() for z in read.sections) and load(fw)==arrays(),'model/CRC')
    check(fw[ENTRY:ENTRY+len(body)]==body,'code bytes')
    with TemporaryDirectory() as t:
        file=Path(t)/'fw'; file.write_bytes(fw)
        call=check_output([TC+'objdump','-D','-b','binary','-m','csky','-EL','--start-address=0x8710','--stop-address=0x8714',file],text=True).strip().splitlines()[-1]
        print(call);check('bsr' in call and '0x2e760' in call,'call target')
    base=sg.payload_offset+sec.offset
    spans=[(base+SITE,4),(base+ENTRY,len(body)),(sg.payload_offset+44,4),(sg.offset+12,4),(evenota.TOC_OFFSET+sg.index*16+12,4)]
    check(len(a)==len(b)==len(orig),'size')
    diff=[i for i,(x,y) in enumerate(zip(a,b)) if x!=y]
    check(all(any(p<=i<p+n for p,n in spans) for i in diff),'unexpected writes')
    print('PASS integrated code bytes',len(body),'incremental differences',len(diff),'outside=0')
    path=ROOT/('LAB_ONLY_'+sha256(after).hexdigest()[:12]+'.fwpk.test')
    if not path.exists():
        with path.open('xb') as out: out.write(after)
    check(path.read_bytes()==after,'saved file');print(path)

if __name__=='__main__': main()
