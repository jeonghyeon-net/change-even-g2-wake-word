from data31 import corpus,features,stock,process,np,ThreadPoolExecutor,capture


def main():
    raw=stock.read_bytes();assert process(raw,process(raw))==raw
    rng=np.random.default_rng(34);batch=[]
    for j,v in enumerate(('ko','ko+m1','ko+f1','ko+m2','ko+f2','ko+f4')):
        pcm,labels=corpus([v],[116,139,165,181,193],['지금 몇 시야','오늘 날씨 알려줘','오래야','거래야','고래가','노래야','시간 좀 알려줘','안녕하세요'],340+j)
        for n in (0,100):batch.append((features(pcm+n*rng.normal(size=len(pcm))),labels))
    with ThreadPoolExecutor(12) as pool:
        for j,(x,z) in enumerate(pool.map(lambda t:capture(t[0],raw,True),batch)):
            v=z[:,:64];assert np.array_equal(v[:-1],z[1:,64:])
            pos=[];neg=[]
            for i,k,_,_,_,g in batch[j][1]:
                if g=='target':pos.append(i+np.arange(5,11))
                else:neg.extend(range(max(0,i-3),min(len(v),k-3)))
            np.savez('/tmp/g2time34_%d.npz'%j,v=v,pos=pos,neg=neg)
            print(j,len(v),len(pos),flush=True)
if __name__=='__main__':main()
