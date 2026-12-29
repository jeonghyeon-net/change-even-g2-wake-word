"""Offline v0.1.4 I/O layout probe. No live codec, DMA, NPU or decoder.
Run model_probe's stock gate before any candidate is constructed.
"""
from model_probe import ROOT, check, main as gate, place, arrays, load, fwpk, evenota, KEY
from struct import unpack_from, pack_into
from random import Random

# fw offsets: frame window, memcpy size /8, cache size /8, state offset -1,
# feature elements /4, probability offset. Each opcode is pinned before patching.
PATCH = [(0xeb90,'0d35','0b35'),(0xebb6,'8232','6e32'),(0xebc2,'8231','6e31'),
         (0x8c6c,'00e40f04','00e46f03'),(0x8c74,'8230','6e30'),(0x8c60,'03ea1021','03eaf007')]

def adapt(raw):
    container=fwpk.Container.parse(raw)
    sec=container.by_type(2)
    f=bytearray(sec.data)
    for off,before,after in PATCH:
        old,new=bytes.fromhex(before),bytes.fromhex(after)
        check(f[off:off+len(old)]==old and len(old)==len(new),'opcode mismatch')
        f[off:off+len(old)]=new
    sec.data=bytes(f)
    return container.build()

def layout(f):
    # decode stock immediate fields, check the shifts used in memory operations
    for off,op in [(0xebb8,'4342'),(0xebc6,'2341'),(0x8c76,'0240'),(0xeb8c,'09ea5000')]:
        check(f[off:off+len(op)//2]==bytes.fromhex(op),'unexpected scale')
    window=f[0xeb90]
    size=f[0xebb6]<<3
    state=unpack_from('<H',f,0x8c6e)[0]+1
    prob=unpack_from('<H',f,0x8c62)[0]
    check(size==window*80==f[0xebc2]<<3==f[0x8c74]*8==state,'overlap or gap')
    return window,state,prob

def exercise(f):
    win,state,out=layout(f)
    check((win,state,out)==(11,880,2032) and out-state==3*3*64*2,'CTC layout')
    rng=Random(17)
    for stride in range(1,win+1):
        hist=bytearray(1040)
        ref=bytes(880)
        buffers=[bytearray(8472) for _ in range(2)]
        prev=bytes(1152)
        for t in range(100):
            frames=rng.randbytes(stride*80)
            ref=(ref+frames)[-880:]
            count=(win-stride)*80
            hist[:count]=hist[stride*80:state]
            hist[count:state]=frames
            cur,nxt=buffers[t%2],buffers[1-t%2]
            cur[:state]=hist[:state]
            check(cur[:state]==ref and cur[state:out]==prev,'window/state corruption')
            # mock next NPU output with canaries, not inference
            prev=rng.randbytes(out-state)
            nxt[state:out]=prev
            pack_into('<42f',nxt,out,*range(42))
            check(nxt[2200:]==bytes(6272) and hist[state:]==bytes(160),'overrun')
    print('PASS 1100 synthetic window transitions, strides 1..11, including SDK stride 4')

def main():
    gate()
    ota=(ROOT/'data/stock.bin').read_bytes()
    src=evenota.extract(ota,KEY)
    check(layout(fwpk.Container.parse(src).by_type(2).data)==(13,1040,8464),'stock layout')
    model=place(src,arrays())
    trial=adapt(model)
    a,b=[evenota.replace_component(ota,KEY,z) for z in (model,trial)]
    seg=next(s for s in evenota.validate(b) if s.name==KEY)
    c=fwpk.Container.parse(evenota.extract(b,KEY))
    check(all(x.crc_ok() for x in c.sections),'CRC')
    sec=c.by_type(2)
    check(load(sec.data)==arrays(),'model changed')
    expected={seg.payload_offset+sec.offset+off+j for off,x,y in PATCH for j,(s,t) in enumerate(zip(bytes.fromhex(x),bytes.fromhex(y))) if s!=t}
    checks={p+i for p in (seg.payload_offset+44,seg.offset+12,evenota.TOC_OFFSET+16*seg.index+12) for i in range(4)}
    diff={i for i,(x,y) in enumerate(zip(a,b)) if x!=y}
    check(len(a)==len(b) and diff-checks==expected,'unexpected edits')
    print('PASS incremental diff:',len(expected),'instruction bytes,',len(diff&checks),'checksum bytes')
    exercise(sec.data)
    bad=bytearray(sec.data); bad[0xebb6]=130
    try: layout(bad)
    except ValueError: print('PASS stale 1040-byte copy rejected')
    else: raise ValueError('negative control passed')

if __name__=='__main__': main()
