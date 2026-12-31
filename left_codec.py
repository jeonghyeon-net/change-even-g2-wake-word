"""Linux, one bonded left lens, one pinned codec. No reset or OTA retry."""
import argparse
import asyncio
import binascii
import fcntl
import logging
import os
import re
import stat
import subprocess
import sys
from contextlib import asynccontextmanager
from hashlib import sha256
from pathlib import Path
from types import ModuleType

from prepare_ota import FLASHER, KEY, ROOT, evenota

STOCK = '1d839251ef2e765e5a67c6316e7154860a2c60978ef3fa3710488d1a2c5ba5ce'
LAB = 'f5d6ccc5486c13a5b263e9edd0c7f8f26ab84ba8a25d1d2b3a1efc9a9739ef6f'
CODEC = 'f5a10af03cf3490caa130d33f0e00c2577350db9cbdaef8f45e481248e2a066c'
HEADER = '02b54a801044305251f4da283e6ddac5c00e51b88b52e68e3d75fbac883e4061'
NUS = tuple(f'6e40000{i}-b5a3-f393-e0a9-e50e24dcca9e' for i in (1, 2, 3))
LOCK = '/tmp/even-left-recovery.lock'


class Stop(RuntimeError):
    pass


def require(ok, reason):
    if not ok:
        raise Stop(reason)


def prepare(stock, lab, source):
    require(not any(k.startswith(('G2_FAULT_', 'G2_LOSS_')) for k in os.environ), 'fault injection')
    for blob, digest in ((stock, STOCK), (lab, LAB), (source, FLASHER)):
        require(sha256(blob).hexdigest() == digest, 'artifact digest')
    [seg] = [s for s in evenota.validate(lab) if s.name == KEY]
    header = lab[seg.offset:seg.payload_offset]
    payload = seg.payload(lab)
    check_codec(header, payload)
    g = ModuleType('offline_g2flash')
    g.__file__ = 'g2flash.py'
    exec(compile(source, g.__file__, 'exec'), vars(g))
    return g, header, payload


def check_codec(header, payload):
    require(sha256(header).hexdigest() == HEADER and sha256(payload).hexdigest() == CODEC, 'codec digest')


def check_target(dev, local_name, left, side, connected, prop):
    require(side == 'left' and dev.address == left, 'not exact left')
    require(dev.details['path'] == '/org/bluez/hci0/dev_' + left.replace(':', '_'), 'wrong adapter')
    names = (local_name or '', dev.name or '', prop('Name'))
    require(any('_L_' in n for n in names) and all('_R_' not in n for n in names), 'side conflict')
    require(prop('Address') == f's "{left}"' and prop('AddressType') == 's "random"', 'identity')
    require(prop('Paired') == prop('Bonded') == 'b true', 'not bonded')
    require(prop('Connected') == ('b true' if connected else 'b false'), 'connection state')


def check_versions(info, *, send=False):
    require(info, 'no AT^INFO bytes')
    versions = re.findall(rb'(?i)\b(Software|Codec)\b[^0-9\r\n]{0,24}(\d+(?:\.\d+){3})(?![.\w])',
                          bytes(info).replace(b'\0', b''))
    parsed = sorted((k.lower(), v) for k, v in versions)
    require((b'codec', b'0.0.0.0') not in parsed, 'codec 0.0.0.0')
    require([k for k, _ in parsed] == [b'codec', b'software'], 'unrecognized AT^INFO versions')
    codec, software = (v for _, v in parsed)
    require(software == b'2.5.1.12' and codec in (b'0.0.2.6', b'0.0.2.7'), 'unexpected versions')
    require(not send or codec == b'0.0.2.6', 'stock codec required before transfer')
    return codec.decode('ascii')


