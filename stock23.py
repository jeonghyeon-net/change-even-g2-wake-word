"""Probe original GX model, never write a firmware image."""
from audio_probe import np,say,windows,Path,tempfile,sp
import hashlib
root=Path(__file__).resolve().parent
stock=root/'data/codec.bin'
def build(d,tap=False,*,model_offset=None):
    assert hashlib.sha256(stock.read_bytes()).hexdigest()=='b06dfef7faa2f1e52d2aacd07958d4b96ffc36dca5077ac9149e48f19fc9c4d0'
    src=(root/'grus_run.c').read_text().replace('3944','9164').replace('122868','120800').replace('9056','13056').replace('[440]','[520]').replace('[576]','[3712]').replace('prob[42]','prob[256]')
    src=src[:src.index('  double sum')] + src[src.index('  if(!fwrite'):]
    if model_offset is not None:
        assert type(model_offset) is int and 0<=model_offset<2**31
        assert src.count('0x958c+0xf804')==1
        src=src.replace('0x958c+0xf804',str(model_offset))
    if tap:src=src.replace('  if(!fwrite','  memcpy(out.prob+2,scratch+0x1bd4,256);\n  if(!fwrite')
    name='tap' if tap else 'stock'
    path=d/(name+'.c');path.write_text(src);grus=Path('/tmp/g2gxhost/grus');exe=d/name
    sp.run(['gcc','-no-pie',path,'-I',grus/'include','-L',grus/'lib','-ldriver','-lcmodel','-lm','-lpthread','-lstdc++','-o',exe],check=True);return exe

def features(x):
    return windows(x,width=13)

def legacy_features(x):
    w=windows(x);f=np.vstack([w[:,:4].reshape(-1,40),w[-1,4:]])
    return np.stack([f[j:j+13] for j in range(0,len(f)-12,4)])
def infer(exe,w):
    dest=exe.parent/'out';sp.run([exe,stock,dest],input=w.tobytes(),cwd=exe.parent,timeout=20,check=True)
    y=np.fromfile(dest,'<f4').reshape(len(w),256);used=np.flatnonzero((y.view('<u4')!=0xffffffff).any(0));assert len(used)>0 and np.array_equal(used,np.arange(len(used)));return y[:,:len(used)]
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as t:
        exe=build(Path(t))
        for text in ('','Hey Even','Hi Even','고래야'):
            w=features(say('ko' if text=='고래야' else 'en-us',text,155) if text else np.zeros(24000));y=infer(exe,w);assert np.isfinite(y).all();print(text,y.shape,'first',y[0,:10],'max',y.max(0)[:10],'sum',y.sum(1).min(),y.sum(1).max());assert np.array_equal(y,infer(exe,w))
