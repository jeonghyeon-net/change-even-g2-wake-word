from head24 import *
h=stock.read_bytes()[W:W+766]
mask=(np.frombuffer(h[4:516],'<u4')[:,None]&[128,64])!=0
bias=np.frombuffer(h[:4],'<f2').astype(float)
def tap(exe,w):
    r=infer(exe,w);assert r.shape==(len(w),66)
    x=r[:,2:].copy().view('<f2').astype(float);assert np.isfinite(x).all();return x,r[:,:2]
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as t:
        w=np.vstack([features(say('en-us' if text.isascii() else 'ko',text,rate)) for rate in (125,155,185) for text in ('Hi Even','Hey Even','고래야','오래야')]);x,y=tap(build(Path(t),True),w);assert np.array_equal(y,infer(build(Path(t)),w))
        print('unchanged outputs',y.size,'hidden',x.shape)
        for order in [mask,mask[:,::-1]]:
            a=np.zeros((128,2));a[order]=np.frombuffer(h[516:],'i1');p=x@a
            for i in range(2):
                keep=(y[:,i]>0.0001)&(y[:,i]<.999);z=y[keep,i];l=np.log(z/(1-z))-bias[i];v=p[keep,i];print(i,len(v),np.corrcoef(v,l)[0,1],v@l/(v@v))
