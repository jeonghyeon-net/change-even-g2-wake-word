import asyncio
import binascii
import os
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import left_codec as lc
from prepare_ota import build, bump_package_version


def response(seq, sid, body):
    crc = binascii.crc_hqx(body, 65535).to_bytes(2, 'little')
    return bytes([170, 18, seq, len(body)+2, 1, 1, sid, 0]) + body + crc


class Guards(unittest.TestCase):
    def test_artifacts(self):
        stock = (lc.ROOT/'firmware/2.5.1.12.bin').read_bytes()
        raw = lc.evenota.extract(stock, lc.KEY)
        lab = lc.evenota.replace_component(stock, lc.KEY, bump_package_version(build(raw)))
        with self.assertRaisesRegex(lc.Stop, 'artifact'):
            lc.prepare(stock, lab, b'raise AssertionError')
        source = b''
        with patch.object(lc, 'FLASHER', lc.sha256(source).hexdigest()):
            for a, b in ((stock, stock), (stock, lab[:-1]), (lab, lab)):
                with self.assertRaises(lc.Stop):
                    lc.prepare(a, b, source)
            _, header, payload = lc.prepare(stock, lab, source)
            self.assertEqual(header + payload, lab[176:330188])
            with self.assertRaisesRegex(lc.Stop, 'codec digest'):
                lc.check_codec(header[::-1], payload)
            with patch.object(lc, 'CODEC', ''):
                with self.assertRaisesRegex(lc.Stop, 'codec digest'):
                    lc.prepare(stock, lab, source)

    def test_fault_environment(self):
        for key in ('G2_LOSS_RATE', 'G2_FAULT_BLOCK', 'G2_FAULT_COMPONENT', 'G2_FAULT_MODE'):
            with patch.dict(os.environ, {key: '1'}), self.assertRaisesRegex(lc.Stop, 'fault'):
                lc.prepare(b'', b'', b'')

    def test_target(self):
        dev = SimpleNamespace(address='left', name='_L_', details={'path': '/org/bluez/hci0/dev_left'})
        props = dict(Name='s "_L_"', Address='s "left"', AddressType='s "random"',
                     Bonded='b true', Paired='b true', Connected='b false')

        def check(name='_L_', side='left', address='left', **changes):
            lc.check_target(dev, name, address, side, False, (props | changes).__getitem__)

        check()
        for changes in (dict(side='right'), dict(name='_R_'), dict(address='other'), dict(Bonded='b false'),
                        dict(Paired='b false'), dict(Connected='b true'), dict(AddressType='s "public"'),
                        dict(Address='s "other"'), dict(Name='_R_')):
            with self.subTest(changes=changes), self.assertRaises(lc.Stop):
                check(**changes)
        dev.name = ''
        with self.assertRaises(lc.Stop):
            check(name='', Name='s ""')

    def test_versions(self):
        info = b'Software version: [2.5.1.12]\r\nCodec version: [0.0.2.6]'
        self.assertEqual(lc.check_versions(info, send=True), '0.0.2.6')
        updated = info.replace(b'2.6', b'2.7')
        self.assertEqual(lc.check_versions(updated), '0.0.2.7')
        with self.assertRaisesRegex(lc.Stop, 'stock codec required'):
            lc.check_versions(updated, send=True)
        for bad in (b'', info*2, info.replace(b'2.6', b'0.0'), info.replace(b'12', b'11'), info[:-3]):
            with self.assertRaises(lc.Stop):
                lc.check_versions(bad)

    def test_live_capacity(self):
        with patch.object(lc.subprocess, 'check_output') as query:
            for mtu in (242, 243, 247):
                query.return_value = f'q {mtu}\n'
                self.assertEqual(lc.data_capacity('/data'), mtu-3)
            for bad in ('q 22', 'q 518', 's 247', 'q ２４７', '', 'q 247 invalid'):
                query.return_value = bad
                with self.assertRaises(lc.Stop):
                    lc.data_capacity('/data')
            query.side_effect = TimeoutError
            with self.assertRaises(TimeoutError):
                lc.data_capacity('/data')

    def test_ack(self):
        for seq, sid, body in ((1, 192, b'\0\0'), (3, 193, b'\2\0'), (84, 192, b'\3\x08'),
                               (None, 128, b'\x08\x04\x10\x01\x1a\0')):
            good = response(seq or 26, sid, body)
            lc.check_ack(('rx', good), 'rx', seq, sid, body)
            with self.assertRaises(lc.Stop):
                lc.check_ack(('other', good), 'rx', seq, sid, body)
            for i in range(len(good)):
                if seq is None and i == 2:
                    continue
                bad = bytearray(good)
                bad[i] ^= 1
                with self.assertRaises(lc.Stop):
                    lc.check_ack(('rx', bad), 'rx', seq, sid, body)
            for bad in (good[:-1], good+b'\0', response(seq or 26, sid, body[:-1]+b'\x07')):
                with self.assertRaises(lc.Stop):
                    lc.check_ack(('rx', bad), 'rx', seq, sid, body)


