"""Paired clean standalone wake trials with progressively longer idle time."""
from relay35 import apply,stock,Path,np,scores,replay,ThreadPoolExecutor,tempfile,Counter
from audio_probe import say


def trials():
    rng=np.random.default_rng(371);clips=[]
    for v in ('ko+m3','ko+f3','ko+m6','ko+f5'):
        for speed in (131,162,188):
            for text in rng.permutation(['고래야']*3+['Hey Even','Hi Even','헤이 이븐','하이 이븐','오래야','거래야','불 좀 꺼 줘','고래 이야기 해 줘']):
                a=say('en-us' if text.isascii() else v,str(text),speed)
                u=np.flatnonzero(abs(a)>100);a=a[u[0]:u[-1]+1]
                clips.append((str(text),np.pad(a,(0,(-len(a))%640))))
    for gap in (5,10,125):
        parts=[];labels=[];start=0
        for text,a in clips:
            end=start+gap+len(a)//640
            labels.append((start+gap,end+4,text));parts.extend([np.zeros(gap*640),a]);start=end
        yield gap,np.concatenate(parts+[np.zeros(16000)]),labels


def main(names=('time34','solo37')):
    with tempfile.TemporaryDirectory() as d:
        paths=[]
        for name in names:
            patch=Path('patches/'+name+'.raw').read_bytes()
            p=Path(d)/name;p.write_bytes(apply(stock.read_bytes(),patch,True,len(patch)==12080));paths.append(p)
        with ThreadPoolExecutor(6) as pool:
            jobs=[(p,g,labels,pool.submit(scores,(p,x))) for g,x,labels in trials() for p in paths]
            for p,g,labels,job in jobs:
                rows=job.result();events=replay(p,rows);assert events==replay(stock,rows)
                assert all(payload==b'd\0' for _,_,payload in events)
                hits=Counter(s for i,k,s in labels if any(i<=t<k for t,_,_ in events))
                idle=sum(not any(i<=t<k for i,k,_ in labels) for t,_,_ in events)
                print(p.name,g*40,hits,'idle',idle,'duplicates',len(events)-idle-sum(hits.values()),flush=True)
if __name__=='__main__':main()
