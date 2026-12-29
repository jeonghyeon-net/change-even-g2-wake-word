"""Two stock slots for one phrase. Only train on stream27, never frozen20."""
import hashlib, json, subprocess, tempfile
from collections import Counter
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from stream27 import stock, mask, h, features, build, process, np
from event12 import Probe


def samples(indices,slot):
    pos, neg=[],[]
    for j in indices:
        with np.load('/tmp/g2stream27_%d.npz'%j) as d:
            x=d['x']*mask[:,slot]
            for i,k,target in d['labels']:
                if target and j%2==slot:
                    pos.append(x[k-21:k-3])
                elif not target:
                    neg.append(x[max(0,i-3):k-3])
    return np.stack(pos),np.vstack(neg)


def train(args):
    slot,delay=args
    pos,neg=samples(range(8),slot);val,other=samples(range(8,12),slot)
    v=pos[:,-delay].mean(0)-neg.mean(0)
    w=v*30/abs(v).max();m=np.zeros_like(w);best=None
    for t in range(400):
        selected=pos[np.arange(len(pos)),(pos@w).argmax(1)]
        high=selected@w;low=neg@w
        temp=.22*(.045/.22)**(t/400);cut=np.quantile(low,.998)
        a=1/(1+np.exp(np.clip((high-cut-.15)/temp,-40,40)))
        b=1/(1+np.exp(np.clip((cut-low)/temp,-40,40)))
        g=a@selected/a.sum()-b@neg/b.sum()
        m=.92*m+.08*g;w=np.clip(w+(3-2.8*t/400)*m/(abs(m).max()+1e-10),-127,127)
        if t%25==24:
            q=np.rint(w);limit=max(np.quantile(neg@q,.9995),np.partition(other@q,-2)[-2])+.01
            hits=sum((val@q).max(1)>limit);false=sum(other@q>limit)
            score=hits-2*false
            if best is None or score>best[0]:best=(score,hits,false,limit,q)
    return best


def evaluate(args):
    path,n,audio,labels=args
    with tempfile.TemporaryDirectory() as t:
        exe=build(Path(t));dest=Path(t)/'out';w=features(audio)
        subprocess.run([exe,path.resolve(),dest],input=w.tobytes(),cwd=t,timeout=180,check=True)
        y=np.fromfile(dest,'<f4').reshape(len(w),256)
        assert (y[:,2:].view('<u4')==0xffffffff).all() and np.isfinite(y[:,:2]).all()
        p=Probe(path);events=[]
        for i,row in enumerate(y[:,:2]):
            events.extend((i+3,event[1]) for event in p.step(row))
        counts=Counter();miss=[];wrong=[];dups=0
        for i,j,voice,rate,text,group in labels:
            calls=[eid for k,eid in events if i<=k<j]
            if calls:
                counts[group]+=1;dups+=len(calls)-1
                if group!='target':wrong.append((text,voice,rate,calls))
            elif group=='target':miss.append(y[max(0,i-3):j-3,:2].max(0))
        assert sum(counts.values())+dups==len(events)
        print(path.name,n,counts,'ids',Counter(e for _,e in events),'duplicates',dups,'wrong',wrong,'miss peak median',np.median(miss,axis=0) if miss else None,flush=True)


def main():
    raw=stock.read_bytes();assert process(raw,process(raw))==raw
    with ThreadPoolExecutor(8) as pool:
        runs=list(pool.map(train,[(slot,d) for slot in (0,1) for d in range(1,17,2)]))
    selected=[max(runs[i:i+8],key=lambda r:r[0]) for i in (0,8)]
    print('val hits/32 and false frames',[(int(r[1]),int(r[2])) for r in selected],flush=True)
    q=np.column_stack([r[-1] for r in selected]);bias=np.array([.273,-.156])-[r[3] for r in selected]
    head=bias.astype('<f2').tobytes()+h[4:516]+(q[mask]+127).astype('u1').tobytes()
    paths=[]
    for tag,layer in [('stream27',Path('patches/stream27.raw').read_bytes()),('dual28',head)]:
        path=Path('LAB_ONLY_'+tag+'.fwpk.test');trial=process(raw,layer)
        if not path.exists():path.write_bytes(trial)
        assert path.read_bytes()==trial
        offset=raw.index(h);allowed=set(range(44,48))|set(range(offset,offset+4))|set(range(offset+516,offset+766))
        diff={i for i,(x,y) in enumerate(zip(raw,trial,strict=True)) if x!=y};assert diff<=allowed
        print(tag,hashlib.sha256(trial).hexdigest(),len(diff),flush=True);paths.append(path)
    d=np.load('frozen20.npz');rng=np.random.default_rng(19);tasks=[]
    assert hashlib.sha256(d['x'].tobytes()).hexdigest()=='449d1e6f7f9608f07e531efc98eca22b231427642dd8aae4c2f6419a47c8d2b2'
    for n in (0,100):
        audio=d['x']+n*rng.normal(size=len(d['x']))
        tasks.extend((path,n,audio,json.loads(str(d['labels']))) for path in paths)
    with ThreadPoolExecutor(4) as pool:list(pool.map(evaluate,tasks))
if __name__=='__main__':main()
