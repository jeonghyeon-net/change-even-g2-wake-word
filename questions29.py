"""Train with question negatives. Compare against short28 on two PCM sets."""
from stream27 import verify, trace, say, features, np, ThreadPoolExecutor, process, stock, h, mask, Path
from fit27 import optimize
from dual28 import evaluate
import json, hashlib


def corpus(voices, rates, extra, seed):
    rng=np.random.default_rng(seed); clips=[]; labels=[]; i=0
    for voice in voices:
        for rate in rates:
            for s in rng.permutation(['고래야']*4+['Hey Even','Hi Even','그래야','오래야','거래야']+extra):
                x=say('en-us' if s.isascii() else voice,str(s),rate)
                idx=np.flatnonzero(abs(x)>100);x=x[idx[0]:idx[-1]+1]
                x=np.pad(x,(0,3200+(-len(x))%640));clips.append(x)
                group='target' if s=='고래야' else 'even' if s.isascii() else 'other'
                labels.append((i,i+len(x)//640,voice,rate,str(s),group));i+=len(x)//640
    return np.concatenate(clips),labels


def prepare():
    verify();rng=np.random.default_rng(29);batch=[]
    for j,v in enumerate(('ko','ko+m1','ko+f1','ko+m2','ko+f2','ko+f4')):
        pcm,labels=corpus([v],[116,139,165,190],['지금 몇 시야','오늘 날씨 알려줘','내일 비가 올까','전화 걸어줘','고래가','노래야','시간 좀 알려줘','안녕하세요'],290+j)
        for n in (0,100):batch.append((features(pcm+n*rng.normal(size=len(pcm))),[(i,k,g=='target') for i,k,_,_,_,g in labels]))
    with ThreadPoolExecutor(12) as pool:
        for j,x in enumerate(pool.map(trace,[b[0] for b in batch])):
            np.savez('/tmp/g2stream27_%d.npz'%(24+j),x=x,labels=batch[j][1])
    pcm,labels=corpus(['ko+m4','ko+f5'],[132,174],['알람 꺼줘','내일 일정 보여줘','몇 시에 출발해','밖에 비 와','물 한 잔 마시자','고래를 보러 가자'],299)
    np.savez('/tmp/questions29.npz',x=pcm,labels=json.dumps(labels))
    print('prepared',len(batch),len(labels),flush=True)


def run():
    raw=stock.read_bytes();assert process(raw,process(raw))==raw
    with ThreadPoolExecutor(8) as pool:
        runs=list(pool.map(lambda d:optimize(d,24),range(1,17,2)))
    _,hits,false,limit,q=max(runs,key=lambda r:r[0]);a=np.zeros((128,2));a[:,0]=q
    head=np.array([.273-limit,-10],'<f2').tobytes()+h[4:516]+(a[mask]+127).astype('u1').tobytes()
    print('validation',hits,false,flush=True);tasks=[]
    for tag,layer in [('short28',Path('patches/short28.raw').read_bytes()),('questions29',head)]:
        trial=process(raw,layer);path=Path('LAB_ONLY_'+tag+'.fwpk.test')
        if not path.exists():path.write_bytes(trial)
        assert path.read_bytes()==trial
        offset=raw.index(h);allowed=set(range(44,48))|set(range(offset,offset+4))|set(range(offset+516,offset+766))
        diff={i for i,(x,y) in enumerate(zip(raw,trial,strict=True)) if x!=y};assert diff<=allowed
        print(tag,hashlib.sha256(trial).hexdigest(),len(diff),flush=True)
        for file,seed in [('/tmp/questions29.npz',292),('frozen20.npz',19)]:
            with np.load(file) as d:
                rng=np.random.default_rng(seed);x=d['x']
                if seed==19:assert hashlib.sha256(x.tobytes()).hexdigest()=='449d1e6f7f9608f07e531efc98eca22b231427642dd8aae4c2f6419a47c8d2b2'
                for n in (0,100):tasks.append((path,(file,n),x+n*rng.normal(size=len(x)),json.loads(str(d['labels']))))
    with ThreadPoolExecutor(8) as pool:list(pool.map(evaluate,tasks))
if __name__=='__main__':prepare();run()
