"""Host-only instrumentation. No trace commands in generated candidates."""
from basis25 import basis, stock, build, features, say, Path, np, tempfile, sp, infer, mask, h, bias
from concurrent.futures import ThreadPoolExecutor
from g2lab.portable import process


def trace(w, *, image=None):
    with tempfile.TemporaryDirectory() as t:
        e=build(Path(t));b=bytearray(stock.read_bytes() if image is None else image)
        a=np.frombuffer(b,'<u4',2291,0x958c+0xf804)
        for j,off in [(1612,0),(1623,128)]:
            a[j:j+11]=a[1640:1651];a[j+1]=0x10001bd4+off;a[j+4]=0x40001d00+off
            a[j+7:j+9]=0x800080
        p=Path(t)/'instrumented';p.write_bytes(b);o=Path(t)/'out'
        sp.run([e,p,o],input=w.tobytes(),check=True,timeout=240,cwd=t)
        data=np.fromfile(o,'<f4').reshape(len(w),256)
        assert (data[:,64:].view('<u4')==0xffffffff).all()
        z=data[:,:64].copy().view('<f2').astype(float);assert np.isfinite(z).all()
        return z*.00124636


def verify():
    raw=stock.read_bytes();assert process(raw,process(raw))==raw
    w=np.vstack([features(say('ko' if not s.isascii() else 'en-us',s,155)) for s in ('고래야','Hey Even','Hi Even')]);x=trace(w)
    with tempfile.TemporaryDirectory() as t:
        e=build(Path(t));y=infer(e,w);ref=basis(e,w)
    q=np.zeros((128,2));q[mask]=np.frombuffer(h[516:],'u1').astype(float)-127
    pred=1/(1+np.exp(-x@q-bias));print('trace',abs(x-ref).max(),np.corrcoef(x.ravel(),ref.ravel())[0,1],abs(pred-y).max(),flush=True)
    # Compare in probability space: inverse sigmoid amplifies rounded high scores.
    sigmoid=lambda z:1/(1+np.exp(-128*z))
    assert abs(sigmoid(x)-sigmoid(ref)).max()<.001 and abs(pred-y).max()<.002


def generate(short=False):
    rng=np.random.default_rng(2727);batch=[]
    for voice in ('ko','ko+m1','ko+f1','ko+m2','ko+f2','ko+f4'):
        for noise in (0,100):
            clips=[];labels=[];i=0
            for rate in (120,150,180,195):
                for text in rng.permutation(['고래야']*4+['그래야','오래야','거래야','고래','고래가','노래야','Hey Even','Hi Even','안녕하세요','오늘은 뭐 해']):
                    v='en-us' if text.isascii() else voice
                    x=say(v,str(text),int(rate+rng.integers(-5,6)))
                    if short:
                        active=np.flatnonzero(abs(x)>100);x=x[active[0]:active[-1]+1]
                        x=np.pad(x,(0,3200+(-len(x))%640))
                    clips.append(x);labels.append((i//640,(i+len(x))//640,text=='고래야'));i+=len(x)
            pcm=np.concatenate(clips);pcm+=rng.normal(size=i)*noise
            batch.append((features(pcm),labels))
    with ThreadPoolExecutor(12) as pool:
        for j,x in enumerate(pool.map(trace,[b[0] for b in batch])):
            np.savez('/tmp/g2stream27_%d.npz'%(j+12*short),x=x,labels=batch[j][1]);print(j,len(x),flush=True)
if __name__=='__main__':verify();generate()
