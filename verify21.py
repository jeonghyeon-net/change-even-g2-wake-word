"""PC-only second-stage ridge verifier for candidate20's high-scoring windows."""
from fit17 import np,root,say,features,scan,TEST
import hashlib,json
q=np.load(root/'candidate20.npz')['q'].astype('f4')

def train():
    rng=np.random.default_rng(2121);pos=[];neg=[]
    for v in ['ko','ko+m1','ko+f1','ko+m2','ko+f2','ko+m3','ko+f3','ko+m4','ko+f4']:
        for speed in [110,140,170,200]:
            for text in TEST+['지금 몇 시야','얼마야','고래가 바다에서 헤엄쳐','Hey Even','Hi Even']:
                if text=='고래야말로':continue
                x=say('en-us' if text.isascii() else v,text,speed);i=np.flatnonzero(abs(x)>100);x=x[i[0]:i[-1]+1]
                for j in range(12 if text=='고래야' else 3):
                    lead=6400+int(rng.integers(640));y=np.pad(x,(lead,4000));y+=rng.choice([0,0,25,70,120])*rng.normal(size=len(y))
                    z=scan(features(y)).astype('f4');s=z@q
                    if text=='고래야':
                        if s.max()>=26000:pos.append(z[s.argmax()])
                    else:neg.extend(z[s>=24000])
    p=np.array(pos,dtype=float)/25;n=np.array(neg,dtype=float)/25
    print('training windows',len(p),len(n));p=np.c_[p,np.ones(len(p))*10];n=np.c_[n,np.ones(len(n))*10]
    w=np.linalg.solve(p.T@p+n.T@n+300*np.eye(641),p.sum(0)-n.sum(0));scale=127/max(abs(w[:-1]));v=np.rint(w[:-1]*scale).astype('i1');t=round(-w[-1]*250*scale)
    np.savez(root/'candidate21.npz',q=v,t=t);print('threshold',t,'sha',hashlib.sha256(v).hexdigest())

def test():
    d=np.load(root/'frozen20.npz');x=d['x'];labels=json.loads(str(d['labels']));assert hashlib.sha256(x.tobytes()).hexdigest()=='449d1e6f7f9608f07e531efc98eca22b231427642dd8aae4c2f6419a47c8d2b2'
    m=np.load(root/'candidate21.npz');rng=np.random.default_rng(19)
    for noise in (0,100):
        audio=x+noise*rng.normal(size=len(x));z=scan(features(np.pad(audio,6400)));first=(z.astype('f4')@q)>=26000;second=first.copy();second[first]=z[first]@m['q'].astype('i4')>=m['t']
        hit=np.stack([a.reshape(-1,16).any(1) for a in (first,second)],1);events=hit.copy()
        for i in range(1,10):events[i:]&=~hit[:-i]
        for group in ('target','even','other'):
            g=[events[a+7:b+7].any(0) for a,b,v,s,text,k in labels if k==group];print(noise,group,len(g),np.sum(g,0))
        print('held out',np.sum([events[a+7:b+7].any(0) for a,b,v,s,text,k in labels if k=='target' and v in ('ko+m5','ko+f5','ko+m6','ko+m7')],0))
        print('false triggers',[text for a,b,v,s,text,k in labels if k!='target' and events[a+7:b+7,1].any()])
if __name__=='__main__':train();test()
