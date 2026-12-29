from tap25 import *

def basis(exe,w):
    values=[]
    for j in range(0,128,2):
        a=bytearray(766);a[4+4*j]=128;a[8+4*j]=64;a[516:518]=b'\xff\xff'
        y=variant(exe,w,a).astype(float);assert ((y>0)&(y<1)).all();values.append(np.log(y/(1-y))/128)
    return np.hstack(values)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        exe=build(Path(d));w=np.vstack([features(say('en-us' if s.isascii() else 'ko',s,155)) for s in ('Hey Even','Hi Even','고래야')]);y=infer(exe,w);x=basis(exe,w);print('basis',x.shape,x.min(),x.max())
        for order in [mask,mask[:,::-1]]:
            a=np.zeros((128,2));a[order]=np.frombuffer(h[516:],'u1').astype(float)-127;p=x@a+bias;pred=1/(1+np.exp(-p));print('error',abs(pred-y).max(),abs(pred-y).mean(),'peaks',pred.max(0))
