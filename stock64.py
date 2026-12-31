"""Stock-only acoustic controls; no device access or persistent image output."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import argparse
import json
from pathlib import Path

import numpy as np

from event12 import Probe, stock
from g2lab import evenota, portable
from releases46 import run
from stock23 import features

OFFSET = 0x1964c
ENGLISH = ('Hey Even', 'Hi Even')


def reference():
    ota = Path('firmware/2.5.1.12.bin').read_bytes()
    assert sha256(ota).hexdigest() == '1d839251ef2e765e5a67c6316e7154860a2c60978ef3fa3710488d1a2c5ba5ce'
    image = evenota.extract(ota, portable.KEY)
    container, p = portable.locate(image)
    assert container.by_type(2).offset + p - portable.CMD == OFFSET
    # The trace helper and CPU probe use the earlier representative image.
    old = stock.read_bytes()
    for start, size in ((0, portable.TOTAL), (-256, 176)):
        assert image[OFFSET+start:][:size] == old[0x18d90+start:][:size]
    return image


def frozen():
    with np.load('frozen20.npz', allow_pickle=False) as data:
        pcm, text = data['x'], str(data['labels'])
    assert sha256(pcm.tobytes()).hexdigest() == '449d1e6f7f9608f07e531efc98eca22b231427642dd8aae4c2f6419a47c8d2b2'
    assert sha256(text.encode()).hexdigest() == '05cdeea0ea501b7a4b217e0b5e03bf471ab03a392084ecc2f751aba3023e05d9'
    labels = json.loads(text)
    assert all(a[1] == b[0] for a, b in zip(labels, labels[1:]))
    assert labels[0][0] == 0 and labels[-1][1]*640 == len(pcm)
    return pcm, labels


def perturbations(pcm, labels):
    yield 'clean', pcm
    # Match the noise draw in integrated63, including the first clean draw.
    rng = np.random.default_rng(19)
    rng.normal(size=len(pcm))
    noise = rng.normal(size=len(pcm))
    for level in (10, 30, 100):
        yield f'noise{level}', pcm + noise*level
    # Split the same perturbation by the annotated active span, not sample value.
    inside = np.zeros(len(pcm), dtype=bool)
    for a, b, *_ in labels:
        active = np.flatnonzero(abs(pcm[a*640:b*640]) > 100)
        inside[a*640+active[0]:a*640+active[-1]+1] = True
    yield 'inside10', pcm + noise*10*inside
    yield 'outside10', pcm + noise*10*~inside
    for gain in (.25, .0625):
        yield f'gain{gain}', pcm*gain
    # Remove each quarter of the active span, not an assumed phoneme.
    for q in range(4):
        y = pcm.copy()
        for a, b, _, _, word, _ in labels:
            if word not in ENGLISH:
                continue
            clip = y[a*640:b*640]
            active = np.flatnonzero(abs(clip) > 100)
            edges = np.linspace(active[0], active[-1]+1, 5, dtype=int)
            i, j = edges[q:q+2]
            fade = np.linspace(1, 0, 80)
            assert j-i > 160
            clip[i:i+80] *= fade
            clip[i+80:j-80] = 0
            clip[j-80:j] *= fade[::-1]
        yield f'mute{q+1}', y


def decisions(probe, rows, adjustment=0):
    probe.reset()
    return [(i, slot) for i, scores in enumerate(rows)
            for slot, _, _, _ in probe.step(scores, adjustment=adjustment)]


def summarize(labels, events):
    ends = np.array([b for _, b, *_ in labels])
    out = Counter()
    seen = set()
    for i, slot in events:
        index = int(np.searchsorted(ends, i+3.625, side='right'))
        a, b, _, _, text, _ = labels[index]
        assert a <= i+3.625 < b
        if (index, slot) in seen:
            out['duplicate'] += 1
        seen.add((index, slot))
        out[text, slot] += 1
    return out


def history(image, windows, rows, events):
    ticks = [i for i, _ in events]
    slots = [s for _, s in events]
    assert min(ticks) >= 64

    def replay(n):
        clips = [windows[i-n:i+1] for i in ticks]
        last = np.stack([x[-1] for x in run((OFFSET, [image], clips))])
        same = (last.view('<u4') == rows[ticks].view('<u4')).all(axis=1)
        passed = np.int32(last * np.float32(1000)) > (567, 460)
        counts = [sum(int(passed[j, s]) for j, slot in enumerate(slots) if slot == s)
                  for s in (0, 1)]
        return n, int(same.sum()), counts

    with ThreadPoolExecutor(3) as pool:
        for result in pool.map(replay, [*range(41), 48, 64]):
            print('prior, bit matches, above threshold', result, flush=True)


def check_readout(image, windows, rows, events, probe):
    from stream27 import bias, h, mask, trace
    assert portable.process(image) == h
    weights = np.zeros(mask.shape)
    weights[mask] = np.frombuffer(h[516:], 'u1').astype(float) - 127
    x = trace(windows)
    pred = 1 / (1 + np.exp(-x @ weights - bias))
    err = abs(pred - rows)
    print('readout max', err.max(axis=0), 'mean', err.mean(axis=0))
    assert err.max() < .002 and decisions(probe, pred) == events


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--history', action='store_true')
    parser.add_argument('--readout', action='store_true')
    options = parser.parse_args()
    image = reference()
    pcm, labels = frozen()
    probe = Probe(stock)

    def evaluate(pair):
        name, samples = pair
        windows = features(samples)
        rows, = run((OFFSET, [image], [windows]))
        assert rows.shape == (7435, 2)
        return name, rows, windows

    with ThreadPoolExecutor(4) as pool:
        for name, rows, windows in pool.map(evaluate, perturbations(pcm, labels)):
            events = decisions(probe, rows)
            if name == 'clean':
                assert summarize(labels, events) == Counter({('Hey Even', 0): 9,
                    ('Hi Even', 1): 14, ('하이 이븐', 1): 2})
                clean = rows, events
            if options.readout and name in ('clean', 'noise10', 'outside10'):
                check_readout(image, windows, rows, events, probe)
            print(name, 'max', rows.max(axis=0), summarize(labels, events),
                  'adjust150', summarize(labels, decisions(probe, rows, 150)), flush=True)
    if options.history:
        history(image, features(pcm), *clean)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
