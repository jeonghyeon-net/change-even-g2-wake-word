"""Fresh synthetic command/control pairs, fixed time34 weights. No tuning."""
from relay35 import (apply, stock, Path, np, hashlib, tempfile, ThreadPoolExecutor,
                     scores, replay, Counter)
from audio_probe import say


def corpus(pause=6400):
    assert pause in (3200,6400)
    rng=np.random.default_rng(36)
    commands=['불 좀 꺼 줘','서울역까지 길 찾아줘','삼 분 타이머 맞춰줘']
    items=[('alone','고래야')]*3 + [('joined','고래야 '+c) for c in commands]
    items += [('control',c) for c in commands]
    items += [('even',s) for s in ('Hey Even','Hi Even','헤이 이븐','하이 이븐')]
    items += [('other',s) for s in ('고래 이야기 해 줘','고래가 보여','그래야지','거래 내역 보여줘','오래 기다렸어','노래 하나 틀어줘')]
    chunks=[];labels=[];start=0
    for voice in ['ko+m3','ko+f3','ko+m6','ko+f5']:
        for rate in [131,162,188]:
            for j in rng.permutation(len(items)):
                group,text=items[j];a=say('en-us' if text.isascii() else voice,text,rate)
                u=np.flatnonzero(abs(a)>100);a=a[u[0]:u[-1]+1]
                a=np.pad(a,(0,pause+(-len(a))%640));end=start+len(a)//640
                labels.append((start,end,group,text,voice,rate));chunks.append(a);start=end
    return np.concatenate(chunks),labels


def main():
    audio,labels=corpus()
    short=np.concatenate([audio[i*640:k*640-3200] for i,k,*_ in labels])
    shifted=[(i-5*j,k-5*(j+1),*rest) for j,(i,k,*rest) in enumerate(labels)]
    for (i,k,*_),(u,v,*_) in zip(labels,shifted,strict=True):
        assert np.array_equal(audio[i*640:k*640-6400],short[u*640:v*640-3200])
    evaluate(audio,labels,6400)
    evaluate(short,shifted,3200)


def evaluate(audio,labels,pause):
    raw=apply(stock.read_bytes(),Path('patches/time34.raw').read_bytes(),True)
    assert hashlib.sha256(raw).hexdigest()=='8ecdca2530f33c42e58dd1311c13defa2090cf79f9e571d98cef4a3ed1649bfe'
    print(pause,hashlib.sha256(audio.tobytes()).hexdigest(),Counter(row[2] for row in labels))
    trimmed=np.concatenate([audio[i*640:k*640-pause] for i,k,*_ in labels])
    print('speech only',hashlib.sha256(trimmed.tobytes()).hexdigest())
    with tempfile.TemporaryDirectory() as d:
        trial=Path(d)/'trial';trial.write_bytes(raw)
        noisy=audio+100*np.random.default_rng(360).normal(size=len(audio))
        with ThreadPoolExecutor(2) as pool:
            for n,rows in zip((0,100),pool.map(scores,[(trial,audio),(trial,noisy)]),strict=True):
                events=replay(trial,rows);assert events==replay(stock,rows)
                assert all(p==b'd\x00' for _,_,p in events)
                hits=Counter();wrong=[];delays=[];total=0
                for i,k,g,s,v,r in labels:
                    ticks=[t-i for t,_,_ in events if i<=t<k]
                    if not ticks:continue
                    total+=len(ticks);hits[g]+=1
                    if g=='joined':delays.append(ticks[0]*40)
                    elif g!='alone':wrong.append((s,v,r,ticks))
                assert total==len(events)
                print(n,hits,'duplicates',total-sum(hits.values()),'joined ms',sorted(delays),'false',wrong)
if __name__=='__main__':main()