class Transfer(unittest.IsolatedAsyncioTestCase):
    async def test_connection_lifecycle(self):
        class Client:
            def __init__(self, found, timeout, disconnected_callback):
                self.disconnect = disconnected_callback

            async def __aenter__(self):
                self.disconnect(self)
                self.is_connected = True
                return self

            async def __aexit__(self, *args):
                self.is_connected = False

        guards = []
        with redirect_stdout(StringIO()), self.assertRaisesRegex(lc.Stop, 'disconnected'):
            async with lc.connection(Client, None, guards.append) as (session, writes):
                session.clean()
                session.client.disconnect(session.client)
                self.assertIsNone(session.notes.get_nowait())
                session.clean()
        self.assertEqual(guards, [False, True, False])

    @classmethod
    def setUpClass(cls):
        cls.g = SimpleNamespace(DATA=('data', 'tx', 'rx'), CTRL=('ctrl', 'ctx', 'crx'),
                                _reset_seq=lambda: None, _nextseq=lambda: 3,
                                auth_frames=lambda: (1, [b'xx\x01auth']),
                                ctrl_frames=lambda op, data=b'', seq=None: [b'xx'+bytes([op+1, op])+data],
                                data_frames=lambda block, seq: [b'xx\x03first', b'xx\x03last'])

    async def simulate(self, fault=None):
        self.writes = []
        client = SimpleNamespace(is_connected=True, start_notify=AsyncMock())

        async def write(uuid, frame):
            self.writes.append((uuid, frame))
            n = len(self.writes)
            if n == 1:
                session.notes.put_nowait(('crx', response(26, 128, b'\x08\x04\x10\x01\x1a\0')))
                return
            if n == 2 and fault == 'begin':
                session.notes.put_nowait(('rx', response(1, 192, b'\0\x08')))
                return
            if n == 5 and fault == 'write':
                raise OSError
            if n in (4, 5) and not (n == 4 and fault == 'early'):
                return
            if n == 6 and fault == 'disconnect':
                session.disconnected(client)
                return
            if n == 6 and fault == 'timeout':
                session.notes.get = AsyncMock(side_effect=TimeoutError)
                return
            if n == 7 and fault == 'end':
                raise OSError
            op = frame[2]-1
            status = 8 if op == 3 else 0
            if n == 6 and fault == 'nak':
                status = 3
            ack = response(op+1, 193 if op == 2 else 192, bytes([op, status]))
            session.notes.put_nowait(('rx', ack))
            if n == 6 and fault == 'duplicate':
                session.notes.put_nowait(('rx', ack))

        session = lc.Session(client, write)
        self.output = StringIO()
        with patch.object(asyncio, 'sleep', new_callable=AsyncMock), redirect_stdout(self.output):
            await session.transfer(self.g, b'header', b'payload')

    async def test_one_pass(self):
        await self.simulate()
        self.assertEqual(len(self.writes), 7)
        self.assertEqual(self.writes[2], ('tx', b'xx\x02\x01header'))
        self.assertEqual(self.writes[-1], ('tx', b'xx\x04\x03'))

    async def test_stop(self):
        for fault, count in [('begin', 2), ('early', 4), ('write', 5), ('nak', 6), ('duplicate', 6),
                             ('disconnect', 6), ('timeout', 6), ('end', 7)]:
            with self.subTest(fault=fault):
                with self.assertRaises((lc.Stop, TimeoutError, OSError)):
                    await self.simulate(fault)
                self.assertEqual(len(self.writes), count)
                self.assertEqual('END unconfirmed' in self.output.getvalue(), fault == 'end')

    @unittest.skipUnless(os.environ.get('G2_TEST_FLASHER'), 'optional pinned g2flash.py')
    async def test_real_frames(self):
        stock = (lc.ROOT/'firmware/2.5.1.12.bin').read_bytes()
        raw = lc.evenota.extract(stock, lc.KEY)
        lab = lc.evenota.replace_component(stock, lc.KEY, bump_package_version(build(raw)))
        g, header, payload = lc.prepare(stock, lab, Path(os.environ['G2_TEST_FLASHER']).read_bytes())
        client = SimpleNamespace(is_connected=True, start_notify=AsyncMock())
        blocks = []
        group = bytearray()
        controls = []

        async def write(uuid, frame):
            seq, size, total, index, sid, flag = frame[2:8]
            self.assertEqual(frame[:2], b'\xaa\x21')
            self.assertEqual(len(frame), size+8)
            self.assertLessEqual(size, 232)
            self.assertEqual(flag, 0)
            self.assertEqual(uuid, g.CTRL[1] if sid == 128 else g.DATA[1])
            self.assertEqual(len(group), (index-1)*232)
            group.extend(frame[8:])
            if index < total:
                return
            body = bytes(group[:-2])
            self.assertEqual(binascii.crc_hqx(body, 65535), int.from_bytes(group[-2:], 'little'))
            group.clear()
            if sid == 128:
                session.notes.put_nowait((g.CTRL[2], response(9, sid, body[:4]+b'\x1a\0')))
                return
            if sid == 192:
                controls.append(body)
                self.assertEqual(seq, len(controls))
                op = body[0]
                if op == 2:
                    return
            else:
                self.assertEqual(sid, 193)
                self.assertEqual(seq, len(blocks)+3)
                blocks.append(body)
                op = 2
            session.notes.put_nowait((g.DATA[2], response(seq, sid, bytes([op, 8 if op == 3 else 0]))))

        session = lc.Session(client, write)
        with patch.object(asyncio, 'sleep', new_callable=AsyncMock), redirect_stdout(StringIO()):
            await session.transfer(g, header, payload)
        self.assertEqual(controls, [b'\0', b'\1'+header] + [b'\2']*81 + [b'\3'])
        self.assertEqual(blocks, [payload[i:i+4096] for i in range(0, len(payload), 4096)])
