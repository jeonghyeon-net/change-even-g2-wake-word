"""Train a stock-structure head on continuous sessions (corpus66 output).

Output 0 learns the keyword from labelled sessions. Output 1 either stays
stock (readout mode: shared layers frozen) or is distilled from the stock
output 1 on every window (full mode), so the second wake word keeps working.
Shared layers are pulled toward stock values. Offline only.
"""
import json
from pathlib import Path

import numpy as np

from head66 import EARLY, HISTORY, OUT, PROJ, Head
from event12 import Probe, stock as REPRESENTATIVE

HOP, SPAN = 640, 2320
THRESHOLD = (np.log(.568/.432), np.log(.461/.539))


def load(folder):
    fronts, labels, starts = [], [], []
    n = 0
    for p in sorted(Path(folder).glob('s*.npz'), key=lambda p: int(p.stem[1:])):
        with np.load(p) as d:
            f = d['front'].astype('f')
            fronts.append(f)
            labels.append(json.loads(str(d['labels'])))
            starts.append(n)
            n += len(f)
    return np.vstack(fronts), labels, np.array(starts), np.array([len(f) for f in fronts])


def ends(j):
    return HOP*j+SPAN


# Rhymes that differ from the keyword only in the first sound and are rare as
# standalone utterances: neither positive nor negative.
IGNORE = {'도래야', '모래야', '구래야', '놀래야', '고려야', '골라야', '오래야', '오래오래', '고르라고', '고래요'}


def spans(front, labels, starts, sizes, before=6, after=10, guard=1.5, ignore=IGNORE):
    """Positive bags (global window indices) and the negative pool for output 0."""
    bags, neg, kinds = [], [], []
    for lab, s0, n in zip(labels, starts, sizes):
        j = np.arange(n)
        e = ends(j)
        bad = np.zeros(len(j), bool)
        for a, b, kind, text in lab:
            if kind == 'keyword':
                first = int(np.ceil((b-SPAN)/HOP))          # first window ending at or after b
                k = first+np.arange(-before, after+1)
                if k[0] >= 0 and k[-1] < n:
                    bags.append(s0+k)
                bad |= (e > a) & (e < b+guard*16000)
            elif text in ignore:
                bad |= (e > a) & (e < b+.8*16000)
        neg.append(s0+j[~bad])
        # Kind of the latest utterance overlapping each negative window, for reporting.
        kind = np.full(len(j), 'silence', dtype=object)
        for a, b, k, _ in lab:
            kind[(e > a) & (e < b+.6*16000)] = k
        kinds.append(kind[~bad])
    return np.array(bags), np.concatenate(neg), np.concatenate(kinds)


def history(front, idx, first=None):
    """Front features of the last 11 windows. Rows before the stream start are zero and
    carry no early bias, as in the NPU at the start of a stream."""
    rows = idx[..., None]+np.arange(-HISTORY+1, 1)
    if first is None:
        return front[rows]
    valid = rows >= first[idx][..., None]
    fh = front[np.maximum(rows, 0)]*valid[..., None]
    return fh, valid


def forward(head, fh):
    valid = None
    if isinstance(fh, tuple):
        fh, valid = fh
    hist = fh@(head.E*EARLY)+head.B
    if valid is not None:
        hist = hist*valid[..., None]
    u = hist[:, -1]+np.einsum('ntc,tc->nc', hist, head.taps)
    v = u@(head.M*PROJ)+head.b
    z = np.where(v >= 0, 1.0507*v, 1.7581*np.expm1(np.minimum(v, 0)))
    return z@head.q*OUT+head.bias, (hist, u, v, z, valid)


def scores(head, front, idx, chunk=20000, first=None):
    return np.concatenate([forward(head, history(front, idx[i:i+chunk], first))[0] for i in range(0, len(idx), chunk)])


def grads(head, fh, cache, g):
    hist, u, v, z, valid = cache
    if isinstance(fh, tuple):
        fh = fh[0]
    gq = z.T@g*OUT
    gz = g@(head.q.T*OUT)
    gv = gz*np.where(v >= 0, 1.0507, 1.7581*np.exp(np.minimum(v, 0)))
    gM = u.T@gv*PROJ
    gu = gv@(head.M.T*PROJ)
    gtaps = np.einsum('nc,ntc->tc', gu, hist)
    gh = gu[:, None, :]*head.taps[None]
    gh[:, -1] += gu
    if valid is not None:
        gh = gh*valid[..., None]
    gE = np.einsum('ntf,ntc->fc', fh, gh)*EARLY
    return {'E': gE, 'taps': gtaps, 'M': gM, 'q': gq, 'bias': g.sum(0)}


def softplus(x):
    return np.logaddexp(0, x)


def sigmoid(x):
    return 1/(1+np.exp(-x))


