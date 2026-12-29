"""Offline byte audit of joint trial; no OTA output files."""
import hashlib, json
from pathlib import Path
from g2lab.portable import locate, process, KEY, evenota
from g2lab.fwpk import Container


def apply(raw,patch):
    assert process(raw,process(raw))==raw and len(patch)==8059
    c,i=locate(raw);s=c.by_type(2);base=s.offset+i
    allowed=set(range(44,48));start=0
    buf=bytearray(raw)
    for offset,length in [(0,4),(516,250),(2046,7805)]:
        p=base+offset;allowed.update(range(p,p+length));buf[p:p+length]=patch[start:start+length];start+=length
    import zlib,struct
    struct.pack_into('<I',buf,44,zlib.crc32(buf[s.offset:]))
    out=bytes(buf);assert Container.parse(out).build(check_limit=False)==out
    assert {j for j,(a,b) in enumerate(zip(raw,out,strict=True)) if a!=b}<=allowed
    return out


def main():
    patch=Path('patches/joint31.raw').read_bytes();rows=json.loads(Path('firmware/index.json').read_bytes());assert len(rows)==22
    for row in rows:
        ota=Path('firmware/'+row['version']+'.bin').read_bytes();assert hashlib.sha256(ota).hexdigest()==row['sha256']
        raw=evenota.extract(ota,KEY);trial=apply(raw,patch)
        if row['version']=='2.3.0.24':assert hashlib.sha256(trial).hexdigest()=='f71f453610af4b98225bb95f916ce5918403ef782c0cc094bb67f57b211699a0'
        out=evenota.replace_component(ota,KEY,trial)
        assert evenota.extract(out,KEY)==trial and evenota.replace_component(out,KEY,raw)==ota
    print('PASS 22/22 static patch and restoration')
if __name__=='__main__':main()
