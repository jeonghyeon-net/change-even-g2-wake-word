from train26 import *
import json, subprocess
from event12 import Probe

def fit():
    d=np.load('/tmp/g2train26.npz');x=d['x']*mask[:,0];clips=[];idx=0
    for label,n in d['groups']:
        clips.append((label,idx,idx+int(n)));idx+=int(n)
    neg=np.concatenate([x[i:j] for s,i,j in clips if s!='고래야']);best=None
    for delay in range(2,15):
        pos=[x[j-delay-3:j-delay] for s,i,j in clips if s=='고래야'];z=np.vstack(pos);a=z.mean(0)-neg.mean(0)
        for reg in (0.00001,0.0001,0.001):
            w=np.linalg.solve(np.cov(neg.T)+np.cov(z.T)+np.eye(128)*reg,a);q=np.rint(w*127/abs(w).max());top=np.array([(u@q).max() for u in pos]);low=(neg@q).max();score=np.quantile(top,.2)-low
            if best is None or score>best[0]:best=score,q,low,top
    score,q,low,top=best;b=.27-low-max(.02,score*.3);print('gap',score,'training hits',sum(top+b>.27),'/',len(top),flush=True)
    a=np.zeros((128,2));a[:,0]=q;return np.array([b,-10],'<f2').tobytes()+h[4:516]+(a[mask]+127).astype('u1').tobytes()

def evaluate(args):
    path,noise,audio,labels=args
    with tempfile.TemporaryDirectory() as t:
        exe=build(Path(t));dest=Path(t)/'out';w=features(audio);subprocess.run([exe,path.resolve(),dest],input=w.tobytes(),cwd=t,timeout=180,check=True)
        y=np.fromfile(dest,'<f4').reshape(len(w),256);assert (y[:,2:].view('<u4')==0xffffffff).all();p=Probe(path);calls=[]
        for i,row in enumerate(y[:,:2]):
            for event in p.step(row):calls.append((i+3,event[1]))
        print(path.name,noise,len(w),len(calls),{g:sum(any(i<=k<j for k,_ in calls) for i,j,_,_,_,s in labels if s==g) for g in ('target','even','other')},set(v for _,v in calls),flush=True)
if __name__=='__main__':
    raw=stock.read_bytes();assert process(raw,process(raw))==raw
    trial=process(raw,fit());path=Path('LAB_ONLY_26.fwpk.test');path.write_bytes(trial);assert path.read_bytes()==trial
    print('diff',sum(a!=b for a,b in zip(raw,trial)),flush=True)
    d=np.load('frozen20.npz');rng=np.random.default_rng(19);tasks=[]
    for n in (0,100):
        x=d['x']+n*rng.normal(size=len(d['x']));tasks.extend((f,n,x,json.loads(str(d['labels']))) for f in (stock,path))
    with ThreadPoolExecutor(4) as pool:list(pool.map(evaluate,tasks))
