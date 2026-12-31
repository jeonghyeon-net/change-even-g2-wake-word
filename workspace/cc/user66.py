"""Private: sessions from the user's own calls (positives), truncated calls (near negatives),
room tone between calls, and real read Korean speech. Offline only."""
from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
import sys, json, hashlib
sys.path.insert(0, str(CODE/'cc')); sys.path.insert(0, str(REPO))
from pathlib import Path
import numpy as np
import multiprocessing as mp
from common import load_m4a, rms10, ranges
import corpus66 as c
from projection30 import capture
from event12 import stock as REP
from stock23 import features
FLEURS = Path(str(FLEURS))

def calls():
    """13 (name, clip, start, end) with the active span located by energy."""
    out = []
    x = load_m4a('음성 261231_150250.m4a'); r = rms10(x)
    peaks = ranges(r, 500); assert len(peaks) == 11
    for k, (a, b) in enumerate(peaks):
        out.append((f'rec2_{k}', x, a, b))
    for name, tag in (('고래야.m4a', 'rec1'), ('고래야라고.m4a', 'rec3')):
        y = load_m4a(name); g = ranges(rms10(y), 250); out.append((tag, y, g[0][0], g[-1][1]))
    if CASUAL:
        y = load_m4a('안됨 이거.m4a'); g = ranges(rms10(y), 250); out.append(('rec4', y, g[0][0], g[0][1]))
    clips = []
    for tag, x, a, b in out:
        lo, hi = max(0, (a-5)*160), min(len(x), (b+5)*160)
        clips.append((tag, x[lo:hi].copy()))
    # room tone: rec2 regions far from any energy segment
    x = out[0][1]; seg = ranges(rms10(x), 250); quiet = []; prev = 0
    for a, b in seg:
        if a*160-prev > 8000: quiet.append(x[prev+1600:a*160-1600])
        prev = b*160
    return clips, [q for q in quiet if len(q) > 3200]

HELD = {'rec2_8', 'rec2_9', 'rec2_10', 'rec3'}
CASUAL = False

def session(seed, pos, tone, real, ambient, length=60.):
    rng = np.random.default_rng(seed); n = int(length*16000)
    speech = np.zeros(n); labels = []
    t = int(rng.uniform(.4, 1.5)*16000)
    while t < n-16000:
        u = rng.random()
        if u < .38:
            tag, x = pos[rng.integers(len(pos))] if not (CASUAL and rng.random() < .3) else [p for p in pos if p[0] == 'rec4'][0]
            kind = 'keyword'
            lo, hi = (.88, 1.12) if not CASUAL else (.85, 1.3)
            x = np.interp(np.arange(0, len(x), rng.uniform(lo, hi)), np.arange(len(x)), x)
            if CASUAL and rng.random() < .5:   # low effort: softer, duller, quieter
                f = np.fft.rfftfreq(len(x), 1/16000)
                x = np.fft.irfft(np.fft.rfft(x)/np.sqrt(1+(f/rng.uniform(1500, 3500))**2), len(x))
                x *= 10**rng.uniform(-.6, 0)
        elif u < .55:
            tag, x = pos[rng.integers(len(pos))]; kind = 'near'
            x = x[:int(len(x)*rng.uniform(.30, .50))]
        else:
            x = real[rng.integers(len(real))]; kind = 'real'; tag = ''
            a = np.flatnonzero(abs(x) > .03*abs(x).max()); x = x[a[0]:a[-1]+1]
            if len(x) > 6*16000:
                s0 = rng.integers(len(x)-6*16000); x = x[s0:s0+6*16000]
        x = x/abs(x).max()*10**rng.uniform(-.3, .3)*(10**rng.uniform(-.5, 0) if kind == 'keyword' and CASUAL and tag == 'rec4' else 1)
        if t+len(x) >= n: break
        speech[t:t+len(x)] += x
        a = np.flatnonzero(abs(x) > .05)
        labels.append((t+int(a[0]), t+int(a[-1])+1, kind, tag))
        t += len(x)+int(rng.uniform(.3, 2.2)*16000)
    rir = c.room(rng)
    if rir is not None: speech = np.convolve(speech, rir)[:n]
    speech = np.fft.irfft(np.fft.rfft(speech)*c.microphone(rng, n), n)
    level = 10**rng.uniform(np.log10(80), np.log10(26000)); speech *= level/max(1e-9, abs(speech).max())
    tt = np.concatenate([tone[i] for i in rng.integers(len(tone), size=60)])
    tt = np.resize(tt, n)*level/12000*10**rng.uniform(-.5, .5)
    bg = 0
    if rng.random() < .35:
        bg = np.concatenate([ambient[i] for i in rng.integers(len(ambient), size=n//len(ambient[0])+1)])[:n]
        bg = bg*10**rng.uniform(-2.2, -.7)*level/max(1, np.percentile(abs(bg), 99.5))
    floor = rng.normal(size=n)*10**rng.uniform(0, .6)
    return np.rint(speech+tt+bg+floor).clip(-32767, 32767), labels

G = {}
def job(args):
    seed, out = args
    path = Path(out)/f's{seed}.npz'
    if path.exists(): return
    pcm, labels = session(seed, G['pos'], G['tone'], G['real'], G['amb'])
    w = features(pcm); front = capture(w, REP.read_bytes(), early=True)[0].astype('<f2')
    np.savez(path, w=w, front=front, labels=json.dumps(labels), sha=hashlib.sha256(pcm.tobytes()).hexdigest())

def build(out, which, seeds, realdir, ambfolds, workers=16):
    clips, tone = calls()
    G['pos'] = [(t, x) for t, x in clips if (t in HELD) == (which == 'held') or which == 'all']
    G['tone'] = tone
    G['real'] = [c.decode(f) for f in sorted((FLEURS/realdir).glob('*.wav'))[:120]]
    G['amb'] = np.vstack([np.load(f'{WORK}/esc8_{k}.npz')['a'] for k in ambfolds]).astype(float)
    Path(out).mkdir(exist_ok=True)
    with mp.get_context('fork').Pool(workers) as pool:
        pool.map(job, [(s, out) for s in seeds])
    print(out, 'positives', [t for t, _ in G['pos']], 'tone pieces', len(tone), flush=True)

if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'casual':
    CASUAL = True
    C = str(CC)
    build(C+'/user_cas', 'all', range(3300, 3400), 'dev', (1, 2, 3, 4))
    build(C+'/user_cas_ho', 'all', range(9300, 9320), 'test', (5,))
elif __name__ == '__main__':
    C = str(CC)
    build(C+'/user_tr', 'train', range(3000, 3060), 'dev', (1, 2, 3, 4))
    build(C+'/user_ho', 'held', range(9000, 9020), 'test', (5,))
    build(C+'/user_all', 'all', range(3100, 3180), 'dev', (1, 2, 3, 4))
