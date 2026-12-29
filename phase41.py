"""Host timebase audit; no firmware changes."""
from pause37 import trials,stock,Path,apply,scores,replay,tempfile,ThreadPoolExecutor,np
from stock23 import features,legacy_features


def audit():
    rng=np.random.default_rng(41);lost=0
    for frames in range(17,81):
        length=400+160*(frames-1)
        pcm=rng.normal(size=length)*100
        old=legacy_features(pcm);count=(length-2320)//640+1
        # Pad only to expose every complete window; discard windows using padding.
        full=features(pcm)
        assert np.array_equal(full,legacy_features(np.pad(pcm,(0,640)))[:count])
        assert len(full)==count and np.array_equal(old,full[:len(old)])
        assert np.array_equal(full[:-1,4:],full[1:,:9])
        assert count-len(old) in (0,1)
        lost+=count-len(old)
    print('missing final windows',lost,'of 64')


def main():
    audit()
    gap,x,labels=list(trials())[1];assert gap==10
    groups=np.array(['target' if s=='고래야' else 'even' if s in ('Hey Even','Hi Even','헤이 이븐','하이 이븐') else 'other' for _,_,s in labels])
    with tempfile.TemporaryDirectory() as d,ThreadPoolExecutor(8) as pool:
        p=Path(d)/'deep40';p.write_bytes(apply(stock.read_bytes(),Path('patches/deep40.raw').read_bytes(),True,True))
        shifts=range(0,640,80)
        jobs=[pool.submit(scores,(p,np.pad(x,(shift,640-shift)))) for shift in shifts]
        results=[];missed=0;total=0;outside=0;excluded=0
        for shift,job in zip(shifts,jobs):
            rows=job.result();events=replay(p,rows);assert events==replay(stock,rows)
            # End-exclusive PCM index of last 25ms frame: 640*j+12*160+400.
            times=np.array([640*(t-3)+2320-shift for t,_,_ in events],dtype=int)
            found=[];assigned=0
            for (i,k,_),group in zip(labels,groups):
                selected=times[(times>=640*i)&(times<640*k)]
                assigned+=len(selected);found.append(bool(len(selected)))
                if group=='other':
                    total+=len(selected)
                    # k includes 4 ticks of grace and speech is rounded up to 40ms.
                    missed+=int((selected>=640*(k-4)).sum())
                    # Latest active sample, before the evaluation padding.
                    end=i*640+np.flatnonzero(abs(x[i*640:(k-4)*640])>100)[-1]+1
                    indices=(selected+shift-2320)//640
                    excluded+=int((indices>=(end+shift)//640-3).sum())
            outside+=len(times)-assigned
            results.append(found)
            print(shift/16,[int(np.sum(np.array(found)[groups==g])) for g in ('target','even','other')])
        for g in ('target','even','other'):
            n=np.sum(np.array(results)[:,groups==g],axis=0)
            print(g,'never / variable / always',int(sum(n==0)),int(sum((n>0)&(n<8))),int(sum(n==8)))
        print('other events after rounded speech',missed,'/',total,'unassigned',outside)
        print('beyond solo37 negative cutoff',excluded,'/',total)

if __name__=='__main__':main()
