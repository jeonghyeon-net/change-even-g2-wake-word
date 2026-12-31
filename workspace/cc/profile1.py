"""Robustness profile: stock Hey/Hi Even vs personalized 고래야 under identical perturbations."""
from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
import sys; sys.path.insert(0, str(CODE/'cc'))
from common import *
from audio_probe import say

def trim(x, thr=100):
    a = np.flatnonzero(abs(x) > thr); return x[a[0]:a[-1]+1]

def norm(x, peak=12000.):
    return x * (peak/abs(x).max())

def english():
    out = []
    for v in ['m1','m2','m3','m4','m5','m6','m7','f1','f2','f3','f4','f5']:
        for rate in (130, 160, 190):
            for word, slot in (('Hey Even',0), ('Hi Even',1)):
                out.append((f'{word}/{v}/{rate}', slot, norm(trim(say('en-us+'+v, word, rate)))))
    return out

def korean_syn():
    out = []
    for v in ['', '+m1','+m2','+m3','+m4','+m5','+f1','+f2','+f3','+f4']:
        for rate in (130, 160, 190):
            out.append((f'syn/{v}/{rate}', 0, norm(trim(say('ko'+v, '고래야', rate)))))
    return out

def korean_real():
    # keep guards: real calls include their own lead/trail; normalize peak
    return [(n, 0, norm(x)) for n, x in user_calls()]

rng = np.random.default_rng(65001)
BASE_NOISE = rng.normal(size=16000*12)

def stream(utt, pre=1.0, gain=1., noise=0., tilt=None):
    x = utt
    if tilt == 'hp':   x = np.convolve(x, [1, -0.9])[:len(x)]; x = norm(x, abs(utt).max())
    if tilt == 'lp':   x = np.convolve(x, 0.3*0.7**np.arange(48))[:len(x)]; x = norm(x, abs(utt).max())
    lead = int(pre*16000)
    pcm = np.concatenate([np.zeros(lead), x, np.zeros(16000)]) * gain
    pcm = pcm + noise*BASE_NOISE[:len(pcm)] + 2*BASE_NOISE[-len(pcm):]   # tiny floor so log isn't flat
    return pcm.clip(-32767, 32767), lead, lead+len(x)

CONDS = [('base', {}),
         *[(f'gain{g}', {'gain': g}) for g in (4, .25, 1/16, 1/64, 1/256)],
         *[(f'pre{p}', {'pre': p}) for p in (0.2, 4.0)],
         *[(f'noise{n}', {'noise': n}) for n in (30, 100, 300)],
         ('tilt_hp', {'tilt': 'hp'}), ('tilt_lp', {'tilt': 'lp'})]
DELAYS = [-160, -80, 0, 40, 80, 120]   # ms relative to onset; fresh NPU start, real history

def build_inputs(items):
    inputs, meta = [], []
    for name, slot, utt in items:
        for cname, kw in CONDS:
            pcm, a, b = stream(utt, **kw)
            inputs.append(features(pcm)); meta.append((name, slot, cname, a, b, 0))
        pcm, a, b = stream(utt, pre=1.0)
        w = features(pcm)
        for d in DELAYS:
            # first window whose newest 4 frames start at/after onset+d
            j = max(0, int(np.ceil((a + d*16 - 1440) / 640)))
            for hist in ('real', 'zero'):
                z = w[j:].copy()
                if hist == 'zero':
                    for m in range(3): z[m, :9-4*m] = 0
                inputs.append(z); meta.append((name, slot, f'start{d:+d}_{hist}', a, b, j))
    return inputs, meta

def evaluate(model, items, adj=0):
    inputs, meta = build_inputs(items)
    rows = scores(model, inputs, workers=12)
    hit = Counter(); tot = Counter(); extra = Counter()
    for (name, slot, cname, a, b, j), r in zip(meta, rows):
        ev = events(r, adj)
        t = [((i+j)*640 + 2320, s) for i, s in ev]
        ok = any(a <= tt < b + 5600 and s == slot for tt, s in t)
        hit[cname] += ok; tot[cname] += 1
        extra[cname] += sum(1 for tt, s in t if not (a <= tt < b + 5600))
    return hit, tot, extra

if __name__ == '__main__':
    t0 = time.time()
    en, ks, kr = english(), korean_syn(), korean_real()
    print('items', len(en), len(ks), len(kr), flush=True)
    order = [c for c, _ in CONDS] + [f'start{d:+d}_{h}' for d in DELAYS for h in ('real','zero')]
    results = {}
    for model, sets in [('stock', [('EN-hey', [i for i in en if i[1]==0]), ('EN-hi', [i for i in en if i[1]==1])]),
                        *[(m, [('KO-real', kr), ('KO-syn', ks)]) for m in ('v8','v9','F','H')]]:
        for sname, items in sets:
            h, t, e = evaluate(model, items)
            results[model, sname] = (h, t, e)
            print(model, sname, 'done', round(time.time()-t0), flush=True)
    cols = list(results)
    print('\ncondition'.ljust(22) + ''.join(f'{m}:{s}'.rjust(14) for m, s in cols))
    for c in order:
        print(c.ljust(22) + ''.join(f'{results[k][0][c]}/{results[k][1][c]}'.rjust(14) for k in cols))
    print('extra'.ljust(22) + ''.join(str(sum(results[k][2].values())).rjust(14) for k in cols))
