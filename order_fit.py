"""Tiny causal RNN. Evaluation is by utterance, not per frame."""
from order_data import CACHE, np, hashlib

def dataset():
    out=[[],[],[]]
    with np.load('/tmp/g2posterior_round7.npz') as z:
        for key in z.files:
            if '_' not in key: continue
            text,s=key.split('_');out[int(int(s)%20==0)].append((key,text,z[key]))
    for p in sorted(CACHE.glob('*.npy')):
        voice,text,s=p.stem.split('_');out[2 if voice.endswith('3') else 0].append((p.stem,text,np.load(p)))
    assert list(map(len,out))==[392,105,126]
    return out

def batch(rows):
    n=len(rows); x=np.zeros((max(len(y) for _,_,y in rows),n,42)); valid=np.zeros(x.shape[:2],bool)
    for j,(_,_,y) in enumerate(rows):
        x[:len(y),j]=y;valid[:len(y),j]=True
    return x,valid,np.array([t=='고래야' for _,t,_ in rows],float)

def forward(x,valid,params):
    w,r,b,v,d=params
    h=np.zeros((*x.shape[:2],len(b)));z=x@w+b
    for i in range(len(x)):h[i]=np.tanh(z[i]+h[i-1]@r)
    scores=h@v+d;scores[~valid]=-100
    return h,scores

def train(rows):
    x,mask,y=batch(rows);rng=np.random.default_rng(92);m=5
    params=[rng.normal(0,.23,(42,m)),np.eye(m)*.70+rng.normal(0,.12,(m,m)),np.zeros(m),rng.normal(0,.5,m),np.zeros(1)]
    a=[0]*5;q=[0]*5
    active=(x[:,:,41]<.85)&mask
    end=(np.arange(len(x))[:,None]*active).max(axis=0)
    label=(np.abs(np.arange(len(x))[:,None]-end)<=1)*y
    for it in range(1,601):
        h,s=forward(x,mask,params)
        g=(1/(1+np.exp(-s))-label)*np.where(label,95,1)*mask/(len(y)*len(x))
        if it>180:
            i=s.argmax(axis=0); j=np.arange(len(y))
            g[i,j]+=(1-y)/(1+np.exp(-s[i,j]))*2/len(y)
        dh=np.zeros_like(h);future=0
        for i in range(len(h)-1,-1,-1):
            dh[i]=(g[i,:,None]*params[3]+future)*(1-h[i]**2);future=dh[i]@params[1].T
        grads=[x.reshape(-1,42).T@dh.reshape(-1,m),h[:-1].reshape(-1,m).T@dh[1:].reshape(-1,m),dh.sum(axis=(0,1)),h.reshape(-1,m).T@g.ravel(),g.sum()]
        for j,grad in enumerate(grads):
            a[j]=.9*a[j]+.1*grad;q[j]=.999*q[j]+.001*grad**2
            params[j]-=.025*(a[j]/(1-.9**it))/(np.sqrt(q[j]/(1-.999**it))+1e-8)
    return params

def report(rows,p):
    x,mask,y=batch(rows);h,s=forward(x,mask,p); calls=s.max(axis=0)>0
    for txt in ('positive','negative','prefix'):
        k=np.array([('prefix' if t=='고래야말로' else 'positive' if t=='고래야' else 'negative')==txt for _,t,_ in rows]);print(txt,int(sum(calls[k])),'/',int(sum(k)),end=' ')
    print('errors',[name for (name,t,_),ok in zip(rows,calls==y) if not ok and t!='고래야말로'][:20])
if __name__=='__main__':
    sets=dataset(); p=train(sets[0]);data=np.concatenate([v.ravel() for v in p]).astype('<f4').tobytes();print(hashlib.sha256(data).hexdigest(),len(data))
    for rows in sets:report(rows,p)
    np.savez(CACHE/'trial8.npz',*p)
