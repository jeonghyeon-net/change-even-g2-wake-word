"""Offline reference build: synthetic PCM to partial codec notification."""
from build_mix45 import save, build
from relay35 import (stock, Path, tempfile, np, json, hashlib, scores, ThreadPoolExecutor,
                     Counter, get, extract, format_header, struct, zlib)
from queue13 import batch
from strategy59 import Machine, BASE
from fifo62 import FIFO
from handoff61 import bridge
from cal43 import group


def run(path, rows):
    probe = Machine(path)
    fifo = FIFO(path)
    send = bridge(path, fifo.transfer)
    q, bundle = get(path), extract(path)
    ctx = bytearray(16)
    events = []
    states = []
    for i, row in enumerate(rows):
        candidates = probe.step(row)
        _, value = batch(q, probe.raw, candidates)
        states.append((probe.mem[BASE+12], probe.mem[BASE+4], value))
        struct.pack_into('<I', ctx, 8, i)  # simulated context index
        ctx[13] = value
        msg = send(ctx)
        if not value:
            assert msg is None
            continue
        seq, prefix = (250+len(events)) % 256, 0x12345678
        header, nxt, payload = format_header(bundle, msg, seq, prefix)
        initial = struct.pack('<IHBBH', prefix, 0x30c, seq, 1, 6)
        assert header == initial + struct.pack('<I', zlib.crc32(initial))
        assert payload == bytes([value, 0]) and nxt == (seq+1) % 256
        events.append((i+3, header, payload))
    return events, states


def main():
    with np.load('frozen20.npz', allow_pickle=False) as data:
        x, labels = data['x'], json.loads(str(data['labels']))
    assert hashlib.sha256(x.tobytes()).hexdigest() == '449d1e6f7f9608f07e531efc98eca22b231427642dd8aae4c2f6419a47c8d2b2'
    rng = np.random.default_rng(19)
    clips = [x+n*rng.normal(size=len(x)) for n in (0,100)]
    with tempfile.TemporaryDirectory() as tmp:
        trial, digest = save(Path('firmware/2.3.0.24.bin').read_bytes(), Path(tmp))
        assert digest == '245834c8ab9768d44a1fcc73509756c10b72e3b6ac245b0001bbb6069031976f'
        assert trial.read_bytes() == build(stock.read_bytes())
        print(digest, Counter(label[4] for label in labels), flush=True)
        tasks = [(path, clip) for path in (stock, trial) for clip in clips]
        with ThreadPoolExecutor(4) as pool:
            outputs = list(pool.map(scores, tasks))
        for idx, rows in enumerate(outputs):
            assert len(rows) == 7435
            events, states = run(stock, rows)
            assert (events, states) == run(trial, rows)
            seen, counts = set(), Counter()
            for tick, _, payload in events:
                matches = [(a, text) for a,b,_,_,text,_ in labels if a <= tick < b]
                (a, text), = matches
                assert a not in seen
                seen.add(a)
                if idx >= 2:
                    assert payload == b'd\0' and group(text) in ('target','near')
                else:
                    assert group(text) == 'old'
                counts[text] += 1
            print(idx, len(events), counts, flush=True)
            assert len(events) == (25,0,60,47)[idx]
            assert counts['고래야'] == (0,0,52,44)[idx]


if __name__ == '__main__':
    main()