def train(data, mode='full', steps=600, seed=0, lr=None, pos_margin=2.0, neg_margin=3.0,
          hard=4096, batch=8192, pull=None, q_decay=2e-4, distill=1.0, temperature=.5, log=print,
          pos_weight=4., neg_weight=1., hard_weight=1., init_bias=-2., quantize=True, start=None,
          monitor=None, every=50, objective='margin', rank_margin=4., rank_tau=1.):
    front, bags, neg, first = data['front'], data['bags'], data['neg'], data['first']
    stock_head = Head()
    teacher1 = data['teacher1']                     # stock output-1 logits on every global window
    head = Head() if start is None else start
    rng = np.random.default_rng(seed)
    q0 = np.zeros(128, 'f')
    q0[stock_head.q[:, 0] != 0] = 1                  # stock connectivity of output 0
    if start is None:
        head.q[:, 0] = rng.normal(0, 8, 128)*(stock_head.q[:, 0] != 0)
        head.bias[0] = init_bias
    limits = {'E': (-127, 128), 'M': (-128, 127), 'q': (-127, 128)}
    keys = ['q', 'bias'] if mode == 'readout' else ['E', 'taps', 'M', 'q', 'bias']
    lr = lr or {'E': .25, 'taps': .002, 'M': .25, 'q': .8, 'bias': .01}
    pull = pull or {'E': 2e-3, 'taps': 20., 'M': 2e-3}
    init = {k: getattr(stock_head, k).copy() for k in ['E', 'taps', 'M', 'q', 'bias']}
    m = {k: 0 for k in keys}
    v = {k: 0 for k in keys}
    hard_idx = rng.choice(neg, hard, replace=False)
    history_log = []
    for step in range(1, steps+1):
        qh = head.quantised() if quantize else head.clipped()
        if step % 25 == 1:
            s = scores(qh, front, neg, first=first)[:, 0]
            hard_idx = neg[np.argpartition(s, -hard)[-hard:]]
        rand = rng.choice(neg, batch, replace=False)
        bp = data.get('bag_w')
        bag = bags[rng.choice(len(bags), min(len(bags), 512), replace=False, p=None if bp is None else bp/bp.sum())]
        idx = np.concatenate([bag.ravel(), hard_idx, rand])
        fh = history(front, idx, first)
        s, cache = forward(qh, fh)
        g = np.zeros_like(s)
        nb = bag.size
        sb = s[:nb, 0].reshape(bag.shape)
        # smooth max over the bag
        w = np.exp((sb-sb.max(1, keepdims=True))/temperature)
        w /= w.sum(1, keepdims=True)
        smax = (w*sb).sum(1)
        gp = -sigmoid(pos_margin-smax)                # d softplus(margin - smax)
        g[:nb, 0] = pos_weight*(gp[:, None]*w).ravel()/len(bag)
        sn = s[nb:, 0]
        gn = sigmoid(sn+neg_margin)
        if objective == 'rank':
            # bias-free: every positive bag max must beat a soft max of the negatives by rank_margin
            a = sn/rank_tau
            wn = np.exp(a-a.max())
            wn /= wn.sum()
            soft = rank_tau*(np.log(np.exp(a-a.max()).mean())+a.max())
            r = sigmoid(rank_margin+soft-smax)
            g[:nb, 0] = pos_weight*(-(r/len(bag))[:, None]*w).ravel()
            g[nb:, 0] = pos_weight*r.mean()*wn
        else:
            weight = np.r_[np.full(hard, hard_weight/hard), np.full(batch, neg_weight/batch)]
            g[nb:, 0] = gn*weight
        if mode == 'full':
            t = teacher1[idx]
            g[:, 1] = distill*((sigmoid(s[:, 1])-sigmoid(t))+.05*(np.clip(s[:, 1], -8, 8)-np.clip(t, -8, 8)))/len(idx)
        grad = grads(qh, fh, cache, g)
        if objective == 'rank':
            grad['bias'] = grad['bias'].copy()
        grad['q'][:, 1] = 0 if mode == 'readout' else grad['q'][:, 1]
        if mode == 'readout':
            grad['bias'][1] = 0
        if objective == 'rank':
            grad['bias'][0] = 0
        grad['q'][:, 0] += q_decay*head.q[:, 0]
        for k in ('E', 'taps', 'M'):
            if k in keys:
                grad[k] += pull[k]*(getattr(head, k)-init[k])
        frac = 1-.9*step/steps
        for k in keys:
            m[k] = .9*m[k]+.1*grad[k]
            v[k] = .999*v[k]+.001*grad[k]**2
            mh = m[k]/(1-.9**step)
            vh = v[k]/(1-.999**step)
            p = getattr(head, k)
            p -= lr[k]*frac*mh/(np.sqrt(vh)+1e-8)
            if k == 'E':
                p *= head.Eon
            elif k == 'M':
                p *= head.Mon
            elif k == 'q':
                p *= (stock_head.q != 0)
            if k in limits:
                np.clip(p, *limits[k], out=p)
            if mode == 'readout' and k == 'q':
                p[:, 1] = stock_head.q[:, 1]
            if mode == 'readout' and k == 'bias':
                p[1] = stock_head.bias[1]
        if monitor is not None and (step % every == 0 or step == steps):
            monitor(step, head.quantised() if quantize else head.clipped())
        if step % 50 == 0 or step == steps:
            loss = (softplus(pos_margin-smax).mean(), float((gn > .5).mean()), float(smax.min()), float(sn.max()))
            log('step', step, 'bag<thr', int((smax < THRESHOLD[0]).sum()), len(bag), 'neg>thr', int((sn > THRESHOLD[0]).sum()),
                'loss', [round(float(x), 3) for x in loss], '|q0|', round(float(abs(np.rint(head.q[:, 0])).mean()), 1), flush=True)
    return head


