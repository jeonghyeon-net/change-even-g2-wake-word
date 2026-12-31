import json
import struct
import unittest
import zlib
from hashlib import sha256

from build_mix45 import build, KEY, evenota
from g2lab import apollo_pkg, fwpk, version
from prepare_ota import bump_package_version, ROOT
from verify_kit import _check_mix45, _codec_upgrade_summary, KitError


class CodecIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ota = (ROOT / 'firmware/2.5.1.12.bin').read_bytes()
        cls.raw = evenota.extract(cls.ota, KEY)
        cls.lab = bump_package_version(build(cls.raw))

    def check_image(self, raw, expected):
        c = fwpk.Container.parse(raw)
        self.assertEqual(c.build(), raw)
        self.assertEqual(c.version, expected)
        data = c.by_name('fw').data
        self.assertEqual(data[:12], b'BINH\xaa\x55\xaa\x55' + struct.pack('<I', expected))
        self.assertTrue(version.check_consistency(c)['consistent'])
        self.assertEqual(len(version.banner_versions(c)), 2)
        if len(data) >= 290808:
            self.assertEqual(data[-36:-28], b'FINT\x00\x00\x01\x00')
            for offset, size, crc in struct.iter_unpack('<III', data[-28:-4]):
                self.assertEqual(crc, zlib.crc32(data[offset:offset+size]))
            self.assertEqual(data[-4:], struct.pack('<I', zlib.crc32(data[-36:-4])))

    def test_all_layouts(self):
        seen = set()
        for row in json.loads((ROOT / 'firmware/index.json').read_bytes()):
            if row['codec'] in seen:
                continue
            seen.add(row['codec'])
            ota = (ROOT / 'firmware' / (row['version'] + '.bin')).read_bytes()
            raw = evenota.extract(ota, KEY)
            self.assertEqual(sha256(raw).hexdigest(), row['codec'])
            v = fwpk.Container.parse(raw).version
            for data in (raw, build(raw)):
                self.check_image(data, v)
                bumped = bump_package_version(data)
                self.check_image(bumped, v+1)
                if data != raw:
                    _check_mix45(raw, data)
                    _check_mix45(raw, bumped)
        self.assertEqual(len(seen), 7)

    def test_original_failure_even_with_valid_outer_and_trailer_crc(self):
        stock = fwpk.Container.parse(self.raw).by_name('fw').data
        for source in (self.raw, build(self.raw)):
            c = fwpk.Container.parse(source)
            fw = c.by_name('fw')
            fw.data = fw.data[:-36].replace(b'0.0.2.6\0', b'0.0.2.7\0') + stock[-36:]
            c.version += 1
            broken = c.build()
            self.assertTrue(all(x['ok'] for x in fwpk.Container.parse(broken).verify()))
            self.assertEqual(zlib.crc32(fw.data[-36:-4]), int.from_bytes(fw.data[-4:], 'little'))
            for p, size, crc in struct.iter_unpack('<III', fw.data[-28:-4]):
                self.assertNotEqual(crc, zlib.crc32(fw.data[p:p+size]))
            with self.assertRaisesRegex(ValueError, 'BINH'):
                fwpk.check_firmware(fw.data, c.version)
            with self.assertRaisesRegex(ValueError, 'FINT'):
                fwpk.check_firmware(fw.data, 0x206)
            trial = evenota.replace_component(self.ota, KEY, broken)
            with self.assertRaisesRegex(KitError, 'BINH'):
                _codec_upgrade_summary(self.ota, trial)
            if source != self.raw:
                self.assertEqual(sha256(trial).hexdigest(),
                                 '8f5bb1678e32202d67e1a63052dff85b8324246e2cc4267bbabd10c1a7da6015')

    def test_reject_damage_before_rebuilding(self):
        for pos in (0, 4, 8, 512, 39016, 245892, -50, *range(-36, 0, 4)):
            with self.subTest(pos=pos):
                c = fwpk.Container.parse(self.raw)
                fw = c.by_name('fw')
                data = bytearray(fw.data)
                data[pos] ^= 1
                fw.data = bytes(data)
                with self.assertRaises(ValueError):
                    bump_package_version(c.build())
        c = fwpk.Container.parse(self.raw)
        c.by_name('fw').data = c.by_name('fw').data[:-36]
        with self.assertRaises(ValueError):
            bump_package_version(c.build())
        with self.assertRaisesRegex(ValueError, 'CRC'):
            bump_package_version(self.raw[:44] + bytes(4) + self.raw[48:])

    def test_reject_valid_crcs_on_unexpected_edits(self):
        for section, pos in [('fw', 128), ('fw', 74892), ('fw', 245892), ('boot', 128)]:
            c = fwpk.Container.parse(self.lab)
            s = c.by_name(section)
            buf = bytearray(s.data)
            buf[pos] ^= 1
            s.data = fwpk.refresh_fint(bytes(buf)) if section == 'fw' else bytes(buf)
            with self.assertRaises(KitError):
                _check_mix45(self.raw, c.build())
        trial = bytearray(evenota.replace_component(self.ota, KEY, self.lab))
        trial[32] ^= 1
        with self.assertRaisesRegex(KitError, 'outside'):
            _codec_upgrade_summary(self.ota, bytes(trial))

    def test_latest_ota(self):
        result = apollo_pkg.load_package(self.lab)
        self.assertTrue(result.ok)
        self.assertEqual(result.image_size, 291600)
        self.assertEqual(len(self.lab), 329884)
        trial = evenota.replace_component(self.ota, KEY, self.lab)
        self.assertEqual(sha256(trial).hexdigest(),
                         'f5d6ccc5486c13a5b263e9edd0c7f8f26ab84ba8a25d1d2b3a1efc9a9739ef6f')
        self.assertEqual(evenota.replace_component(trial, KEY, self.raw), self.ota)
        self.assertEqual(_codec_upgrade_summary(self.ota, trial)['lab_version'], '0.0.2.7')
