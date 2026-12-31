"""Private helpers for Claude Code continuation. Offline only; no device access."""
from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
import hashlib, json, subprocess as sp, sys, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

REPO = Path(str(REPO))
D = Path(str(WORK))
sys.path[:0] = [str(REPO)]
from g2lab import evenota, portable
from releases46 import run
from stock23 import features
from event12 import Probe, stock as REP_STOCK

OFFSET = 0x1964c
PINS = {
    'stock': (REPO/'firmware/2.5.1.12.bin', '1d839251ef2e765e5a67c6316e7154860a2c60978ef3fa3710488d1a2c5ba5ce'),
    'v8': (D/'guard8.bin', '9d9973a5516d2b56d6fda479dbe976037f952a91e43b27a2509070d08e934b39'),
    'v9': (D/'calls15_full.bin', '9e3cc1c7f8c855645eab5b0bebb68f214b9bac80d442528db1fa4ac6c22089fa'),
    'F': (D/'mix23_222_full.bin', '172d27ed2f6a546f9956fcc7c76ae24237f696fad6807d6933c8f9600d754cdd'),
    'H': (D/'cold25_110_full.bin', 'fbf125e2f1a37e1c11bf569175214aa57d729012cbf2e2fadd318ee85fa97266'),
}

def image(name):
    p, h = PINS[name]
    b = p.read_bytes()
    assert hashlib.sha256(b).hexdigest() == h, name
    return evenota.extract(b, portable.KEY)

def load_m4a(name):
    x = np.frombuffer(sp.check_output(['ffmpeg', '-loglevel', 'error', '-i', str(RECORDINGS/name),
                                       '-ac', '1', '-ar', '16000', '-f', 's16le', '-']), '<i2').astype(float)
    return x

def rms10(x):
    return np.sqrt(np.mean(x[:len(x)//160*160].reshape(-1, 160)**2, axis=1))

def ranges(rms, floor):
    active = np.where(rms >= floor)[0]
    groups = np.split(active, np.where(np.diff(active) > 17)[0]+1)
    return [(int(g[0]), int(g[-1])+1) for g in groups if len(g) > 7]

def user_calls():
    """Return list of (source, pcm) isolated real '고래야' calls with 230/240 ms guard."""
    out = []
    x = load_m4a('음성 261231_150250.m4a')
    peaks = ranges(rms10(x), 500); assert len(peaks) == 11
    for k, (a, b) in enumerate(peaks):
        out.append((f'rec2_{k}', x[max(0,(a-23)*160):(b+24)*160].copy()))
    for name, tag in (('고래야.m4a', 'rec1'), ('고래야라고.m4a', 'rec3')):
        y = load_m4a(name); r = rms10(y)
        g = ranges(r, 500)
        a, b = g[0][0], g[-1][1]
        out.append((tag, y[max(0,(a-23)*160):(b+24)*160].copy()))
    return out

def scores(name_or_image, inputs, workers=1):
    img = image(name_or_image) if isinstance(name_or_image, str) else name_or_image
    if workers == 1:
        return run((OFFSET, [img], inputs))
    chunks = [inputs[i::workers] for i in range(workers)]
    with ThreadPoolExecutor(workers) as pool:
        res = list(pool.map(lambda c: run((OFFSET, [img], c)), chunks))
    out = [None]*len(inputs)
    for i in range(workers):
        out[i::workers] = res[i]
    return out

_PROBE = None
def events(rows, adjustment=0):
    global _PROBE
    if _PROBE is None:
        _PROBE = Probe(REP_STOCK)
    p = Probe.__new__(Probe); p.__dict__.update(_PROBE.__dict__); p.reset()
    return [(i, slot) for i, s in enumerate(rows) for slot, _, _, _ in p.step(s, adjustment=adjustment)]
