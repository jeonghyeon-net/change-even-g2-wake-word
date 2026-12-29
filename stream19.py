"""Continuous synthetic speech vs isolated replay on identical 40ms grid."""
from compare18 import new,root,np,windows,say,compile_target,Probe,execute,get,c,tempfile,Path,hashlib
from collections import Counter

def corpus():
    chunks=[];labels=[];start=0
    for voice in ('ko','ko+m3','ko+f3','ko+m5','ko+f5','ko+m6','ko+m7'):
        for speed in (125,155,185):
            for text in ('오늘 날씨 알려줘','고래야','그래야','Hey Even','오래야','고래야','지금 몇 시야','Hi Even','거래야','헤이 이븐','하이 이븐','고래야','고래가 바다에서 헤엄쳐'):
                x=say('en-us' if text.isascii() else voice,text,speed)[6400:-6400]
                ix=np.flatnonzero(abs(x)>100);x=x[ix[0]:ix[-1]+1];x=np.pad(x,(0,3200+(-len(x))%640))
                group='target' if text=='고래야' else 'even' if text.isascii() or '이븐' in text else 'other'
                labels.append((start,start+len(x)//640,voice,speed,text,group));start+=len(x)//640;chunks.append(x)
    return np.concatenate(chunks),labels

def replay(fn,x,tick):
    # 400 ms of silence before and after. Tick discontinuity resets detector.
    p=Probe(new);queue=get(new);events=[];scores=[];s=c.c_int()
    for i,row in enumerate(windows(np.pad(x,6400))):
        hit=fn(tick+i,row.ctypes.data,c.byref(s));assert hit==int(s.value>=19378);scores.append(s.value)
        ev=p.step([hit,0]);time=i-7 # window ends 5ms after this 40ms grid point
        if ev:
            assert len(ev)==1 and execute(queue,p.raw,ev[0])==100
            events.append(time)
    return events,np.array(scores)

def main():
    assert hashlib.sha256(new.read_bytes()).hexdigest().startswith('9bb9915dc3b0')
    x,labels=corpus();print('PCM',hashlib.sha256(x.tobytes()).hexdigest(),'seconds',len(x)/16000)
    with tempfile.TemporaryDirectory() as d:
        fn=compile_target(Path(d),new,'candidate17.npz');rng=np.random.default_rng(19)
        for noise in (0,100):
            audio=x+noise*rng.normal(size=len(x));events,scores=replay(fn,audio,0)
            totals=Counter();isolated=Counter();stream=Counter();diff=Counter();duplicates=0
            for j,(a,b,v,s,text,g) in enumerate(labels):
                e,ref=replay(fn,audio[a*640:b*640],100000+j*1000)
                single=[t for t in e if 0<=t<b-a];seq=[t for t in events if a<=t<b]
                totals[g]+=1;isolated[g]+=bool(single);stream[g]+=bool(seq);duplicates+=max(0,len(seq)-1)
                if bool(single)!=bool(seq):diff[g]+=1
                # Once the 85-frame history lies wholly inside the segment the raw scores must match.
                if b-a>22:assert np.array_equal(scores[a+29:b+7],ref[29:b-a+7])
            print('noise',noise,'windows',len(scores),'total',totals,'isolated',isolated,'stream',stream,'changed',diff,'duplicates',duplicates,'out of bounds',[t for t in events if not 0<=t<len(x)//640])
            print('non-target events',[(v,s,text) for a,b,v,s,text,g in labels if g!='target' and any(a<=t<b for t in events)][:12])
if __name__=='__main__':main()
