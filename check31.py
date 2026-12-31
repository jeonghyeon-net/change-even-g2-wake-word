"""Offline byte audit of joint trial; no OTA output files."""
import hashlib, json
from pathlib import Path
from g2lab.portable import locate, process, KEY, evenota
from g2lab import fwpk

FIELDS = ((0, 4), (516, 250), (2046, 7805), (0x267c, 1408), (0x2e7c, 2613))


def apply(raw,patch,temporal=False,early=False):
    assert not early or temporal
    assert process(raw,process(raw))==raw and len(patch)==8059+1408*temporal+2613*early
    c, base = locate(raw)
    s = c.by_type(fwpk.SEC_FW)
    fwpk.check_firmware(s.data, c.version)
    crc = 16 + 16 * c.sections.index(s) + 12
    allowed = set(range(crc, crc+4))
    if s.size in fwpk.FINT_SIZES:
        end = s.offset + s.size
        allowed.update(range(end-20, end-16))
        allowed.update(range(end-4, end))
    buf = bytearray(s.data)
    start = 0
    for offset, length in FIELDS[:3 + temporal + early]:
        p = base + offset
        allowed.update(range(s.offset+p, s.offset+p+length))
        buf[p:p+length] = patch[start:start+length]
        start += length
    s.data = fwpk.refresh_fint(bytes(buf))
    out = c.build(check_limit=False)
    parsed = fwpk.Container.parse(out)
    assert parsed.build(check_limit=False) == out
    fwpk.check_firmware(parsed.by_type(fwpk.SEC_FW).data, parsed.version)
    assert {j for j,(a,b) in enumerate(zip(raw,out,strict=True)) if a!=b} <= allowed
    return out


def main(temporal=False):
    name='time34' if temporal else 'joint31'
    digest='8ecdca2530f33c42e58dd1311c13defa2090cf79f9e571d98cef4a3ed1649bfe' if temporal else 'f71f453610af4b98225bb95f916ce5918403ef782c0cc094bb67f57b211699a0'
    audit(name,digest,temporal)


def audit(name,digest,temporal=True,early=False):
    patch=Path('patches/'+name+'.raw').read_bytes();rows=json.loads(Path('firmware/index.json').read_bytes());assert len(rows)==22
    for row in rows:
        ota=Path('firmware/'+row['version']+'.bin').read_bytes();assert hashlib.sha256(ota).hexdigest()==row['sha256']
        raw=evenota.extract(ota,KEY);trial=apply(raw,patch,temporal,early)
        if row['version']=='2.3.0.24':assert hashlib.sha256(trial).hexdigest()==digest
        out=evenota.replace_component(ota,KEY,trial)
        assert evenota.extract(out,KEY)==trial and evenota.replace_component(out,KEY,raw)==ota
    print('PASS 22/22 static patch and restoration')
if __name__=='__main__':main()