def prepare(folder, before=6, after=10):
    front, labels, starts, sizes = load(folder)
    bags, neg, kinds = spans(front, labels, starts, sizes, before=before, after=after)
    first = np.concatenate([np.full(n, s, int) for s, n in zip(starts, sizes)])
    allidx = np.arange(len(front))
    teacher = scores(Head(), front, allidx, first=first).astype('f')
    return {'front': front, 'labels': labels, 'starts': starts, 'sizes': sizes,
            'bags': bags, 'neg': neg, 'kinds': kinds, 'teacher1': teacher[:, 1], 'teacher': teacher, 'first': first}


def decide(prob, adjustment=0):
    """Stock CPU decision per slot: pass when int(f32(p)*1000) exceeds 567 or 460,
    and no pass of the same slot in the previous nine windows. Matches event12.Probe."""
    v = np.int32(prob.astype(np.float32)*np.float32(1000))
    passed = v > (np.array([567, 460])+adjustment)
    ev = []
    for s in (0, 1):
        hit = np.flatnonzero(passed[:, s])
        ev += [(int(i), s) for i in hit[np.diff(hit, prepend=-10) >= 10]]
    return sorted(ev)


def decide_exact(prob, adjustment=0):
    p = Probe(REPRESENTATIVE)
    p.reset()
    return [(i, slot) for i, sc in enumerate(prob) for slot, _, _, _ in p.step(sc.astype('f'), adjustment=adjustment)]


def evaluate(head, data, accept_after=1.2):
    """Per-utterance outcomes with the stock decision on host probabilities."""
    front, labels, starts, sizes = data['front'], data['labels'], data['starts'], data['sizes']
    from collections import Counter
    out = Counter()
    for lab, s0, n in zip(labels, starts, sizes):
        idx = s0+np.arange(n)
        prob = sigmoid(scores(head, front, idx, first=data['first'])).astype('f')
        ev = decide(prob)
        used = set()
        for a, b, kind, text in lab:
            for slot in (0, 1):
                hit = [k for k, (i, s) in enumerate(ev) if s == slot and a < ends(i) < b+accept_after*16000]
                if hit:
                    used.update(hit)
                    out[kind, text if kind == 'stock' else '', slot] += 1
            out['count', kind, text if kind == 'stock' else ''] += 1
        out['minutes'] += n*HOP/16000/60
        for k, (i, s) in enumerate(ev):
            if k not in used:
                out['unattributed', s] += 1
    return out


def merge(*parts):
    """Concatenate prepared sets; window indices are shifted to the merged front."""
    out = {'front': [], 'labels': [], 'starts': [], 'sizes': [], 'bags': [], 'neg': [], 'kinds': [],
           'teacher1': [], 'teacher': [], 'first': []}
    base = 0
    for d in parts:
        out['front'].append(d['front'])
        out['labels'] += d['labels']
        out['starts'].append(d['starts']+base)
        out['sizes'].append(d['sizes'])
        if len(d['bags']):
            out['bags'].append(d['bags']+base)
        out['neg'].append(d['neg']+base)
        out['kinds'].append(d['kinds'])
        out['teacher1'].append(d['teacher1'])
        out['teacher'].append(d['teacher'])
        out['first'].append(d['first']+base)
        base += len(d['front'])
    return {k: (v if k == 'labels' else np.concatenate(v)) for k, v in out.items()}


def calibrate(head, data, target=2e-4, threshold=THRESHOLD[0]):
    """Set the output-0 bias so that at most `target` of the negative windows pass."""
    s = scores(head, data['front'], data['neg'], first=data['first'])[:, 0]-head.bias[0]
    k = max(1, int(target*len(s)))
    edge = np.partition(s, -k)[-k]
    h = Head.__new__(Head)
    h.__dict__.update(head.__dict__)
    h.bias = head.bias.copy()
    h.bias[0] = threshold-edge-1e-3
    return h
