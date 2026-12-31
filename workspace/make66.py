"""Render gen-66 transfer/restart/loopback sources from the reviewed gen-25 sources.
Offline only: no import or execution of generated scripts, no device connection."""
from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from hashlib import sha256
import os, sys
from pack66 import D, PREVIOUS, PREVIOUS_HASHES, arguments, audit, hashes, parts

SOURCES = {'transition': CODE/'transition25.py', 'restart': CODE/'restart25.py', 'loop': CODE/'loop25.py'}

def render(name, trial, header, payload):
    pins = (trial, header, payload)
    arguments(name, pins)
    assert len(set(pins + PREVIOUS_HASHES)) == 6
    out = {}
    for prefix, src in SOURCES.items():
        s = src.read_text(encoding='utf-8')
        def sub(old, new, count=1):
            nonlocal s
            if s.count(old) != count:
                raise ValueError(f'{prefix}: {s.count(old)} matches for {old!r}')
            s = s.replace(old, new)
        if prefix == 'transition':
            sub("TRIAL='fbf125e2f1a37e1c11bf569175214aa57d729012cbf2e2fadd318ee85fa97266'", f"TRIAL='{trial}'")
            sub("HEADER='da93d349e66e62c97bd954c7589bdd2412eff1036af65b2b3ff396b2cdce13d3'", f"HEADER='{header}'")
            sub("PAYLOAD='f9c07fda1600b3ea5e270fb51b5e8bc7866bbb6574857e5584becd395f4be40c'", f"PAYLOAD='{payload}'")
            # previous installed package is now gen 25
            sub("(D/'mix23_222_full.bin').read_bytes()", "(D/'cold25_110_full.bin').read_bytes()")
            sub("'172d27ed2f6a546f9956fcc7c76ae24237f696fad6807d6933c8f9600d754cdd','previous package digest'", f"'{PREVIOUS_HASHES[0]}','previous package digest'")
            sub("'fe772bcd8591b553d87155f604caa4366bc6dc51382b54fe5e8663af7d7cd13f','previous payload digest'", f"'{PREVIOUS_HASHES[2]}','previous payload digest'")
            sub("b=(D/'cold25_110_full.bin').read_bytes();require", f"b=(D/'{name}.bin').read_bytes();require")
            sub("want=b'0.0.3.1' if after else b'0.0.3.0'", "want=b'0.0.3.2' if after else b'0.0.3.1'")
            sub("current=='0.0.3.0'", "current=='0.0.3.1'")
            for key, n in (('left25.pin', 3), ('attempt25', 3), ('end25', 3), ('reset25.once', 2)):
                sub(key, key.replace('25', '66'), n)
            sub("(D/'left23.pin').read_bytes()==(D/'left15.pin')", "(D/'left25.pin').read_bytes()==(D/'left23.pin').read_bytes()==(D/'left15.pin')")
            assert "(D/'left25.pin').read_bytes()==(D/'left23.pin').read_bytes()==(D/'left15.pin').read_bytes()==(D/'left8.pin').read_bytes()" in s
        if prefix == 'restart':
            sub('from transition25 import', 'from transition66 import')
            for key, n in (('attempt25', 1), ('end25', 1), ('reset25.once', 2), ('left25.pin', 1)):
                sub(key, key.replace('25', '66'), n)
        if prefix == 'loop':
            sub('from transition25 import', 'from transition66 import')
            sub("['left25.pin','attempt25','end25','reset25.once']", "['left66.pin','attempt66','end66','reset66.once']")
            sub("(D/'mix23_222_full.bin').read_bytes()", "(D/'cold25_110_full.bin').read_bytes()")
            sub("v==('0.0.3.1' if after else '0.0.3.0')", "v==('0.0.3.2' if after else '0.0.3.1')")
        assert not any(x in s for x in ('attempt25', 'end25', 'reset25', 'transition25', '2a25'))
        assert s.count('left25.pin') == (1 if prefix == 'transition' else 0)
        dest = CODE/f'{prefix}66.py'
        compile(s, str(dest), 'exec')
        out[dest] = s
    return out

def main():
    os.umask(0o077)
    name, trial, header, payload = sys.argv[1:]
    sources = render(name, trial, header, payload)
    if any(os.path.lexists(p) for p in sources):
        raise FileExistsError('generated source already present; review, do not overwrite')
    ota = (D/(name+'.bin')).read_bytes()
    assert hashes(parts(ota)) == (trial, header, payload)
    audit(ota, (D/(name+'.raw')).read_bytes())
    for dest, s in sources.items():
        with dest.open('x', encoding='utf-8') as f:
            f.write(s)
    print('generated transition66.py, restart66.py, loop66.py only; no device connection')

if __name__ == '__main__':
    main()
