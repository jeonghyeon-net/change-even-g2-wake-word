"""Build only the offline mix45 codec, never a flashable OTA."""
import argparse
import json
from hashlib import sha256
from pathlib import Path

from check31 import apply
from g2lab.portable import KEY, evenota, process

PATCH = Path(__file__).resolve().parent / 'patches/mix45.raw'
DIGEST = '7d60c590a6d0e1504c8eb56a5ad37a952e108b89dea6535bac0154b753a240d1'


def build(source):
    if not __debug__:
        raise RuntimeError('Do not disable firmware checks with -O')
    patch = PATCH.read_bytes()
    if sha256(patch).hexdigest() != DIGEST:
        raise ValueError('Unexpected mix45 patch')
    raw = evenota.extract(source, KEY) if source.startswith(evenota.MAGIC) else source
    index = json.loads((PATCH.parents[1] / 'firmware/index.json').read_bytes())
    if sha256(raw).hexdigest() not in {row['codec'] for row in index}:
        raise ValueError('Not an indexed stock codec')
    if process(source, process(source)) != source:
        raise ValueError('Stock round trip failed')
    if source.startswith(b'EVENOTA\0'):
        trial = apply(raw, patch, True, True)
        packed = evenota.replace_component(source, KEY, trial)
        if evenota.extract(packed, KEY) != trial or evenota.replace_component(packed, KEY, raw) != source:
            raise ValueError('OTA restoration failed')
        return trial
    return apply(source, patch, True, True)


def save(source, directory):
    trial = build(source)
    digest = sha256(trial).hexdigest()
    path = directory / f'LAB_ONLY_{digest[:12]}.fwpk.test'
    with path.open('xb') as out:
        out.write(trial)
    if path.read_bytes() != trial:
        raise OSError('Output verification failed')
    return path, digest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stock', type=Path)
    parser.add_argument('--dir', type=Path, default=Path.cwd())
    args = parser.parse_args()
    try:
        print(*save(args.stock.read_bytes(), args.dir))
    except (OSError, ValueError, RuntimeError, AssertionError) as exc:
        parser.error(str(exc) or 'Firmware validation failed')
