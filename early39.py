"""Host-only probe of the 42 to 64 layer before the residual FIR."""
from projection30 import np,stock,process,capture,features,say,W

K=W+0x2e7c

def unpack42(raw):
    bits=np.unpackbits(np.frombuffer(raw,'u1',512,W+0x2c7c)).astype(bool)
    assert bits.sum()==2613
    active=bits.reshape(2,2,32,32).transpose(0,2,1,3).reshape(64,64)
    assert not active[42:].any()
    a=np.zeros(4096);a[bits]=np.frombuffer(raw,'u1',2613,K).astype(float)-127
    return a.reshape(2,2,32,32).transpose(0,2,1,3).reshape(64,64)[:42],active[:42]

def pack42(m,active):
    assert m.shape==active.shape==(42,64) and not m[~active].any()
    assert np.all(m==np.rint(m)) and m.min()>=-127 and m.max()<=128
    def tile(x):return np.pad(x,((0,22),(0,0))).reshape(2,32,2,32).transpose(0,2,1,3)
    return (tile(m)[tile(active)]+127).astype('u1').tobytes()

def main():
    raw=stock.read_bytes();assert process(raw,process(raw))==raw
    m,active=unpack42(raw);assert pack42(m,active)==raw[K:K+2613]
    scale=float(np.frombuffer(raw,'<f2',1,W-9164+1388*4+2)[0])
    bias=np.frombuffer(raw,'<f2',64,W+0x2bfc).astype(float)
    rng=np.random.default_rng(39)
    pcm=np.concatenate([say('en-us' if t.isascii() else v,t,s) for v,s in [('ko+m3',131),('ko+f3',188)]
                        for t in ('고래야','오래야','거래야','Hey Even','Hi Even')])
    mixed=m.copy();mixed[active]=rng.permutation(m[active])
    for noise in (0,100):
        w=features(pcm+noise*rng.normal(size=len(pcm)))
        for name,a in [('stock',m),('zero',m*0),('mixed',mixed)]:
            r=bytearray(raw);r[K:K+2613]=pack42(a,active)
            x,y=capture(w,r,early=True)
            if name=='stock':reference=x
            assert np.array_equal(x,reference)
            assert np.array_equal(y,capture(w,r,temporal=True)[1][:,:64])
            err=abs(x@a*scale+bias-y)
            print(noise,name,len(w),scale,err.mean(),err.max())
            assert err.mean()<.01 and err.max()<.1
            if name=='zero':assert err.max()==0

if __name__=='__main__':main()
