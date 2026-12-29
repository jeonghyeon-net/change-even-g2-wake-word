from questions29 import corpus,features,stock,process,np,ThreadPoolExecutor
from projection30 import capture


def main(fast=False):
    raw=stock.read_bytes();assert process(raw,process(raw))==raw
    rng=np.random.default_rng(31);batch=[]
    for j,v in enumerate(('ko','ko+m1','ko+f1','ko+m2','ko+f2','ko+f4')):
        if fast:
            pcm,labels=corpus([v],[171,181,189,199],['오래야','거래야']*2+['고래야','그래야','고래가','노래야'],320+j)
        else:
            pcm,labels=corpus([v],[116,139,165,190],['지금 몇 시야','오늘 날씨 알려줘','내일 비가 올까','전화 걸어줘','고래가','노래야','시간 좀 알려줘','안녕하세요'],310+j)
        for n in (0,100):batch.append((features(pcm+n*rng.normal(size=len(pcm))),labels))
    with ThreadPoolExecutor(12) as pool:
        for j,(x,_) in enumerate(pool.map(lambda t:capture(t[0],raw),batch)):
            pos=[];neg=[]
            for i,k,_,_,_,g in batch[j][1]:
                block=x[max(0,i-3):k-3]
                if g=='target':
                    end=block[-15:];pos.append(np.pad(end,((15-len(end),0),(0,0)),mode='edge'))
                else:neg.append(block)
            np.savez('/tmp/g2proj31_%d.npz'%(j+12*fast),pos=pos,neg=np.vstack(neg))
            print(j,len(x),len(pos),flush=True)
if __name__=='__main__':main()
