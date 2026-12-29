from mix45 import blend,save,Path,stock,apply,np,ThreadPoolExecutor,scores,Counter,tempfile
from cal43 import group,say,replay,hashlib
from check31 import audit


def corpus():
    rng=np.random.default_rng(45);parts=[];labels=[];n=0
    daily=['택배 왔어','김치 좀 줘','창문 열어 줄래','길이 막히네','무슨 요일이야','버스 언제 와','다시 설명해 줘','메모 남겨 줘','여기 앉아도 돼','수고했어요','화면 밝게 해 줘','약속은 취소됐어']
    for v in ('ko+m4','ko+m5','ko+f3','ko+f5'):
        for speed in (134,167,191):
            for t in rng.permutation(daily+['고래야']*4+['오래야','거래야','그래야','고래 그림 그려 줘','Hey Even','Hi Even','헤이 이븐','하이 이븐']):
                a=say('en-us' if t.isascii() else v,str(t),speed);u=np.flatnonzero(abs(a)>100);a=a[u[0]:u[-1]+1]
                i=n+int(rng.choice([4800,9600,24000]))+int(rng.integers(640))
                parts.extend([np.zeros(i-n),a]);n=i+len(a);labels.append((i/640,n/640+5,group(t),str(t)))
    x=np.concatenate(parts+[np.zeros(16000)])
    print(hashlib.sha256(x.tobytes()).hexdigest(),Counter(g for _,_,g,_ in labels))
    return [x,x+100*rng.normal(size=len(x))],labels


def main():
    patch=blend(2);trial=apply(stock.read_bytes(),patch,True,True);digest=hashlib.sha256(trial).hexdigest()
    print(digest,flush=True);p=Path('LAB_ONLY_'+digest[:12]+'.fwpk.test');save(p,trial);save(Path('patches/mix45.raw'),patch)
    with tempfile.TemporaryDirectory() as tmp,ThreadPoolExecutor(6) as pool:
        paths=[p];audio,labels=corpus()
        for name,k in [('cal43',0),('daily44',4)]:
            q=Path(tmp)/name;q.write_bytes(apply(stock.read_bytes(),blend(k),True,True));paths.append(q)
        jobs=[(i,path,pool.submit(scores,(path,x))) for i,x in enumerate(audio) for path in paths]
        for i,path,job in jobs:
            rows=job.result();ev=replay(path,rows);assert ev==replay(stock,rows) and all(b==b'd\0' for _,_,b in ev)
            times=[t+.625 for t,_,_ in ev]
            hits=[(g,t) for a,b,g,t in labels if any(a<=s<b for s in times)]
            idle=sum(not any(a<=s<b for a,b,_,_ in labels) for s in times)
            print(i,path.name,Counter(g for g,_ in hits),Counter(t for g,t in hits if g=='daily'),'idle',idle,'duplicates',len(ev)-idle-len(hits),flush=True)
    audit('mix45',digest,early=True)

if __name__=='__main__':main()
