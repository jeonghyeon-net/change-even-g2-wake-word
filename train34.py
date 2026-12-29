"""Train stock residual FIR and both sparse layers; no runtime additions."""
from train31 import (stock,process,np,W,unpack,pack,mask,forward,ThreadPoolExecutor,
                     Path,hashlib,json,struct,zlib,Container,evaluate)
T=W+0x267c


def data(indices,prefix='/tmp/g2time34_'):
    pos=[];neg=[]
    for i in indices:
        with np.load(prefix+str(i)+'.npz') as d:
            v=d['v'].astype('f')
            hist=np.lib.stride_tricks.sliding_window_view(np.pad(v,((10,0),(0,0))),11,axis=0).transpose(0,2,1)
            pos.append(hist[d['pos']]);neg.append(hist[d['neg']])
    return np.concatenate(pos),np.concatenate(neg)


def filt(x,taps):
    return x[:,-1]+np.einsum('ntc,tc->nc',x,taps)


def train(seed,training,validation,warm=None):
    raw=stock.read_bytes();base,active=unpack(raw);rng=np.random.default_rng(seed)
    m=base.astype('f');b=np.frombuffer(raw,'<f2',128,W+766).astype('f')
    q=rng.normal(0,12,128).astype('f')*mask[:,0]
    taps=np.frombuffer(raw,'<f2',704,T).astype('f').reshape(11,64)
    pos,neg=training;val,other=validation
    if warm is not None:
        m=unpack(warm)[0].astype('f')
        head=np.zeros((128,2),'f');head[mask]=np.frombuffer(warm,'u1',250,W+516).astype('f')-127
        q=head[:,0].copy();taps=np.frombuffer(warm,'<f2',704,T).astype('f').reshape(11,64)
    dim=pos.shape[-1];early=dim==43
    if early:
        from early39 import unpack42
        e,enabled=unpack42(raw if warm is None else warm);e=e.astype('f')
        bias=np.frombuffer(raw,'<f2',64,W+0x2bfc).astype('f')
        scale=.0016279220581054688
    def project(h):
        if not early:return h
        return (h.reshape(-1,43)@matrix).reshape(-1,11,64)
    best=None;mom=[0]*4;var=[0]*4
    for step in range(1,501):
        M=np.rint(m);Q=np.rint(q);F=taps.astype('<f2').astype('f')
        if early:
            E=np.rint(e);matrix=np.vstack([E*scale,bias])
        if warm is not None and step%10==1:
            rank=forward(filt(project(neg),F),M,b,Q)[0]
            hard=np.argpartition(rank,-256)[-256:]
            pool=np.setdiff1d(np.arange(len(neg)),hard)
        sample=rng.choice(len(neg),1024,replace=False) if warm is None else np.r_[hard,rng.choice(pool,768,replace=False)]
        inputs=np.concatenate([pos.reshape(-1,11,dim),neg[sample]])
        hist=project(inputs)
        x=filt(hist,F);s,z=forward(x,M,b,Q)
        peak=s[:-1024].reshape(-1,6).argmax(1) if step>50 or warm is not None else np.full(len(pos),seed%6)
        peak+=6*np.arange(len(pos));idx=np.r_[peak,np.arange(len(s)-1024,len(s))]
        low=s[-1024:];cut=np.partition(low,-4)[-4]
        a=1/(1+np.exp(np.clip((s[peak]-cut-.5)/.18,-35,35)))
        c=1/(1+np.exp(np.clip((cut-low)/.12,-35,35)))
        g=np.r_[a/a.sum(),-c/c.sum()];z=z[idx]
        dv=np.where(z>=0,1.0507,z+1.7581)*g[:,None]*Q*.00101684
        grads=(x[idx].T@dv,z.T@g,np.einsum('nc,ntc->tc',dv@M.T,hist[idx]))
        updates=list(zip((m,q,taps),grads,(active,mask[:,0],1),(.6,1.5,.015),(127,127,2)))
        if early:
            residual=F.copy();residual[-1]+=1
            dy=(dv@M.T)[:,None,:]*residual
            grad42=inputs[idx].reshape(-1,43)[:,:42].T@dy.reshape(-1,64)*scale
            updates.append((e,grad42,enabled,.6,127))
        for j,(p,grad,allowed,lr,limit) in enumerate(updates):
            mom[j]=.9*mom[j]+.1*grad;var[j]=.99*var[j]+.01*grad**2
            if warm is not None:lr*=(.05,.1,.2,.3,.45,.6)[seed]
            p+=lr*(1-.85*step/500)*mom[j]/(np.sqrt(var[j])+1e-7)*allowed
            np.clip(p,-limit,limit,out=p)
        if step%25==0:
            threshold=np.partition(forward(filt(project(other),F),M,b,Q)[0],-2)[-2]+.02
            scores=forward(filt(project(val.reshape(-1,11,dim)),F),M,b,Q)[0].reshape(-1,6)
            hits=int((scores.max(1)>threshold).sum())
            if best is None or hits>best[0]:best=(hits,threshold,M,Q,F,E if early else None)
    return best


def main(prefix='/tmp/g2time34_',warm=None):
    raw=stock.read_bytes();assert process(raw,process(raw))==raw
    tr=data(range(8),prefix);val=data(range(8,12),prefix)
    with ThreadPoolExecutor(6) as pool:runs=list(pool.map(lambda i:train(i,tr,val,warm),range(6)))
    print('validation hits',[r[0] for r in runs],flush=True)
    _,cut,m,q,f,e=max(runs,key=lambda r:r[0]);a=np.zeros((128,2));a[:,0]=q
    trial=bytearray(raw);trial[W:W+4]=np.array([.273-cut,-10],'<f2').tobytes()
    trial[W+516:W+766]=(a[mask]+127).astype('u1').tobytes()
    trial[W+2046:W+9851]=pack(m,unpack(raw)[1]);trial[T:T+1408]=f.astype('<f2').tobytes()
    if e is not None:
        from early39 import K,pack42,unpack42
        trial[K:K+2613]=pack42(e,unpack42(raw)[1])
    struct.pack_into('<I',trial,44,zlib.crc32(trial[0x958c:]))
    assert Container.parse(bytes(trial)).build()==trial
    allowed=set(range(44,48))|set(range(W,W+4))|set(range(W+516,W+766))|set(range(W+2046,W+9851))|set(range(T,T+1408))
    if e is not None:allowed.update(range(K,K+2613))
    diff={i for i,(x,y) in enumerate(zip(raw,trial,strict=True)) if x!=y};assert diff<=allowed
    digest=hashlib.sha256(trial).hexdigest();path=Path('LAB_ONLY_'+digest[:12]+'.fwpk.test')
    if not path.exists():path.write_bytes(trial)
    assert path.read_bytes()==trial;print(digest,len(diff),flush=True)
    tasks=[]
    for file,seed in [('/tmp/questions29.npz',292),('frozen20.npz',19)]:
        with np.load(file) as d:
            rng=np.random.default_rng(seed);x=d['x']
            for n in (0,100):tasks.append((path,(file,n),x+n*rng.normal(size=len(x)),json.loads(str(d['labels']))))
    with ThreadPoolExecutor(4) as pool:list(pool.map(evaluate,tasks))
if __name__=='__main__':main()
