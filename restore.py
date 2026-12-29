"""Offline only: validate stock, recreate historical lab files, never flash."""
from pathlib import Path
import json, hashlib, zlib
from g2lab import evenota, fwpk

root = Path(__file__).resolve().parent
def check(data, digest):
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('Unexpected SHA-256')

def save(path, data):
    if path.exists():
        if path.read_bytes() != data:
            raise FileExistsError(path)
    else:
        with path.open('xb') as f:
            f.write(data)

def main():
    ota = (root/'data/stock.bin').read_bytes()
    check(ota, '187ccf2bcc5c17a212106e8a376745511e8289c4232b634a7ea94b9bf25a0979')
    evenota.validate(ota)
    key = 'firmware/codec.bin'
    codec = evenota.extract(ota,key)
    check(codec, 'b06dfef7faa2f1e52d2aacd07958d4b96ffc36dca5077ac9149e48f19fc9c4d0')
    if fwpk.Container.parse(codec).build()!=codec or evenota.replace_component(ota,key,codec)!=ota:
        raise ValueError('Stock roundtrip mismatch')
    save(root/'data/codec.bin',codec)
    print('Stock codec and OTA: byte-identical')
    for name, digest in json.loads((root/'patches/sha256.json').read_text()).items():
        delta = zlib.decompress((root/'patches'/f'{name}.xor.z').read_bytes())
        trial = bytes(a^b for a,b in zip(codec,delta,strict=True))
        check(trial,digest)
        if not all(s.crc_ok() for s in fwpk.Container.parse(trial).sections):
            raise ValueError('Bad section CRC')
        save(root/f'LAB_ONLY_{name}.fwpk.test',trial)
        print('Lab only:',digest)

if __name__=='__main__': main()
