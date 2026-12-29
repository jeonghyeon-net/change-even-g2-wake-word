from projection30 import capture,features,say,stock,process,np
from concurrent.futures import ThreadPoolExecutor
import train34


def main(early=False,tail=False,daily=False):
    assert not daily or tail
    assert not tail or early
    raw=stock.read_bytes();assert process(raw,process(raw))==raw
    rng=np.random.default_rng(37);batch=[]
    texts=['고래야']*6+['오래야','거래야','그래야','고래가','고래','노래야','헤이 이븐','하이 이븐','Hey Even','Hi Even','불 꺼줘','몇 시야']
    if tail:texts+=['지금 몇 시야','오늘 날씨 알려줘','물 한 잔 마시자','고래를 보러 가자','불 좀 꺼 줘','전화 걸어줘']
    if daily:
        texts=[t for t in texts if t not in ('오래야','그래야','거래야','노래야')]
        texts+=['불 좀 꺼 줘','불 좀 켜 줘','조명 꺼 줘','음악 틀어 줘','몇 분 남았어','잘 잤어','거기 어디야','시간 알려 줘']
    for voice in ('ko','ko+m1','ko+f1','ko+m2','ko+f2','ko+f4'):
        chunks=[];pos=[];neg=[];start=0
        for speed in (119,141,159,179,196):
            for text in rng.permutation(texts):
                a=say('en-us' if text.isascii() else voice,str(text),speed)
                u=np.flatnonzero(abs(a)>100);a=a[u[0]:u[-1]+1]
                gap=int(rng.choice([3200,6400,12800,24000]))+int(rng.integers(640))
                chunks.append(np.pad(a,(gap,0)));end=start+gap+len(a)
                onset=(start+gap)//640
                if text=='고래야':pos.append(onset+np.arange(5,11))
                elif tail:neg.extend(range(max(0,onset-3),end//640+1))
                else:neg.extend(range(max(0,onset-5),end//640-3))
                start=end
        if tail:assert not set(neg).intersection(np.ravel(pos))
        pcm=np.pad(np.concatenate(chunks),(0,16000))
        for n in (0,100):batch.append((features(pcm+n*rng.normal(size=len(pcm))),pos,neg))
    prefix='/tmp/g2early40_' if early else '/tmp/g2solo37_'
    if tail:prefix='/tmp/g2tail42_'
    if daily:prefix='/tmp/g2daily44_'
    with ThreadPoolExecutor(12) as pool:
        if early:
            for j,(x,_) in enumerate(pool.map(lambda t:capture(t[0],raw,early=True),batch)):
                np.savez(prefix+str(j)+'.npz',v=np.c_[x,np.ones(len(x))],pos=batch[j][1],neg=batch[j][2])
            return
        for j,(_,z) in enumerate(pool.map(lambda t:capture(t[0],raw,True),batch)):
            assert np.array_equal(z[:-1,:64],z[1:,64:])
            np.savez(prefix+str(j)+'.npz',v=z[:,:64],pos=batch[j][1],neg=batch[j][2])
    train34.main(prefix)

if __name__=='__main__':main()
