"""Ablate the 64->128 projection in a temporary host-only copy."""
from head24 import stock, np, W, build, infer, Path, say, features, tempfile, sp, zlib, struct
from g2lab.portable import process


def main():
    raw=stock.read_bytes();assert process(raw,process(raw))==raw
    n=sum(b.bit_count() for b in raw[W+0x3fe:W+0x7fe]);assert n==7805
    start=W+0x7fe;end=start+n
    windows=np.vstack([features(say('ko' if not s.isascii() else 'en-us',s,155)) for s in ('Hey Even','고래야','Hi Even')])
    with tempfile.TemporaryDirectory() as t:
        exe=build(Path(t));baseline=infer(exe,windows);src=Path(t)/'copy';out=Path(t)/'pred'
        def run(coeff):
            b=bytearray(raw);b[start:end]=coeff;struct.pack_into('<I',b,44,zlib.crc32(b[0x958c:]))
            assert b[48:start]==raw[48:start] and b[end:]==raw[end:]
            src.write_bytes(b);sp.run([exe,src,out],input=windows.tobytes(),cwd=t,timeout=30,check=True)
            y=np.fromfile(out,'<f4').reshape(len(windows),256)
            assert (y[:,2:].view('<u4')==0xffffffff).all() and np.isfinite(y[:,:2]).all()
            return y[:,:2]
        for value in (127,128):
            y=run(bytes([value])*n);print(value,'unique rows',len(np.unique(y,axis=0)),'range',np.ptp(y,axis=0))
        assert np.array_equal(baseline,run(raw[start:end])) and src.read_bytes()==raw
        print('exact restoration',baseline.size)
if __name__=='__main__':main()
