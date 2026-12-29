from direct9 import *

def features(x):
    w=windows(x).astype(float);f=np.vstack([w[:,:4].reshape(-1,40),w[-1,4:]])
    f[abs(f)<.0625]=0
    return np.rint((f-f.mean(1,keepdims=True))*6).clip(-127,127).astype('i1')

def fit():
    pos=[];neg=[]
    for v in ['ko','ko+m1','ko+f1','ko+m2','ko+f2','ko+m3','ko+f3','ko+m4','ko+f4']:
        for speed in [115,145,175,205]:
            for text in TEST:
                if text=='고래야말로':continue
                f=features(say(v,text,speed));z=scan(f)
                if text=='고래야':
                    a,b=np.flatnonzero(f.std(1)>6)[[0,-1]]
                    ends=np.arange(10,len(f),4)[:,None];start=ends-lengths
                    pos.append(z[((abs(start-a)<=6)&(abs(ends-b)<=6)).flatten()])
                else:neg.append(z)
    neg=np.vstack(neg).astype('f4')/25;hard=np.zeros(len(neg),bool);hard[::200]=True
    p=np.vstack(pos).astype(float)/25
    for it in range(14):
        n=neg[hard].astype(float)
        w=np.linalg.solve(p.T@p+n.T@n+100*np.eye(640),p.sum(axis=0))
        score=neg@w.astype('f4');hard[np.argpartition(score,-900)[-900:]]=True
        if it>=3:p=np.vstack([x[np.argsort(x@w)[-6:]] for x in pos]).astype(float)/25
    q=np.rint(w*127/max(abs(w))).astype('i1');t=int(np.rint((neg@q.astype('f4')).max()*25))+1
    print('train threshold',t,'min positive',min((x@q.astype('i4')).max() for x in pos));return q,t

def evaluate():
    old,new=[np.load(root/name) for name in ('direct9.npz','candidate17.npz')];weights=np.stack([old['q'],new['q']],1).astype('f4');th=np.array([old['t'],new['t']]);print(th)
    for v in ('ko','ko+m3','ko+f3','ko+m5','ko+f5','ko+m6','ko+m7'):
        results=[[],[],[]]
        for speed in [125,155,185]:
            for text in TEST:
                if text=='고래야말로':continue
                scores=(scan(features(say(v,text,speed))).astype('f4')@weights).max(0)
                results[0 if text=='고래야' else 1 if text in ('헤이 이븐','하이 이븐') else 2].append(scores>=th)
        print(v,[np.sum(x,axis=0).tolist() for x in results])
if __name__=='__main__':
    q,t=fit();np.savez(root/'candidate17.npz',q=q,t=t);evaluate()
