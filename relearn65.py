"""Offline label-only Hey Even readout experiment. No device or image export."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256

import numpy as np

from audio_probe import say
from g2lab.portable import process
from queue13 import batch, get
from stock64 import OFFSET, Probe, features, reference, run, stock
from stream27 import trace

TRAIN = ('m1', 'm2', 'm3', 'm5', 'f1', 'f2', 'f4', 'f5')
TEST = ('m4', 'm7', 'f3', '')
WORDS = (['Hey Even'] * 4 + ['Hi Even'] * 2 +
         ['Hey', 'Even', 'Hey Evan', 'Hey Eden', 'Hi Evan', 'Good evening',
          'Hey Stephen', 'How are you', 'What time is it', 'Let me know'])


def layout(head):
    mask = (np.frombuffer(head[4:516], '<u4')[:, None] & [128, 64]) != 0
    slots = np.nonzero(mask)[1]
    assert mask.shape == (128, 2) and mask.sum(0).tolist() == [125, 125]
    return mask[:, 0], np.flatnonzero(slots == 0) + 516


def replace(head, coeff, bias):
    _, positions = layout(head)
    assert coeff.shape == (125,) and np.array_equal(coeff, np.rint(coeff))
    assert coeff.min() >= -127 and coeff.max() <= 128
    new = np.frombuffer(head, 'u1').copy()
    new[:2] = np.array([bias], '<f2').view('u1')
    new[positions] = coeff + 127
    assert set(np.flatnonzero(new != np.frombuffer(head, 'u1'))) <= {0, 1, *positions}
    return new.tobytes()


def corpus(voices, seed):
    rng = np.random.default_rng(seed)
    streams, sources = [], set()
    for voice in voices:
        clips, labels = [np.zeros(25600)], []
        start = len(clips[0])
        for rate in (128, 150, 175, 198):
            for text in rng.permutation(WORDS):
                v = 'en-us' + ('+' + voice if voice else '')
                x = say(v, str(text), int(rate + rng.integers(-6, 7)))
                active = np.flatnonzero(abs(x) > 100)
                x = x[active[0]:active[-1]+1]
                sources.add(sha256(x.tobytes()).digest())
                x = x * rng.choice([.125, .5, 1.])
                end = start + len(x)
                labels.append((start, end, str(text)))
                gap = int(rng.integers(6600, 12100))
                clips.extend([x, np.zeros(gap)])
                start = end + gap
        pcm = np.concatenate(clips)
        for noise in (0, 10):
            w = features(pcm + noise * rng.normal(size=len(pcm)))
            streams.append((noise, w, labels))
    return streams, sources


def training_data(streams, zero_image, active):
    def extract(item):
        _, w, labels = item
        z = trace(w, image=zero_image)[:, active]
        times = np.arange(len(w))*640 + 2320
        allowed = np.zeros(len(w), dtype=bool)
        bags = []
        for start, end, text in labels:
            if text == 'Hey Even':
                pos = np.searchsorted(times, end) + np.arange(-6, 7)
                assert times[pos[0]] >= start and times[pos[-1]] < end+5600
                bags.append(z[pos])
                allowed |= (times >= start) & (times < end+5600)
        return np.stack(bags), z[~allowed]

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(extract, streams))
    return tuple(np.concatenate(group) for group in zip(*results))


def fit(pos, neg):
    # One positive interval per utterance, no per-frame targets or teacher scores.
    scale = 100.
    p, n = pos * scale, neg * scale
    diff = p.mean(axis=(0, 1)) - n.mean(axis=0)
    w = .3 * diff / abs(diff).max()
    b = -2.
    m, v = np.zeros(126), np.zeros(126)
    for step in range(1, 401):
        if step % 5 == 1:
            x = p[np.arange(len(p)), (p @ w).argmax(1)]
            hard = n[np.argpartition(n @ w, -512)[-512:]]
        a = np.minimum(x @ w + b - 2, 0) / len(x)
        c = 4 * np.maximum(hard @ w + b + 2, 0) / len(hard)
        grad = np.r_[a @ x + c @ hard + .002*w, a.sum() + c.sum()]
        m, v = .9*m + .1*grad, .999*v + .001*grad**2
        delta = (.04 - .035*step/400) * m/(1-.9**step) / (np.sqrt(v/(1-.999**step)) + 1e-8)
        w = np.clip(w-delta[:-1], -1.27, 1.28)
        b -= delta[-1]
    return np.rint(w*scale), float(np.float16(b))


def selected(rows, probe, code, adj):
    probe.reset()
    out = set()
    for i, row in enumerate(rows):
        candidates = probe.step(row, adjustment=adj)
        if candidates:
            _, value = batch(code, probe.raw, candidates)
            assert value in (100, 101)
            out.add((i, value))
    return out


def score(events, labels):
    hits, counts = set(), Counter()
    for i, keyword in sorted(events):
        t = i*640 + 2320
        matches = [(j, text) for j, (start, end, text) in enumerate(labels)
                   if start <= t < end+5600]
        assert len(matches) <= 1
        if not matches:
            counts['outside', keyword] += 1
            continue
        j, text = matches[0]
        if (j, keyword) in hits:
            counts['repeat', keyword] += 1
        else:
            hits.add((j, keyword))
            counts[text, keyword] += 1
    return hits, counts


def main():
    assert set(TRAIN).isdisjoint(TEST)
    image = reference()
    head = process(image)
    active, _ = layout(head)
    blank = replace(head, np.zeros(125), 0)
    zero_image = process(stock.read_bytes(), blank)
    train, seen = corpus(TRAIN, 6501)
    test, held = corpus(TEST, 6502)
    assert seen.isdisjoint(held)
    print('unique PCM before gain', len(seen), len(held))
    for name, streams in [('train', train), ('test', test)]:
        print(name, 'feature digest', sha256(b''.join(w.tobytes() for _, w, _ in streams)).hexdigest())
    pos, neg = training_data(train, zero_image, active)
    print('training', pos.shape, neg.shape)
    q, b = fit(pos, neg)
    new = replace(blank, q, b)
    assert new != head and new != blank and replace(new, np.zeros(125), 0) == blank
    trial = process(image, new)
    print('changed readout bytes', sum(a != b for a, b in zip(new, head)))
    probe, code = Probe(stock), get(stock)
    counts, pair = Counter(), Counter()

    def evaluate(item):
        return run((OFFSET, [image, trial], [item[1]]))

    with ThreadPoolExecutor(4) as pool:
        for (noise, w, labels), (before, after) in zip(test, pool.map(evaluate, test), strict=True):
            assert before[:, 1].tobytes() == after[:, 1].tobytes()
            counts[noise] += len(w)
            for adj in (0, 150):
                a, c = [selected(r, probe, code, adj) for r in (before, after)]
                for tag, events in [('stock', a), ('new', c)]:
                    _, totals = score(events, labels)
                    counts.update({(noise, adj, tag, key): val for key, val in totals.items()})
                aa, cc = [score(e, labels)[0] for e in (a, c)]
                for j, (_, _, text) in enumerate(labels):
                    if text == 'Hey Even':
                        pair[noise, adj, (j, 100) in aa, (j, 100) in cc] += 1
                for i, keyword in a & c:
                    pair[noise, adj, 'same tick', keyword] += 1
    print('counts', counts)
    print('pairs', pair)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
