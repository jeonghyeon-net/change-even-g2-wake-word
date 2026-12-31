"""Prepare $G2_WORK on a new machine: copy the repository's patches, models and metadata,
then download, verify and unpack the public release assets. No device access."""
import hashlib, shutil, sys, tarfile, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from g2paths import CODE, WORK, CC

TAG = 'workspace-data-1'
BASE = f'https://github.com/jeonghyeon-net/change-even-g2-wake-word/releases/download/{TAG}/'
ASSETS = {'data66-synthetic.tar': CC, 'data66-fleurs.tar': CC, 'ambient-esc8.tar': WORK, 'packages.tar': WORK}


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def place(src, dest):
    if dest.exists():
        if digest(dest) != digest(src):
            raise SystemExit(f'{dest} exists with different content; not overwriting')
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)


def main(offline=False):
    CC.mkdir(parents=True, exist_ok=True)
    for p in (CODE/'patches').glob('*.raw'):
        place(p, WORK/p.name)
    for p in (CODE/'cc'/'models').glob('*.pkl'):
        place(p, CC/p.name)
    for p in (CODE/'meta').glob('*.json'):
        place(p, WORK/p.name)
    if offline:
        return
    cache = WORK/'release'
    cache.mkdir(exist_ok=True)
    sums = cache/'SHA256SUMS'
    if not sums.exists():
        urllib.request.urlretrieve(BASE+'SHA256SUMS', sums)
    want = dict(line.split()[::-1] for line in sums.read_text().splitlines() if line.strip())
    for name, target in ASSETS.items():
        path = cache/name
        if not path.exists() or digest(path) != want[name]:
            print('download', name, flush=True)
            urllib.request.urlretrieve(BASE+name, path)
        if digest(path) != want[name]:
            raise SystemExit(f'{name}: checksum mismatch')
        target.mkdir(parents=True, exist_ok=True)
        with tarfile.open(path) as tar:
            for member in tar.getmembers():
                if not (target/member.name).exists():
                    tar.extract(member, target, filter='data')
        print('ready', name, '->', target, flush=True)


if __name__ == '__main__':
    main(offline='--offline' in sys.argv[1:])
