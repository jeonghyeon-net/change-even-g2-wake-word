"""Stock-only temporal context replay: PYTHONPATH=$PWD python -B stock_context26.py.

Reads the repository's fixed synthetic stream, not any personal recording. Each
suffix is evaluated in a fresh Grus C-model process, with the last feature
window unchanged. Compares float32 bits; no model edits or device operations.
"""
from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from event12 import Probe
from releases46 import KEY, evenota, features, run, stock

OFFSET = 0x1964C
HISTORY = tuple(range(41)) + (48, 64)


def baseline():
    ota = Path('firmware/2.5.1.12.bin').read_bytes()
    assert sha256(ota).hexdigest() == '1d839251ef2e765e5a67c6316e7154860a2c60978ef3fa3710488d1a2c5ba5ce'
    raw = evenota.extract(ota, KEY)
    assert sha256(raw).hexdigest() == 'e5991247f9119b3f18d79af71f38c7ec744b323adea8ae01853fe3debaa0d4eb'
    reference = stock.read_bytes()
    for shift, size in [(-256, 176), (0, 129964)]:
        start = OFFSET + shift
        old = 0x18D90 + shift
        assert raw[start:start+size] == reference[old:old+size]
    with np.load('frozen20.npz', allow_pickle=False) as d:
        pcm, text = d['x'], d['labels']
    assert sha256(pcm.tobytes()).hexdigest() == '449d1e6f7f9608f07e531efc98eca22b231427642dd8aae4c2f6419a47c8d2b2'
    assert sha256(text.tobytes()).hexdigest() == '3f23186a00937ac22debd7f66796006ddbae0555399e097a98e6265748365176'
    labels = json.loads(str(text))
    w = features(pcm)
    assert w.shape == (7435, 13, 40)
    y, = run((OFFSET, [raw], [w]))
    assert y.shape == (len(w), 2)
    probe = Probe(stock)
    events = []
    seen = set()
    for tick, scores in enumerate(y):
        for slot, keyword_id, _, _ in probe.step(scores, adjustment=0):
            assert keyword_id == slot + 100
            (a, word), = [(a, s) for a,b,_,_,s,_ in labels if a <= tick+3.625 < b]
            assert a not in seen
            seen.add(a)
            events.append((tick, slot, word))
    counts = Counter((word, slot + 100) for _, slot, word in events)
    assert counts == {('Hey Even',100):9, ('Hi Even',101):14, ('하이 이븐',101):2}
    print('continuous', counts, 'windows', len(w), 'output SHA-256', sha256(y.tobytes()).hexdigest(), flush=True)
    return raw, w, y, events


def main():
    if not __debug__:
        raise SystemExit('Assertions required')
    raw, w, y, events = baseline()
    assert min(i for i, _, _ in events) >= max(HISTORY)
    requests = [(n, i) for n in HISTORY for i,_,_ in events]
    assert len(set(requests)) == len(requests)

    def replay(batch):
        clips = [w[i-n:i+1] for n, i in batch]
        out = run((OFFSET, [raw], clips))
        return {(n,i): r for (n,i),r in zip(batch, out, strict=True)}

    results = {}
    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(replay, [requests[k::3] for k in range(3)]):
            results.update(batch)
    assert len(results) == len(requests)
    # The 13x40 final feature window is untouched regardless of prefix length.
    for n,i in requests:
        r = results[n,i]
        assert r.shape == (n+1,2) and np.array_equal(w[i-n:i+1][-1], w[i])
    for slot in (0,1):
        ticks = [i for i,s,_ in events if s == slot]
        ref = y[ticks]
        out = np.stack([[results[n,i][-1] for i in ticks] for n in HISTORY])
        assert out.dtype == ref.dtype == np.dtype('<f4')
        exact = out.view('<u4') == ref.view('<u4')[None,:,:]
        hits = np.int32(out[:,:,slot]*np.float32(1000)) > (567,460)[slot]
        print('ID', slot+100, 'N', len(ticks), 'prior exact0 exact1 both above_target_threshold max_abs_target_error')
        for j,n in enumerate(HISTORY):
            print(n, *exact[j].sum(axis=0), exact[j].all(axis=1).sum(), hits[j].sum(),
                  float(abs(out[j,:,slot]-ref[:,slot]).max()))
        for label, ok in [('both',exact.all(axis=2)), ('target',exact[:,:,slot]), ('threshold',hits)]:
            stable = np.logical_and.accumulate(ok[::-1], axis=0)[::-1]
            print(slot+100, label, 'first stable tested prior count',
                  Counter(HISTORY[col.argmax()] if col.any() else None for col in stable.T))
        assert exact[-1].all()

    for prior in (34,40):
        block_check(raw,w,y,prior)


def block_check(raw,w,y,prior):
    # Independent restart at the beginning of each block's context. First
    # block includes tick 0 and fills any rows before the initial warm-up.
    chunk = 97
    def blocks(batch):
        inputs = [w[max(0,s-prior):s+chunk] for s in batch]
        out = run((OFFSET, [raw], inputs))
        return {s:r for s,r in zip(batch,out,strict=True)}

    starts = list(range(0,len(w),chunk))
    reset = {}
    with ThreadPoolExecutor(3) as pool:
        for batch in pool.map(blocks,[starts[k::3] for k in range(3)]):
            reset.update(batch)
    diff = np.concatenate([reset[s][min(s,prior):] for s in starts]).view('<u4') != y.view('<u4')
    print('with',prior,'prior windows',len(starts)-1,'restarts',len(diff),'scored rows',diff.sum(axis=0),'mismatches')
    # Prefix rows before the block start cover all classes at varied positions.
    exact = np.stack([reset[s][:prior+1].view('<u4') == y[s-prior:s+1].view('<u4') for s in starts[1:]])
    print('warm-up prior count, mismatches by output')
    for n in range(30,prior+1):
        print(n, *(~exact[:,n,:]).sum(axis=0))
    assert not diff.any()


if __name__ == '__main__':
    main()
