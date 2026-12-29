from fit17 import np,root,say,features,scan,TEST,lengths
import hashlib

def train():
    rng=np.random.default_rng(2020);pos=[];neg=[]
    for voice in ['ko','ko+m1','ko+f1','ko+m2','ko+f2','ko+m3','ko+f3','ko+m4','ko+f4']:
        for speed in [115,145,175,205]:
            for text in TEST+['지금 몇 시야','지금이야','얼마야']:
                if text=='고래야말로':continue
                x=say(voice,text,speed);i=np.flatnonzero(abs(x)>100);x=x[i[0]:i[-1]+1]
                for j in range(12 if text=='고래야' else 1):
                    lead=6400+int(rng.integers(640));y=np.pad(x,(lead,4000));noise=rng.choice([0,0,25,70,120]);y=y+noise*rng.normal(size=len(y))
                    f=features(y);z=scan(f)
                    if text!='고래야':neg.append(z);continue
                    end=np.arange(10,len(f),4)[:,None];start=end-lengths
                    mask=(abs(start-(lead/160-1))<=7)&(abs(end-((lead+len(x))/160-1))<=7)
                    if mask.any():pos.append(z[mask.flatten()].astype(float)/25)
    neg=np.vstack(neg).astype('f4')/25;w=np.load(root/'candidate17.npz')['q'].astype(float);hard=np.zeros(len(neg),bool);hard[::100]=True
    for it in range(16):
        s=neg@w.astype('f4');hard[np.argpartition(s,-850)[-850:]]=True
        p=np.vstack([x[np.argsort(x@w)[-2:]] for x in pos]);n=neg[hard].astype(float)
        w=np.linalg.solve(p.T@p+n.T@n+200*np.eye(640),p.sum(0))
    q=np.rint(w*127/max(abs(w))).astype('i1');t=int(round(float((neg@q.astype('f4')).max())*25))+1
    print('positive groups',len(pos),'threshold',t,'hash',hashlib.sha256(q).hexdigest());np.savez(root/'candidate20.npz',q=q,t=t)

def test():
    from stream19 import corpus
    import json
    path=root/'frozen20.npz'
    if not path.exists():
        x,labels=corpus();np.savez_compressed(path,x=x,labels=json.dumps(labels),digest=hashlib.sha256(x.tobytes()).hexdigest())
    with np.load(path) as data:
        x=data['x'];labels=json.loads(str(data['labels']));digest=hashlib.sha256(x.tobytes()).hexdigest();assert digest==str(data['digest']);print(digest)
    models=[np.load(root/f'candidate{i}.npz') for i in (17,20)];q=np.stack([m['q'] for m in models],1).astype('f4');th=np.array([m['t'] for m in models]);rng=np.random.default_rng(19)
    for noise in (0,100):
        audio=x+noise*rng.normal(size=len(x));scores=(scan(features(np.pad(audio,6400))).astype('f4')@q).reshape(-1,16,2).max(1)
        hit=scores>=th;events=hit.copy()
        for d in range(1,10):events[d:]&=~hit[:-d]
        for group in ['target','even','other']:
            g=[events[a+7:b+7].any(0) for a,b,v,s,text,key in labels if key==group];print(noise,group,len(g),np.sum(g,0))
        print('held-out',np.sum([events[a+7:b+7].any(0) for a,b,v,s,text,key in labels if key=='target' and v in ('ko+m5','ko+f5','ko+m6','ko+m7')],0))
if __name__=='__main__':train()
