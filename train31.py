"""Joint sparse projection and classifier training. Stock 2.3.0.24 only."""
import hashlib,json,struct,zlib
from data31 import stock,process,np,ThreadPoolExecutor
from projection30 import W,unpack,pack,Path
from stream27 import mask,h
from dual28 import evaluate
from g2lab.fwpk import Container


def data(indices):
    rows=[]
    for i in indices:
        with np.load('/tmp/g2proj31_%d.npz'%i) as d:rows.append((d['pos'],d['neg']))
    return tuple(np.concatenate(r).astype('f') for r in zip(*rows))


def forward(x,m,b,q):
    v=x@(m*.00101684)+b
    z=np.where(v>=0,1.0507*v,1.7581*np.expm1(np.minimum(v,0)))
    return z@q*.00124636,z


def train(seed,fast=False):
    raw=stock.read_bytes();base,active=unpack(raw);rng=np.random.default_rng(seed)
    pos,neg=data(list(range(8))+(list(range(12,20)) if fast else []))
    val,other=data(list(range(8,12))+(list(range(20,24)) if fast else []))
    m=base.astype('f');b=np.frombuffer(raw,'<f2',128,W+766).astype('f')
    q=rng.normal(0,12,128).astype('f')*mask[:,0]
    if seed%2:
        init=np.zeros((128,2));init[mask]=np.frombuffer(Path('patches/short28.raw').read_bytes()[516:],'u1').astype(float)-127
        q=init[:,0].astype('f')
    best=None;mom=[0,0];var=[0,0]
    for t in range(1,401):
        M=np.rint(m);Q=np.rint(q)
        sample=neg[rng.choice(len(neg),1024,replace=False)]
        scores,z=forward(np.vstack([pos.reshape(-1,64),sample]),M,b,Q)
        peak=scores[:-len(sample)].reshape(len(pos),-1).argmax(1)+15*np.arange(len(pos))
        low=scores[-len(sample):];high=scores[peak];cut=np.partition(low,-4)[-4]
        a=1/(1+np.exp(np.clip((high-cut-.5)/.18,-35,35)))
        c=1/(1+np.exp(np.clip((cut-low)/.12,-35,35)))
        g=np.r_[a/a.sum(),-c/c.sum()];z=np.vstack([z[peak],z[-len(sample):]])
        x=np.vstack([pos.reshape(-1,64)[peak],sample]);dz=np.where(z>=0,1.0507,z+1.7581)
        grads=(x.T@(dz*g[:,None])*Q*.00101684,z.T@g)
        for j,(param,grad,allowed,lr) in enumerate(zip((m,q),grads,(active,mask[:,0]),(.7,1.6))):
            mom[j]=.9*mom[j]+.1*grad;var[j]=.99*var[j]+.01*grad**2
            param+=lr*(1-.85*t/400)*mom[j]/(np.sqrt(var[j])+1e-7)*allowed
            np.clip(param,-127,127,out=param)
        if t%25==0:
            ceiling=np.partition(forward(other,M,b,Q)[0],-2)[-2]+.02
            hits=int((forward(val,M,b,Q)[0].max(1)>ceiling).sum())
            if best is None or hits>best[0]:best=(hits,ceiling,M,Q)
    return best


def main(fast=False):
    raw=stock.read_bytes();assert process(raw,process(raw))==raw
    with ThreadPoolExecutor(6) as pool:runs=list(pool.map(lambda s:train(s,fast),range(6)))
    print('validation hits',[r[0] for r in runs],flush=True)
    _,cut,m,q=max(runs,key=lambda r:r[0]);a=np.zeros((128,2));a[:,0]=q
    trial=bytearray(raw);trial[W:W+4]=np.array([.273-cut,-10],'<f2').tobytes()
    trial[W+516:W+766]=(a[mask]+127).astype('u1').tobytes()
    trial[W+2046:W+9851]=pack(m,unpack(raw)[1]);struct.pack_into('<I',trial,44,zlib.crc32(trial[0x958c:]))
    assert Container.parse(bytes(trial)).build()==trial
    allowed=set(range(44,48))|set(range(W,W+4))|set(range(W+516,W+766))|set(range(W+2046,W+9851))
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
