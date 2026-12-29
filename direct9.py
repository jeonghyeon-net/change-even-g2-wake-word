"""Direct logmel linear detector. Offline approximate frontend, causal scoring."""
from speech_fit import TEST, say, windows, np, Path
import hashlib
root=Path(__file__).resolve().parent
lengths=np.arange(24,85,4)
idx=np.rint(lengths[:,None]*np.linspace(-1,0,16)).astype(int)
def feat(x):
    w=windows(x).astype(float)
    f=np.vstack([w[:,:4].reshape(-1,40),w[-1,4:]])
    return np.rint((f-f.mean(axis=1,keepdims=True))*6).clip(-127,127).astype('i1')

def scan(f):
    i=np.arange(10,len(f),4)[:,None,None]+idx
    return np.where((i>=0)[...,None],f[i.clip(0)],0).reshape(-1,640)

def train():
    positives=[]; negatives=[]
    for v in ('ko','ko+m1','ko+f1','ko+m2','ko+f2'):
        for speed in (115,145,175,205):
            for text in TEST:
                if text=='고래야말로': continue
                f=feat(say(v,text,speed))
                if text=='고래야':
                    active=np.flatnonzero(f.std(axis=1)>6);a,b=active[[0,-1]]
                    for left in range(a-5,a+3,2):
                        for right in range(b-4,b+5):
                            positives.append(f[np.rint(np.linspace(left,right,16)).astype(int)].flatten())
                else:negatives.append(scan(f))
    pos=np.array(positives,dtype=float)/25;neg=np.vstack(negatives)
    hard=np.zeros(len(neg),bool);hard[::200]=True
    for _ in range(10):
        n=neg[hard].astype(float)/25
        w=np.linalg.solve(pos.T@pos+n.T@n+300*np.eye(640),pos.sum(axis=0))
        score=neg@w/25;hard[np.argpartition(score,-600)[-600:]]=True
    q=np.rint(w*127/max(abs(w))).astype('i1');threshold=int((neg@q.astype(float)).max())+1
    return q,threshold

def test(q,t,voices,speeds,noise=0):
    rng=np.random.default_rng(88);groups=[[],[],[]];errors=[];data=[]
    for v in voices:
        for speed in speeds:
            for text in TEST:
                x=say(v,text,speed);f=feat(x+noise*rng.normal(size=len(x)));s=scan(f)@q.astype('i4');data.append((f,s))
                group=0 if text=='고래야' else 2 if text=='고래야말로' else 1
                groups[group].append(s.max()>=t)
                if group!=2 and (s.max()>=t)!=(group==0):errors.append((v,text,speed,int(s.max())))
    print('positive,negative,prefix',[(int(sum(g)),len(g)) for g in groups],errors[:10]);return data
if __name__=='__main__':
    q,t=train();print('frozen',hashlib.sha256(q).hexdigest(),t)
    np.savez(root/'direct9.npz',q=q,t=t)
    test(q,t,['ko'],[120,140,160,180,200]);test(q,t,['ko+m3','ko+f3'],[125,155,185]);test(q,t,['ko+m4','ko+f4'],[135,165,195],100)
