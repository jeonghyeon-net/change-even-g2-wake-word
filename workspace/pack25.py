"""Offline only: left acoustic candidate for 2.5.1.12 / 0.0.3.0 -> 0.0.3.1."""
from g2paths import REPO, CODE, WORK, CC, RECORDINGS, LAB_IMAGE, FLASHER, FLEURS  # machine-specific locations
from hashlib import sha256
from pathlib import Path
import os
import re
import struct
import sys
import zlib

D = WORK
PREVIOUS = 'mix23_222_full.bin'
PREVIOUS_HASHES = (
    '172d27ed2f6a546f9956fcc7c76ae24237f696fad6807d6933c8f9600d754cdd',
    '11c18ced81a789f00cb87b77f715412fd043c6495e7c8bd0c307d43471353db0',
    'fe772bcd8591b553d87155f604caa4366bc6dc51382b54fe5e8663af7d7cd13f',
)


def arguments(name, digests):
    if sys.flags.optimize or not re.fullmatch(r'cold25_[0-9]+_full', name):
        raise ValueError('need unoptimized Python and cold25_<digits>_full')
    if not all(re.fullmatch('[0-9a-f]{64}', h) for h in digests):
        raise ValueError('expected lowercase SHA-256')


def hashes(parts):
    return tuple(sha256(x).hexdigest() for x in parts)


def parts(ota):
    import left_codec as lc
    segments = lc.evenota.validate(ota)
    assert len(segments) == len({s.name for s in segments}) == 6
    [seg] = [s for s in segments if s.name == lc.KEY]
    result = (ota, ota[seg.offset:seg.payload_offset], seg.payload(ota))
    assert tuple(map(len, result)) == (4627169, 128, 329884)
    return result


def audit(ota, patch):
    if sys.flags.optimize:
        raise RuntimeError('assertions required')
    import check31
    import left_codec as lc
    from g2lab import fwpk, version
    from g2lab.portable import CMD, TOTAL, locate
    stock = (lc.ROOT/'firmware/2.5.1.12.bin').read_bytes()
    assert sha256(stock).hexdigest() == lc.STOCK
    old = (D/PREVIOUS).read_bytes()
    assert hashes(parts(old)) == PREVIOUS_HASHES
    previous = parts(old)[2]
    prior = fwpk.Container.parse(previous)
    assert prior.version == 0x300 and version.check_consistency(prior)['consistent']
    raw = parts(stock)[2]
    base, pos = locate(raw)
    assert base.version == 0x206
    w = base.by_type(2).offset + pos
    assert w-CMD == 0x1964c and len(patch) == 12080
    evaluated = check31.apply(raw, patch, True, True)
    candidate = parts(ota)[2]
    assert lc.evenota.replace_component(ota, lc.KEY, previous) == old
    assert lc.evenota.replace_component(ota, lc.KEY, raw) == stock
    assert lc.evenota.replace_component(stock, lc.KEY, candidate) == ota
    orig = {s.name:s.payload(stock) for s in lc.evenota.validate(stock)}
    new = {s.name:s.payload(ota) for s in lc.evenota.validate(ota)}
    assert orig.keys() == new.keys() and [k for k in orig if orig[k] != new[k]] == [lc.KEY]
    model = slice(w-CMD, w-CMD+TOTAL)
    table = slice(0x1954c, 0x1954c+176)
    assert candidate[model] == evaluated[model] and candidate[model] != previous[model]
    assert candidate[w-CMD:w] == raw[w-CMD:w] == previous[w-CMD:w]
    assert candidate[table] == raw[table] == previous[table]
    assert b''.join(candidate[w+j:w+j+n] for j,n in check31.FIELDS) == patch
    k = fwpk.Container.parse(candidate)
    assert k.version == prior.version+1 == 0x301 and k.build(check_limit=False) == candidate
    assert k.by_type(1).data == base.by_type(1).data == prior.by_type(1).data
    assert version.check_consistency(k)['consistent']
    assert version.set_version(k, 0x206).build(check_limit=False) == evaluated
    fw = k.by_type(2).data
    assert len(fw) == 291600 and fw[:12] == b'BINH\xaaU\xaaU\x01\x03\0\0'
    assert fw.count(b'0.0.3.1\0') == 2 and all(fw[i:i+8] == b'0.0.3.1\0' for i in [39016,245892])
    magic, fmt, i, n, h, j, m, y, z = struct.unpack('<4s8I', fw[-36:])
    assert (magic,fmt,i,n,j,m) == (b'FINT',65536,0,len(fw)-36-0x17680,len(fw)-36-0x17680,0x17680)
    assert [zlib.crc32(q) for q in [fw[:n],fw[j:-36],fw[-36:-4]]] == [h,y,z]
    g,_,_ = lc.prepare(stock, Path(str(LAB_IMAGE)).read_bytes(),
                       Path(str(FLASHER)).read_bytes())
    assert g.CHUNK == 232 and len(g.validate_firmware(ota)) == 6


def main():
    os.umask(0o077)
    name, digest = sys.argv[1:]
    arguments(name, [digest])
    import check31
    import left_codec as lc
    from g2lab import fwpk, version
    patch = (D/(name+'.raw')).read_bytes()
    assert len(patch) == 12080 and sha256(patch).hexdigest() == digest
    stock = (lc.ROOT/'firmware/2.5.1.12.bin').read_bytes()
    assert sha256(stock).hexdigest() == lc.STOCK
    evaluated = check31.apply(parts(stock)[2], patch, True, True)
    codec = version.set_version(fwpk.Container.parse(evaluated), 0x301).build(check_limit=False)
    ota = lc.evenota.replace_component(stock, lc.KEY, codec)
    audit(ota, patch)
    path = D/(name+'.bin')
    with path.open('xb') as f:
        f.write(ota)
    assert path.read_bytes() == ota
    for obj in parts(ota):
        print(len(obj), sha256(obj).hexdigest())
    print('verified stock and installed 0.0.3.0 roundtrips, 0.0.3.1 model, banners and FINT; offline only')


if __name__ == '__main__':
    main()
