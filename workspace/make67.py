"""Render gen-67 transfer/restart/loopback sources from the gen-66 sources used for 0.0.3.2.
Offline only: no import or execution of generated scripts, no device connection."""
from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from hashlib import sha256
import os, sys
from pack67 import D, PREVIOUS, PREVIOUS_HASHES, arguments, audit, hashes, parts

SOURCES = {'transition': CODE/'transition66.py', 'restart': CODE/'restart66.py', 'loop': CODE/'loop66.py'}

def render(name, trial, header, payload):
    pins = (trial, header, payload)
    arguments(name, pins)
    assert len(set(pins + PREVIOUS_HASHES)) == 6
    out = {}
    for prefix, src in SOURCES.items():
        s = src.read_text(encoding='utf-8')
        def sub(a, b, n=1):
            nonlocal s
            assert s.count(a) == n, (prefix, a, s.count(a))
            s = s.replace(a, b)
        if prefix == 'transition':
            sub("TRIAL='e81d4b8dab183ded0a5bc13fbe09828c6048d590fce54736e8d0f8a5438e6417'", f"TRIAL='{trial}'")
            sub("HEADER='fed7e4d2730a3f6d2588e16e3a826b34d15813cd1bab1eda305a54b70e9fb3fa'", f"HEADER='{header}'")
            sub("PAYLOAD='804643682aa4cc09c813a2f60aa0ab2b9914e9ecdf00dd09ef2ff585aa66143a'", f"PAYLOAD='{payload}'")
            # candidate first, then the previous (now installed) gen-66 package
            sub("b=(D/'gw66_se25.bin').read_bytes();require", f"b=(D/'{name}.bin').read_bytes();require")
            sub("old=(D/'cold25_110_full.bin').read_bytes()", f"old=(D/'{PREVIOUS}').read_bytes()")
            sub("'fbf125e2f1a37e1c11bf569175214aa57d729012cbf2e2fadd318ee85fa97266','previous package digest'", f"'{PREVIOUS_HASHES[0]}','previous package digest'")
            sub("'f9c07fda1600b3ea5e270fb51b5e8bc7866bbb6574857e5584becd395f4be40c','previous payload digest'", f"'{PREVIOUS_HASHES[2]}','previous payload digest'")
            sub("want=b'0.0.3.2' if after else b'0.0.3.1'", "want=b'0.0.3.3' if after else b'0.0.3.2'")
            sub("current=='0.0.3.1'", "current=='0.0.3.2'")
            for key, n in (('left66.pin', 3), ('attempt66', 3), ('end66', 3), ('reset66.once', 2)):
                sub(key, key.replace('66', '67'), n)
            sub("(D/'left25.pin').read_bytes()==(D/'left23.pin')", "(D/'left66.pin').read_bytes()==(D/'left25.pin').read_bytes()==(D/'left23.pin')")
            assert "(D/'left66.pin').read_bytes()==(D/'left25.pin').read_bytes()==(D/'left23.pin').read_bytes()==(D/'left15.pin').read_bytes()==(D/'left8.pin').read_bytes()" in s
        elif prefix == 'restart':
            sub('from transition66 import', 'from transition67 import')
            for key, n in (('attempt66', 1), ('end66', 1), ('reset66.once', 2), ('left66.pin', 1)):
                sub(key, key.replace('66', '67'), n)
        else:
            sub('from transition66 import', 'from transition67 import')
            sub("['left66.pin','attempt66','end66','reset66.once']", "['left67.pin','attempt67','end67','reset67.once']")
            sub("(D/'cold25_110_full.bin').read_bytes()", f"(D/'{PREVIOUS}').read_bytes()")
            sub("'0.0.3.2','0.0.3.10'", "'0.0.3.2','0.0.3.3','0.0.3.10'")
            sub("v==('0.0.3.2' if after else '0.0.3.1')", "v==('0.0.3.3' if after else '0.0.3.2')")
        assert not any(x in s for x in ('attempt66', 'end66', 'reset66', 'transition66', '2a25', 'cold25'))
        assert s.count('left66.pin') == (1 if prefix == 'transition' else 0)
        dest = CODE/f'{prefix}67.py'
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
    print('generated transition67.py, restart67.py, loop67.py only; no device connection')

if __name__ == '__main__':
    main()
