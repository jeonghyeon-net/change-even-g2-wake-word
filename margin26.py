"""Multiple-instance training with no fixed detection time. Offline lab only."""
from fit26 import evaluate, Probe
from train26 import process, stock, mask, h, features, say, build, np, Path, tempfile, ThreadPoolExecutor
import json, subprocess, hashlib


def fit():
    d = np.load('/tmp/g2train26.npz')
    x = d['x'] * mask[:, 0]
    pos, neg = [], []
    i = 0
    for text, length in d['groups']:
        j = i + int(length)
        if text == '고래야':
            pos.append(x[j-17:j])
            neg.append(x[i:j-17])
        else:
            neg.append(x[i:j])
        i = j
    assert i == len(x)
    pos, neg = np.stack(pos), np.vstack(neg)
    best = -np.inf
    for delay in range(1, 17, 2):
        w = pos[:, -delay].mean(0) - neg.mean(0)
        w = 25*w/np.abs(w).max()
        avg = np.zeros_like(w)
        for t in range(600):
            idx = (pos @ w).argmax(1)
            selected = pos[np.arange(len(pos)), idx]
            top, low = selected @ w, neg @ w
            temp = .12 * (.015/.12)**(t/600)
            a = np.exp((top.min()-top)/temp)
            b = np.exp((low-low.max())/temp)
            grad = (a/a.sum()) @ selected - (b/b.sum()) @ neg
            avg = .9*avg + .1*grad
            w = np.clip(w + (4-3.8*t/600)*avg/(abs(avg).max()+1e-10), -127, 127)
            if t % 10 == 9:
                q = np.rint(w)
                peaks = (pos @ q).max(1)
                ceiling = (neg @ q).max()
                gap = peaks.min()-ceiling
                if gap > best:
                    best, chosen, cutoff = gap, q.copy(), ceiling + .55*gap
    a = np.zeros((128,2)); a[:,0] = chosen
    print('training margin',best,'positive',sum((pos@chosen).max(1)>cutoff),'negative frames',sum(neg@chosen>cutoff),flush=True)
    return np.array([.273-cutoff,-10],'<f2').tobytes()+h[4:516]+(a[mask]+127).astype('u1').tobytes()


def training(path):
    clips = []
    for voice in ('ko','ko+m1','ko+f1','ko+m2'):
        for rate in (135,175):
            for text in ('고래야','오래야','고래야','그래야','거래야','Hey Even','Hi Even'):
                clips.append(features(say('en-us' if text.isascii() else voice,text,rate)))
    w = np.vstack(clips)
    d = np.load('/tmp/g2train26.npz')
    assert np.array_equal([len(u) for u in clips],d['groups'][:,1].astype(int))
    with tempfile.TemporaryDirectory() as t:
        exe = build(Path(t));dest=Path(t)/'out'
        subprocess.run([exe,path.resolve(),dest],input=w.tobytes(),timeout=90,check=True)
        y = np.fromfile(dest,'<f4').reshape(len(w),256)[:,:2]
        probe=Probe(path);i=0;counts={}
        for (text,_),clip in zip(d['groups'],clips):
            calls = [ev for row in y[i:i+len(clip)] for ev in probe.step(row)]
            counts[str(text)] = counts.get(str(text),0)+int(bool(calls))
            i += len(clip)
        print('C-model training replay',counts,flush=True)

if __name__=='__main__':
    raw=stock.read_bytes();assert process(raw,process(raw))==raw
    trial=process(raw,fit());path=Path('LAB_ONLY_margin26.fwpk.test');path.write_bytes(trial)
    assert path.read_bytes()==trial
    offset=raw.index(h)
    allowed=set(range(44,48))|set(range(offset,offset+4))|set(range(offset+516,offset+766))
    diff={i for i,(a,b) in enumerate(zip(raw,trial,strict=True)) if a!=b}
    assert diff<=allowed
    print(hashlib.sha256(trial).hexdigest(),len(diff),'changed bytes',flush=True)
    data=np.load('frozen20.npz');rng=np.random.default_rng(19)
    with ThreadPoolExecutor(3) as pool:
        tasks=[pool.submit(training,path)]
        for n in (0,100):
            audio=data['x']+n*rng.normal(size=len(data['x']))
            tasks.append(pool.submit(evaluate,(path,n,audio,json.loads(str(data['labels'])))))
        for task in tasks:task.result()
