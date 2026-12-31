"""Offline compatibility check. A model match does not imply device compatibility."""
import argparse
import hashlib
import struct
import math
from pathlib import Path
from . import evenota, fwpk

KEY = 'firmware/codec.bin'
PREFIX = bytes.fromhex('010302000000003010cf016000000000')
MODEL = '7bd407a60d16aeb6ad1289184c8d75bad39dc7d7d3704cfea5ce9402e64ec387'
CMD, TOTAL, SIZE = 9164, 129964, 766


def locate(raw):
    c = fwpk.Container.parse(raw)
    if c.build(check_limit=False) != raw or sum(s.type == 2 for s in c.sections) != 1:
        raise ValueError('Non-canonical FWPK, bad CRC or ambiguous firmware')
    data = c.by_type(2).data
    if data.startswith(b'BINH') or len(data) in fwpk.FINT_SIZES | fwpk.LEGACY_SIZES:
        fwpk.check_firmware(data, c.version)
    start = data.find(PREFIX)
    if start < 0 or data.find(PREFIX, start + 1) >= 0:
        raise ValueError('Unknown or ambiguous NPU command signature')
    if hashlib.sha256(data[start:start+TOTAL]).hexdigest() != MODEL:
        raise ValueError('Model changed: require a new validated profile')
    return c, start + CMD


def process(raw, head=None):
    ota = raw.startswith(b'EVENOTA\0')
    if ota:
        if sum(s.name == KEY for s in evenota.validate(raw)) != 1:
            raise ValueError('Missing or duplicate codec')
        codec = evenota.extract(raw,KEY)
        if evenota.replace_component(raw,KEY,codec) != raw:
            raise ValueError('OTA roundtrip mismatch')
    else:
        codec = raw
    c, p = locate(codec)
    fw = c.by_type(2)
    old = fw.data[p:p+SIZE]
    if head is None:
        return old
    if len(head)!=SIZE or head[4:516]!=old[4:516] or not all(map(math.isfinite,struct.unpack_from('<ee',head))):
        raise ValueError('Expected same sparse layout and finite biases')
    fw.data = fw.data[:p]+head+fw.data[p+SIZE:]
    if fw.data.startswith(b'BINH'):
        fw.data = fwpk.refresh_fint(fw.data)
    result = c.build(check_limit=False)
    if len(result)!=len(codec):
        raise ValueError('Codec size changed')
    if fwpk.Container.parse(result).by_type(2).data != fw.data:
        raise ValueError('Readback failed')
    if ota:
        result = evenota.replace_component(raw,KEY,result)
        evenota.validate(result)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image',type=Path)
    parser.add_argument('--head',type=Path)
    parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    raw=args.image.read_bytes()
    old=process(raw)
    if process(raw,old)!=raw:
        raise ValueError('Head reinsertion mismatch')
    print('Known stock NPU; identical reinsertion. Runtime compatibility untested.')
    if args.head or args.out:
        if not args.head or not args.out or args.out.suffix!='.test':
            parser.error('Specify both --head FILE and --out NAME.test')
        out=process(raw,args.head.read_bytes())
        with args.out.open('xb') as f:
            f.write(out)

if __name__=='__main__': main()
