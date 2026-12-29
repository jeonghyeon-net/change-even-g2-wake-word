"""Create a version-specific offline kit without connecting to glasses."""
import argparse
import json
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile, ZipInfo
from build_mix45 import build, evenota, KEY

ROOT = Path(__file__).resolve().parent
FLASHER = 'a5c2a30406b3923dae3df73ca5a08ca9e50c306b14b2eb59fbde048330237f19'


def prepare(version, flasher, directory):
    versions = {v['version']: v for v in json.loads((ROOT/'firmware/index.json').read_bytes())}
    if version not in versions:
        raise ValueError('Unknown stock version')
    source = flasher.read_bytes()
    if sha256(source).hexdigest() != FLASHER:
        raise ValueError('Unexpected g2flash.py revision')
    module = {'__name__': 'offline_g2flash', '__file__': str(flasher)}
    exec(compile(source, 'g2flash.py', 'exec'), module)
    stock = (ROOT/'firmware'/f'{version}.bin').read_bytes()
    if sha256(stock).hexdigest() != versions[version]['sha256']:
        raise ValueError('Stock digest mismatch')
    trial = evenota.replace_component(stock, KEY, build(stock))
    original = evenota.extract(stock, KEY)
    assert evenota.replace_component(trial, KEY, original) == stock
    def parts(image):
        return {s['fn']: evenota.extract(image, s['fn']) for s in module['validate_firmware'](image)}
    a, b = parts(stock), parts(trial)
    assert a.keys() == b.keys() and [k for k in a if a[k] != b[k]] == [KEY]
    files = {f'STOCK-{version}.bin': stock, f'LAB-goraeya-{version}.bin': trial}
    manifest = {name: sha256(data).hexdigest() for name, data in files.items()}
    files['hashes.json'] = json.dumps(manifest, indent=2).encode()
    for name in ('preflight.py', 'INSTALL.md'):
        files[name] = (ROOT/name).read_bytes()
    out = directory/f'G2-goraeya-{version}-lab.zip'
    with ZipFile(out, 'x') as z:
        for name, data in files.items():
            z.writestr(ZipInfo(name), data)
    with ZipFile(out) as z:
        assert all(z.read(k) == v for k, v in files.items())
    return out


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('version')
    cli.add_argument('flasher', type=Path)
    cli.add_argument('--dir', type=Path, default=Path.cwd())
    args = cli.parse_args()
    print(prepare(args.version, args.flasher, args.dir))