def data_capacity(path):
    value = subprocess.check_output(['busctl', '--system', 'get-property', 'org.bluez', path,
                                     'org.bluez.GattCharacteristic1', 'MTU'], text=True,
                                    timeout=2, stderr=subprocess.DEVNULL).strip()
    mtu = re.fullmatch(r'q ([0-9]{2,3})', value)
    require(mtu and 23 <= int(mtu[1]) <= 517, 'invalid DATA MTU')
    return int(mtu[1]) - 3


def check_ack(note, channel, seq, sid, expected):
    uuid, frame = note
    require(uuid == channel and frame[:2] == b'\xaa\x12' and len(frame) == 10 + len(expected), 'ACK envelope')
    require(seq is None or frame[2] == seq, 'ACK sequence')
    require(frame[3:8] == bytes([len(expected)+2, 1, 1, sid, 0]), 'ACK metadata')
    require(binascii.crc_hqx(frame[8:-2], 65535) == int.from_bytes(frame[-2:], 'little'), 'ACK CRC')
    require(frame[8:-2] == expected, 'unexpected ACK or rejection')


class Session:
    def __init__(self, client, write):
        self.client = client
        self.write = write
        self.notes = asyncio.Queue()
        self.lost = False

    def notify(self, char, data):
        self.notes.put_nowait((char.uuid, bytes(data)))

    def disconnected(self, _):
        self.lost = True
        self.notes.put_nowait(None)

    def clean(self):
        require(not self.lost and self.client.is_connected, 'disconnected')
        require(self.notes.empty(), 'unsolicited or duplicate notification')

    async def exchange(self, channel, frames, sid, expected):
        for frame in frames:
            self.clean()
            async with asyncio.timeout(4):
                await self.write(channel[1], frame)
            await asyncio.sleep(0.0216)
        async with asyncio.timeout(8 if sid == 0xc0 else 4):
            note = await self.notes.get()
        require(note is not None, 'disconnected')
        check_ack(note, channel[2], None if sid == 0x80 else frames[0][2], sid, expected)
        self.clean()

    async def transfer(self, g, header, payload):
        for channel in (g.DATA, g.CTRL):
            self.clean()
            await self.client.start_notify(channel[2], self.notify)
        await asyncio.sleep(2.5)
        g._reset_seq()
        magic, auth = g.auth_frames()
        print('auth', flush=True)
        await self.exchange(g.CTRL, auth, 0x80, bytes([8, 4, 16, magic, 26, 0]))
        g._reset_seq()
        print('BEGIN', flush=True)
        await self.exchange(g.DATA, g.ctrl_frames(0), 0xc0, b'\0\0')
        print('FILE_CHECK', flush=True)
        await self.exchange(g.DATA, g.ctrl_frames(1, header), 0xc0, b'\x01\0')
        for i in range(0, len(payload), 4096):
            seq = g._nextseq()
            group = g.ctrl_frames(2, seq=seq) + g.data_frames(payload[i:i+4096], seq=seq)
            print('codec block', i//4096+1, flush=True)
            await self.exchange(g.DATA, group, 0xc1, b'\x02\0')
        print('END attempt', flush=True)
        try:
            await self.exchange(g.DATA, g.ctrl_frames(3), 0xc0, b'\x03\x08')
        except (Exception, asyncio.CancelledError):
            print('END unconfirmed; do not retry', flush=True)
            raise
        print('codec END 8; activation not verified', flush=True)
        await asyncio.sleep(3)
        self.clean()


@asynccontextmanager
async def connection(client_type, found, guard):
    session = None

    def disconnected(client):
        if session is None:
            print('link lost during connection setup', flush=True)
        else:
            session.disconnected(client)

    guard(False)
    client = client_type(found, timeout=20, disconnected_callback=disconnected)
    writes = {}

    async def write(uuid, frame):
        from dbus_fast import Message, MessageType, Variant
        session.clean()
        # Bleak 3.1 retries WriteValue on InProgress. Issue just one call instead.
        reply = await client._backend._bus.call(Message(
            destination='org.bluez', path=writes[uuid], interface='org.bluez.GattCharacteristic1',
            member='WriteValue', signature='aya{sv}', body=[frame, {'type': Variant('s', 'command')}]))
        require(reply.message_type == MessageType.METHOD_RETURN, 'WriteValue failed')

    try:
        async with client:
            session = Session(client, write)
            session.clean()
            guard(True)
            yield session, writes
            session.clean()
            print('local disconnect requested', flush=True)
    finally:
        pending = sys.exception()
        try:
            guard(False)
        except Exception:
            print('BlueZ left disconnect unverified', flush=True)
            if pending is None:
                raise
        else:
            print('BlueZ left disconnected', flush=True)


async def run(left, prepared, send):
    from bleak import BleakClient, BleakScanner

    require(re.fullmatch(r'(?:[A-F0-9]{2}:){5}[A-F0-9]{2}', left), 'left address required on stdin')
    found = await BleakScanner.find_device_by_filter(
        lambda d, a: d.address == left and '_L_' in (a.local_name or d.name or ''), timeout=25)
    require(found is not None, 'left not advertising')
    path = found.details['path']

    def guard(connected):
        def prop(key):
            return subprocess.check_output(['busctl', '--system', 'get-property', 'org.bluez', path,
                                            'org.bluez.Device1', key], text=True, timeout=2,
                                           stderr=subprocess.DEVNULL).strip()
        check_target(found, found.details['props'].get('Name'), left, 'left', connected, prop)

    async with connection(BleakClient, found, guard) as (session, writes):
        client = session.client
        g, header, payload = prepared
        for svc, rx, tx in (NUS, g.CTRL, g.DATA):
            for uuid, mode in ((rx, 'write-without-response'), (tx, 'notify')):
                char = client.services.get_characteristic(uuid)
                require(char and char.service_uuid == svc and char.obj[0].startswith(path + '/')
                        and mode in char.properties, 'GATT mismatch')
                if uuid == rx:
                    writes[uuid] = char.obj[0]
        info = bytearray()
        await client.start_notify(NUS[2], lambda _, data: info.extend(data))
        await asyncio.sleep(1.5)
        require(not info, 'unexpected NUS data')
        session.clean()
        await session.write(NUS[1], b'AT^INFO')
        await asyncio.sleep(5)
        session.clean()
        await client.stop_notify(NUS[2])
        codec = check_versions(info, send=send)
        session.clean()
        print('bonded left: software 2.5.1.12, codec', codec, flush=True)
        capacity = data_capacity(writes[g.DATA[1]])
        print('DATA command capacity:', capacity, flush=True)
        require(capacity >= 8 + g.CHUNK, 'DATA command size too small')
        if send:
            guard(True)
            check_codec(header, payload)
            await session.transfer(g, header, payload)


def main():
    os.umask(0o077)
    logging.disable(logging.CRITICAL)
    parser = argparse.ArgumentParser(allow_abbrev=False,
                                     description=__doc__ + ' Exact left address via stdin. Default: preflight only.')
    parser.add_argument('lab', type=Path)
    parser.add_argument('flasher', type=Path)
    parser.add_argument('--accept-permanent-loss-send-left-codec-once', metavar='LAB_SHA256', dest='accept')
    args = parser.parse_args()
    try:
        require(args.accept is None or args.accept == LAB, 'approval digest')
        with os.fdopen(os.open(LOCK, os.O_CREAT | os.O_NOFOLLOW | os.O_RDWR | os.O_NONBLOCK, 0o600), 'r+') as lock:
            st = os.fstat(lock.fileno())
            require(stat.S_ISREG(st.st_mode) and st.st_uid == os.getuid(), 'lock file')
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            prepared = prepare((ROOT/'firmware/2.5.1.12.bin').read_bytes(), args.lab.read_bytes(),
                               args.flasher.read_bytes())
            asyncio.run(asyncio.wait_for(run(sys.stdin.read().strip(), prepared, args.accept is not None), 150))
    except Exception as exc:
        print('STOP:', str(exc) if isinstance(exc, Stop) else type(exc).__name__, flush=True)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
