"""Identify the output layer via reversible weight-only experiments on temporary copies."""
from stock23 import *
from model_probe import main as gate
import zlib,struct
W=0x958c+0x11bd0

def variant(exe,w,head):
    b=bytearray(stock.read_bytes());assert len(head)==766;b[W:W+766]=head;struct.pack_into('<I',b,44,zlib.crc32(b[0x958c:]))
    src=exe.parent/'experimental';src.write_bytes(b);out=exe.parent/'experiment.out'
    sp.run([exe,src,out],input=w.tobytes(),cwd=exe.parent,timeout=30,check=True)
    y=np.fromfile(out,'<f4').reshape(len(w),256);assert (y[:,2:].view('<u4')==0xffffffff).all() and np.isfinite(y[:,:2]).all();return y[:,:2]

def swapped(head):
    h=bytearray(head);h[:4]=h[2:4]+h[:2];i=516
    for j in range(4,516,4):
        m=struct.unpack_from('<I',h,j)[0];assert m in (0,64,128,192)
        h[j]=((m&64)<<1)|((m&128)>>1)
        if m==192:h[i:i+2]=h[i:i+2][::-1]
        i+=m.bit_count()
    assert i==len(h)==766
    return bytes(h)

def main():
    gate();h=stock.read_bytes()[W:W+766];print('first half values',np.frombuffer(h,'<f2')[:8]);w=np.vstack([features(say('en-us' if text.isascii() else 'ko',text,155)) for text in ['Hey Even','Hi Even','고래야']]);
    with tempfile.TemporaryDirectory() as t:
        exe=build(Path(t));y=infer(exe,w);assert np.array_equal(y,variant(exe,w,h));print('original',y.shape,y.max(0));print('zero head',np.unique(variant(exe,w,bytes(766)),axis=0)[:4]);
        z=variant(exe,w,swapped(h));assert z.tobytes()==y[:,::-1].tobytes()
        assert swapped(swapped(h))==h
        assert variant(exe,w,swapped(swapped(h))).tobytes()==y.tobytes()
        assert (exe.parent/'experimental').read_bytes()==stock.read_bytes()
        print('PASS exact swap',y.size,'scores and byte-identical restoration')
if __name__=='__main__':main()
