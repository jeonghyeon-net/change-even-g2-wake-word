"""Host-only capture before bias; never save diagnostic commands as firmware."""
from stream27 import stock, process, np, tempfile, Path, build, sp, features, say, trace
from head24 import W


def capture(w,raw,temporal=False,early=False):
    with tempfile.TemporaryDirectory() as t:
        e=build(Path(t));b=bytearray(raw)
        a=np.frombuffer(b,'<u4',2291,0x958c+0xf804)
        sources=(0x1580,0x1b54,0x1ad4,0x1580) if temporal else (0x1580,0x1bd4,0x1c54,0x1580)
        indices=(1567,1578,1612,1623)
        if early:
            assert not temporal
            assert a[1537]==a[1546]==0x10001500
            a[1537]=a[1546]=0x10001bd4
            sources=(0x1500,0x1b54,0x1b54,0x1b54)
        for off,(j,src) in enumerate(zip(indices,sources)):
            off*=128
            a[j:j+11]=a[1640:1651];a[j+1]=0x10000000+src;a[j+4]=0x40001d00+off
            a[j+7:j+9]=0x800080
        p=Path(t)/'instrumented';p.write_bytes(b);o=Path(t)/'out'
        sp.run([e,p,o],input=w.tobytes(),check=True,timeout=240,cwd=t)
        data=np.fromfile(o,'<f4').reshape(len(w),256)
        assert (data[:,128:].view('<u4')==0xffffffff).all()
        z=data[:,:128].copy().view('<f2').astype(float);assert np.isfinite(z).all()
        assert np.array_equal(z[:,128:192] if early else z[:,:64],z[:,192:])
        if early:
            assert np.array_equal(z[:,64:128],z[:,128:192])
            return z[:,:42],z[:,64:128]
        return z[:,:64],z[:,64:192]


def unpack(raw):
    bits=np.unpackbits(np.frombuffer(raw,'u1',1024,W+0x3fe)).astype(bool)
    assert bits.sum()==7805
    q=np.frombuffer(raw,'u1',7805,W+0x7fe).astype(float)-128
    a=np.zeros(8192);a[bits]=q
    def untile(v):return v.reshape(2,4,32,32).transpose(0,2,1,3).reshape(64,128)
    return untile(a),untile(bits)


def pack(m,active):
    assert m.shape==active.shape==(64,128) and not m[~active].any()
    assert np.all(m==np.rint(m)) and m.min()>=-128 and m.max()<=127
    def tile(v):return v.reshape(2,32,4,32).transpose(0,2,1,3).ravel()
    return (tile(m)[tile(active)]+128).astype('u1').tobytes()


def main():
    from stream27 import mask, bias, h, infer
    from event12 import Probe
    raw=stock.read_bytes();assert process(raw,process(raw))==raw
    m,active=unpack(raw);assert pack(m,active)==raw[W+2046:W+2046+7805]
    w=np.vstack([features(say('ko' if not s.isascii() else 'en-us',s,r)) for r in (155,125,185) for s in ('고래야','Hey Even','Hi Even','오래야')]);x,y=capture(w,raw)
    z=trace(w)/.00124636;b=np.frombuffer(raw,'<f2',128,W+766).astype(float)
    p=x@m*.00101684;v=p+b;hidden=np.where(v>=0,1.0507*v,1.7581*np.expm1(v))
    q=np.zeros((128,2));q[mask]=np.frombuffer(h[516:],'u1').astype(float)-127
    pred=1/(1+np.exp(-hidden@q*.00124636-bias))
    with tempfile.TemporaryDirectory() as t:ref=infer(build(Path(t)),w)
    def events(rows):
        probe=Probe(stock);return [(i,e[1]) for i,row in enumerate(rows) for e in probe.step(row)]
    print('mean projection / activation errors',abs(p-y).mean(),abs(hidden-z).mean())
    print('scores',ref.size,'max error',abs(pred-ref).max(),'events',events(ref),events(pred))
    assert abs(p-y).mean()<.01 and abs(hidden-z).mean()<.01 and abs(pred-ref).max()<.02
    assert events(pred)==events(ref) and events(ref)
if __name__=='__main__':main()
