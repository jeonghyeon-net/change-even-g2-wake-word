"""Host diagnostic. Fit only on training voices/speeds. No target patch."""
from audio_probe import say, windows, infer, build, np, tempfile, Path, tp
import hashlib

TRAIN=['고래야','그래야','고래','노래야','고래가','거래야','고양이','안녕하세요','헤이 이븐','하이 이븐','고려야','이거 뭐야']
TEST=TRAIN+['고래요','고래야말로','그거야','모래야','오래야','고래는','고라니','오늘 날씨','딥식쟝']

def samples(exe,train):
    for text in TRAIN if train else TEST:
        for rate in ([110,130,150,170,190,210] if train else [120,140,160,180,200]):
            x=say('ko',text,rate)
            yield (text,rate),infer(exe,windows(x))

def features(y):
    # Three leaky summaries and current probabilities. Accumulate one scalar per decay after projection on device.
    last=np.zeros((3,42));result=[]
    for row in y:
        last=last*np.array([.45,.8,.94])[:,None]+row
        result.append(np.r_[row,last.flatten()])
    return np.array(result)

def fit(data):
    # Match end portion of the positive utterance, not silence padding.
    X=[];Y=[]
    for (text,speed),y in data:
        last=np.where(y[:,41]<.80)[0]
        if text=='고래야' and not len(last):continue
        for i,x in enumerate(features(y)):
            if text=='고래야':
                if i not in (last[-1],last[-1]+1):continue
                X.extend([x]*60);Y.extend([1.]*60)
            else:X.append(x);Y.append(0.)
    X=np.array(X); w=np.linalg.solve(X.T@X+np.eye(X.shape[1])*1.5,X.T@Y)
    threshold=max(max(features(y)@w) for (text,_),y in data if text!='고래야')+.001
    return w,threshold

def report(data,w,t):
    errors=[];pos=[];neg=[];prefix=[]
    for (text,rate),y in data:
        score=max(features(y)@w)
        if text=='고래야말로':prefix.append(score>=t);continue
        (pos if text=='고래야' else neg).append(score>=t)
        if (score>=t)!=(text=='고래야'):errors.append((text,rate,round(float(score),3)))
    print('hits',int(sum(pos)),len(pos),'false calls',int(sum(neg)),len(neg),'prefix',int(sum(prefix)),len(prefix),'errors',errors)

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:
        exe=build(Path(td));train=list(samples(exe,True));w,t=fit(train)
        print('weights',hashlib.sha256(w.tobytes()).hexdigest(),'threshold',t,flush=True)
        report(train,w,t)
        test=list(samples(exe,False));report(test,w,t)
        np.savez(Path(td).parent/'g2posterior_round7.npz',w=w,t=t,**{f'{txt}_{rate}':y for (txt,rate),y in train+test})
