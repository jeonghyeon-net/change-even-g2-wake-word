"""Create a version-specific offline kit without connecting to glasses."""
import argparse
import json
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile, ZipInfo

from build_mix45 import build, evenota, KEY
from g2lab import fwpk, version as codec_version

ROOT = Path(__file__).resolve().parent
FLASHER = 'a5c2a30406b3923dae3df73ca5a08ca9e50c306b14b2eb59fbde048330237f19'


def bump_package_version(codec):
    """Increment the codec FWPK package version and both embedded banners."""
    container = fwpk.Container.parse(codec)
    if container.build(check_limit=False) != codec or [s.type for s in container.sections] != [1, 2]:
        raise ValueError('Non-canonical codec or invalid FWPK CRC')
    before = codec_version.check_consistency(container)
    if not before['consistent']:
        raise ValueError('Codec header and version banners already disagree')
    new_version = container.version + 1
    if new_version > 0xFFFFFFFF:
        raise ValueError('Codec version overflow')
    rebuilt = codec_version.set_version(container, new_version).build(check_limit=False)
    if len(rebuilt) != len(codec):
        raise ValueError('Codec version bump changed image size')
    parsed = fwpk.Container.parse(rebuilt)
    fw = parsed.by_type(fwpk.SEC_FW)
    if fw.data.startswith(b'BINH') or fw.size in codec_version.BANNERS:
        fwpk.check_firmware(fw.data, parsed.version)
    if not all(item['ok'] for item in parsed.verify()):
        raise ValueError('Codec section CRC32 check failed after version bump')
    after = codec_version.check_consistency(parsed)
    if not after['consistent'] or after['header'] != codec_version.render(new_version):
        raise ValueError('Codec header and version banners disagree after bump')
    return rebuilt


def prepare(version, flasher, directory, bump_codec=False):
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
    patched_codec = build(stock)
    if bump_codec:
        patched_codec = bump_package_version(patched_codec)
    trial = evenota.replace_component(stock, KEY, patched_codec)
    original = evenota.extract(stock, KEY)
    assert evenota.replace_component(trial, KEY, original) == stock
    def parts(image):
        return {s['fn']: evenota.extract(image, s['fn']) for s in module['validate_firmware'](image)}
    a, b = parts(stock), parts(trial)
    assert a.keys() == b.keys() and [k for k in a if a[k] != b[k]] == [KEY]
    files = {f'STOCK-{version}.bin': stock, f'LAB-goraeya-{version}.bin': trial}
    manifest = {name: sha256(data).hexdigest() for name, data in files.items()}
    files['hashes.json'] = json.dumps(manifest, indent=2).encode()
    from verify_kit import verify_files
    verify_files(files, version)
    for name in ('preflight.py', 'INSTALL.md'):
        files[name] = (ROOT/name).read_bytes()
    suffix = '-vbump' if bump_codec else ''
    out = directory/f'G2-goraeya-{version}-lab{suffix}.zip'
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
    cli.add_argument(
        '--bump-codec-version',
        action='store_true',
        help='also increment the codec FWPK header and all version banners (offline only)',
    )
    args = cli.parse_args()
    print(prepare(args.version, args.flasher, args.dir, args.bump_codec_version))
