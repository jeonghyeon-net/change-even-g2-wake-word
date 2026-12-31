"""Render reviewed one-pass sources only. No import or execution of generated scripts."""
from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from hashlib import sha256
import os
import sys
from pack25 import D, PREVIOUS, PREVIOUS_HASHES, arguments, audit, hashes, parts

TEMPLATES = {
    'transition':'46d49156256cb7cff1979f318f7ca6a2ff0e632b06eeed07a8aa3ca96331bebe',
    'restart':'2c5f3c69e263a845fa6e2fa0ed04ed62838b9ce365565f22002e3454ead21eb3',
    'loop':'50006a58011865d1352c896b8127c6df4ac5a3b9d0cb61a5ee649a2bd66610e2',
}


def render(name, trial, header, payload):
    pins = (trial,header,payload)
    arguments(name, pins)
    assert len(set(pins + PREVIOUS_HASHES)) == 6
    sources = {}
    for prefix, digest in TEMPLATES.items():
        raw = (CODE/f'{prefix}23.py').read_bytes()  # digests are of the original pre-publication copies
        assert sha256(raw).hexdigest() == digest, 'template changed; review required'
        s = raw.decode('utf-8')
        def sub(old, new, count=1):
            nonlocal s
            if s.count(old) != count:
                raise ValueError(f'{prefix}: unexpected template match count for {old!r}')
            s = s.replace(old, new)
        for key, count in zip(('left','attempt','end','reset'),
                              {'transition':(3,3,3,2),'restart':(1,1,1,2),'loop':(1,1,1,1)}[prefix]):
            sub(key+'23',key+'25',count)
        if prefix == 'transition':
            for field, old, new in zip(('TRIAL','HEADER','PAYLOAD'), PREVIOUS_HASHES, pins):
                sub(f"{field}='{old}'", f"{field}='{new}'")
            sub(PREVIOUS, name+'.bin')
            sub('calls15_full.bin', PREVIOUS)
            sub('9e3cc1c7f8c855645eab5b0bebb68f214b9bac80d442528db1fa4ac6c22089fa', PREVIOUS_HASHES[0])
            sub('49c5eb151075491e5370824dbf06ce7298ffbf665ca9977cb11619719be6f615', PREVIOUS_HASHES[2])
            sub("want=b'0.0.3.0' if after else b'0.0.2.9'", "want=b'0.0.3.1' if after else b'0.0.3.0'")
            sub("current=='0.0.2.9'", "current=='0.0.3.0'")
            sub("(D/'left15.pin').read_bytes()", "(D/'left23.pin').read_bytes()==(D/'left15.pin').read_bytes()")
            assert "(D/'left23.pin').read_bytes()==(D/'left15.pin').read_bytes()==(D/'left8.pin').read_bytes()" in s
            assert '0.0.2.9' not in s and 'calls15_full.bin' not in s
        else:
            sub('from transition23 import ', 'from transition25 import ')
        if prefix == 'loop':
            sub('calls15_full.bin',PREVIOUS)
            sub("'0.0.3.1']", "'0.0.3.1','0.0.3.2','0.0.3.10']")
            sub("'0.0.3.0' if after else '0.0.2.9'", "'0.0.3.1' if after else '0.0.3.0'")
            s = "if not __debug__: raise RuntimeError('assertions required')\n" + s
        assert not any(x in s for x in ('attempt23','end23','reset23','transition23','2a25'))
        dest = CODE/f'{prefix}25.py'
        compile(s, str(dest), 'exec')
        sources[dest] = s
    return sources


def main():
    os.umask(0o077)
    name, trial, header, payload = sys.argv[1:]
    sources = render(name, trial, header, payload)
    if any(os.path.lexists(p) for p in sources):
        raise FileExistsError('generated source already present; review, do not overwrite')
    ota = (D/(name+'.bin')).read_bytes()
    assert hashes(parts(ota)) == (trial,header,payload)
    audit(ota, (D/(name+'.raw')).read_bytes())
    for dest, s in sources.items():
        with dest.open('x', encoding='utf-8') as f:
            f.write(s)
        assert dest.read_text(encoding='utf-8') == s
    print('generated transition25.py, restart25.py, loop25.py only; no device connection')


if __name__ == '__main__':
    main()
