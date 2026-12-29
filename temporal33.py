"""Measure onset-aligned separability, not streaming wake accuracy."""
from projection30 import capture, stock, process, W, np, say, features
from concurrent.futures import ThreadPoolExecutor


def probe(task):
    pcm,labels,raw=task
    x,z=capture(features(pcm),raw,temporal=True);v=z[:,:64]
    assert np.array_equal(v[:-1],z[1:,64:])
    taps=np.frombuffer(raw,'<f2',704,W+0x267c).reshape(11,64).astype(float)
    hist=np.lib.stride_tricks.sliding_window_view(np.pad(v,((10,0),(0,0))),11,axis=0)
    pred=v+(hist*taps.T).sum(2)
    error=abs(pred-x).mean();assert error<.01
    idx=np.array([i+10-3 for i,_ in labels])[:,None]+np.arange(-3,4)
    return (v[idx],x[idx],hist[idx].reshape(len(idx),7,-1)),np.array([y for _,y in labels]),error


def main():
    raw=stock.read_bytes();assert process(raw,process(raw))==raw
    rng=np.random.default_rng(33);tasks=[]
    for voice in ('ko','ko+m1','ko+f1','ko+m2','ko+f2','ko+f4','ko+m4','ko+f5'):
        labels=[];clips=[];i=0
        for rate in (125,155,175,185,195):
            for k in rng.permutation([0,1,2]*3):
                s=('고래야','오래야','거래야')[k];a=say(voice,s,rate);u=np.flatnonzero(abs(a)>100)
                a=a[u[0]:u[-1]+1];a=np.pad(a,(0,6400+(-len(a))%640))
                labels.append((i,k));clips.append(a);i+=len(a)//640
        pcm=np.concatenate(clips)
        for noise in (0,100):tasks.append((pcm+noise*rng.normal(size=len(pcm)),labels,raw))
    with ThreadPoolExecutor(12) as pool:rows=list(pool.map(probe,tasks))
    print('max stream mean error',max(row[2] for row in rows))
    y=np.concatenate([row[1] for row in rows]);train=np.arange(len(y))<540
    for j,mode in enumerate(('before','after','history')):
        X=np.vstack([row[0][j] for row in rows]);X=(X-X[train,3].mean(0))/(X[train,3].std(0)+1e-5)
        tr=X[train,3];test=X[~train];K=tr@tr.T/tr.shape[1]
        scores=(test@tr.T/tr.shape[1])@np.linalg.solve(K+.1*np.eye(len(tr)),np.eye(3)[y[train]])
        pred=scores[:,3].argmax(1);actual=y[~train]
        print(mode,'offset -3..3',np.sum(scores.argmax(2)==actual[:,None],axis=0))
        confusion=np.zeros((3,3),int);np.add.at(confusion,(actual,pred),1)
        print(mode,'correct',np.sum(pred==actual),'of',len(pred),confusion.tolist())
if __name__=='__main__':main()
