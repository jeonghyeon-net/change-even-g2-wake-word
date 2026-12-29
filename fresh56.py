"""New daily texts after freezing margin56. Voice variants are not people."""
from margin56 import np, Path, apply, stock, hashlib, scores, replay, ThreadPoolExecutor, Counter, save
from cal43 import say, group


def main():
    paths=[]
    for name,digest in [('mix45','245834c8ab9768d44a1fcc73509756c10b72e3b6ac245b0001bbb6069031976f'),
                        ('margin56','397532106eac27ac86793eea4ec1fa4ecd7e3eb93401d459dea37dc3e18398f0')]:
        raw=apply(stock.read_bytes(),Path('patches/'+name+'.raw').read_bytes(),True,True)
        assert hashlib.sha256(raw).hexdigest()==digest
        p=Path('LAB_ONLY_'+digest[:12]+'.fwpk.test');save(p,raw);paths.append(p)
    sentences=['주차장 입구가 어디예요','양말 좀 찾아 줘','쓰레기 버리고 올게','주문하신 커피 나왔습니다',
               '이어폰 배터리가 없네','그건 누구한테 들었어','아직 도착 안 했대','앞으로 조금만 가 주세요',
               '같이 점심 먹을래','소리가 너무 작아요','이번 주는 쉬는 날이야','갈아타야 하나요']
    rng=np.random.default_rng(56);parts=[];labels=[];n=0
    for voice in ('ko+m4','ko+f5','ko+m6','ko+f3'):
        for speed in (127,163,183):
            for text in rng.permutation(sentences+['고래야']*4+['Hi Even','Hey Even','헤이 이븐','하이 이븐']):
                a=say('en-us' if text.isascii() else voice,str(text),speed)
                u=np.flatnonzero(abs(a)>100);a=a[u[0]:u[-1]+1]
                gap=int(rng.integers(4000,24000));parts.extend([np.zeros(gap),a])
                n+=gap+len(a);labels.append((n-len(a),n+3200,group(text),str(text)))
    x=np.concatenate(parts+[np.zeros(16000)])
    print(hashlib.sha256(x.tobytes()).hexdigest(),Counter(g for _,_,g,_ in labels))
    with ThreadPoolExecutor(4) as pool:
        jobs=[(p,pool.submit(scores,(p,a))) for a in [x,x+100*rng.normal(size=len(x))] for p in paths]
        for p,job in jobs:
            r=job.result();ev=replay(p,r)
            assert ev==replay(stock,r) and all(v==b'd\0' for _,_,v in ev)
            times=[t*640+400 for t,_,_ in ev]
            hits=[(g,s) for a,b,g,s in labels if any(a<=t<b for t in times)]
            print(p.name,Counter(g for g,_ in hits),Counter(s for g,s in hits if g!='target'),len(ev)-len(hits))

if __name__=='__main__':main()
