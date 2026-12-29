"""Verify extracted kit, optionally discover BLE services. No OTA writes."""
import argparse
import asyncio
from hashlib import sha256
import json
from pathlib import Path
import re


def verify(folder, version):
    if not re.fullmatch(r'2\.\d+\.\d+\.\d+', version):
        raise ValueError('Expected G2 version such as 2.3.0.24')
    hashes = json.loads((folder/'hashes.json').read_bytes())
    if set(hashes) != {f'STOCK-{version}.bin', f'LAB-goraeya-{version}.bin'}:
        raise ValueError('Package does not match supplied version')
    for name, digest in hashes.items():
        data = (folder/name).read_bytes()
        if not data.startswith(b'EVENOTA\0') or sha256(data).hexdigest() != digest:
            raise ValueError(f'Invalid OTA: {name}')
    print('Both OTA hashes OK. Device version NOT read.')


async def inspect(scanner, client, pair):
    devices = await scanner.discover(timeout=10, return_adv=True)
    found = {}
    for dev, adv in devices.values():
        name = adv.local_name or dev.name or ''
        match = re.fullmatch(r'Even G2_\d+_([LR])_[0-9A-Fa-f]{6}', name)
        if match:
            found[dev.address.upper()] = (match[1], dev)
            print(name, dev.address)
    if not found:
        raise ValueError('No matching G2 advertisements')
    if not pair:
        return
    selected = []
    for side, address in zip('LR', pair, strict=True):
        actual, dev = found.get(address.upper(), (None, None))
        if actual != side:
            raise ValueError(f'Missing or incorrect side: {side}')
        selected.append(dev)
    base = '00002760-08c2-11e1-9073-0e8ac72e'
    for dev in selected:
        async with client(dev) as conn:
            for service, write, notify in [('1001','0001','0002'), ('5450','5401','5402')]:
                svc = conn.services.get_service(base+service)
                if not svc or not all(svc.get_characteristic(base+k) for k in (write, notify)):
                    raise ValueError('Missing G2 service or characteristic')
    print('Both BLE service sets found. No OTA started.')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('version')
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument('--scan', action='store_true')
    mode.add_argument('--check', nargs=2, metavar=('LEFT', 'RIGHT'))
    args = cli.parse_args()
    verify(Path(__file__).resolve().parent, args.version)
    if args.scan or args.check:
        from bleak import BleakClient, BleakScanner
        asyncio.run(inspect(BleakScanner, BleakClient, args.check))
