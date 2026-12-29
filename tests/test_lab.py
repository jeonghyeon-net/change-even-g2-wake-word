"""Offline verification suite. Run: python3 -m unittest discover -s tests -v"""

from __future__ import annotations

import os
import struct
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from g2lab import apollo_pkg, evenota, fwpk, kws, version  # noqa: E402

CODEC = os.path.join(ROOT, "data", "codec.bin")
STOCK = os.path.join(ROOT, "data", "stock.bin")


def load():
    with open(CODEC, "rb") as fh:
        return fh.read()


def load_stock():
    with open(STOCK, "rb") as fh:
        return fh.read()


class TestFwpk(unittest.TestCase):
    def setUp(self):
        self.raw = load()
        self.container = fwpk.Container.parse(self.raw)

    def test_layout(self):
        self.assertEqual([s.type for s in self.container.sections], [1, 2])
        self.assertEqual(self.container.version, 0x203)
        boot = self.container.by_name("boot")
        fw = self.container.by_name("fw")
        self.assertEqual((boot.offset, boot.size), (0x30, 38236))
        self.assertEqual((fw.offset, fw.size), (0x958C, 287808))
        # Sections tile the image exactly, no gaps, no padding.
        self.assertEqual(boot.offset + boot.size, fw.offset)
        self.assertEqual(fw.offset + fw.size, len(self.raw))

    def test_crc32_is_ieee(self):
        for row in self.container.verify():
            self.assertTrue(row["ok"], row)

    def test_roundtrip_is_byte_identical(self):
        self.assertEqual(self.container.build(), self.raw)

    def test_rejects_bad_magic(self):
        with self.assertRaises(fwpk.FwpkError):
            fwpk.Container.parse(b"NOPE" + self.raw[4:])

    def test_rejects_truncated(self):
        with self.assertRaises(fwpk.FwpkError):
            fwpk.Container.parse(self.raw[:0x2000])

    def test_detects_corrupted_payload(self):
        fw = self.container.by_name("fw")
        broken = bytearray(self.raw)
        broken[fw.offset + 0x100] ^= 0xFF  # header CRC left untouched
        report = {row["section"]: row for row in fwpk.Container.parse(bytes(broken)).verify()}
        self.assertFalse(report["fw"]["ok"])
        self.assertTrue(report["boot"]["ok"])

    def test_flash_limit(self):
        fw = self.container.by_name("fw")
        oversized = fwpk.replace_section(
            self.container, fwpk.SEC_FW, fw.data + b"\0" * fwpk.CHIP_FLASH_LIMIT
        )
        with self.assertRaises(fwpk.FwpkError):
            oversized.build()
        # The real image must sit under the 80 x 4 KiB ceiling.
        self.assertLess(len(self.raw), fwpk.CHIP_FLASH_LIMIT)


class TestKeywords(unittest.TestCase):
    def setUp(self):
        self.container = fwpk.Container.parse(load())
        self.fw = self.container.by_name("fw")
        self.tables = kws.find_tables(self.fw.data)

    def test_single_table_found(self):
        self.assertEqual(len(self.tables), 1)
        self.assertEqual(len(self.tables[0]), 2)
        self.assertEqual(self.tables[0][0].offset, 0xF704)
        self.assertEqual(self.tables[0][1].offset, 0xF75C)

    def test_stock_fields(self):
        hey, hi = self.tables[0]
        self.assertEqual(hey.name, "hey_even")
        self.assertEqual((hey.count, hey.data_offset, hey.keyword_id, hey.enabled), (2, 0x237, 100, 1))
        self.assertEqual(hi.name, "hi_even")
        self.assertEqual((hi.count, hi.data_offset, hi.keyword_id, hi.enabled), (2, 0x1CC, 101, 1))
        self.assertEqual(hey.u16_pair, (54, 54))
        self.assertEqual(hi.u16_pair, (54, 54))

    def test_records_are_88_bytes_apart(self):
        hey, hi = self.tables[0]
        self.assertEqual(hi.offset - hey.offset, kws.RECORD_SIZE)

    def test_rename_keeps_size_and_reparses(self):
        hey = self.tables[0][0]
        data = kws.patch_record(self.fw.data, hey, name="go_re_ya")
        self.assertEqual(len(data), len(self.fw.data))
        again = kws.parse_record(data, hey.offset)
        self.assertEqual(again.name, "go_re_ya")
        self.assertEqual(again.data_offset, hey.data_offset)
        self.assertEqual(again.keyword_id, hey.keyword_id)

    def test_rename_preserves_neighbour(self):
        hey, hi = self.tables[0]
        data = kws.patch_record(self.fw.data, hey, name="goh_deh_yah")
        self.assertEqual(kws.parse_record(data, hi.offset).name, "hi_even")

    def test_rejects_long_or_invalid_names(self):
        hey = self.tables[0][0]
        for bad in ("x" * 32, "Go_Re_Ya", "go re ya", "1go", ""):
            with self.assertRaises(kws.KeywordError):
                kws.patch_record(self.fw.data, hey, name=bad)

    def test_patch_pointing_at_new_data(self):
        hey = self.tables[0][0]
        data = kws.patch_record(self.fw.data, hey, data_offset=0xC0FFEE, count=3, enabled=0)
        again = kws.parse_record(data, hey.offset)
        self.assertEqual((again.data_offset, again.count, again.enabled), (0xC0FFEE, 3, 0))


class TestApolloValidation(unittest.TestCase):
    def setUp(self):
        self.raw = load()

    def test_stock_image_accepted(self):
        result = apollo_pkg.load_package(self.raw)
        self.assertTrue(result.ok, result.errors)
        self.assertEqual((result.boot_size, result.fw_size), (38236, 287808))
        self.assertIn(
            "[codec.dfu]Firmware loaded successfully: boot=38236 bytes, fw=287808 bytes",
            result.log,
        )

    def test_renamed_image_accepted(self):
        container = fwpk.Container.parse(self.raw)
        fw = container.by_name("fw")
        hey = kws.find_tables(fw.data)[0][0]
        data = kws.patch_record(fw.data, hey, name="go_re_ya")
        blob = fwpk.replace_section(container, fwpk.SEC_FW, data).build()
        result = apollo_pkg.load_package(blob)
        self.assertTrue(result.ok, result.errors)
        self.assertEqual(len(blob), len(self.raw))

    def test_bad_magic_rejected(self):
        result = apollo_pkg.load_package(b"NOPE" + self.raw[4:])
        self.assertFalse(result.ok)
        self.assertTrue(any("Invalid firmware package magic" in line for line in result.log))

    def test_stale_crc_rejected(self):
        fw = fwpk.Container.parse(self.raw).by_name("fw")
        # Keep the old header CRC by building manually from a doctored image.
        blob = bytearray(self.raw)
        blob[fw.offset] ^= 0x01
        result = apollo_pkg.load_package(bytes(blob))
        self.assertFalse(result.ok)
        self.assertTrue(
            any("FW firmware CRC32 verification failed" in line for line in result.log)
        )

    def test_missing_section_rejected(self):
        container = fwpk.Container.parse(self.raw)
        only_boot = fwpk.Container(version=container.version, sections=[container.sections[0]])
        result = apollo_pkg.load_package(only_boot.build())
        self.assertFalse(result.ok)
        self.assertTrue(
            any("Missing required firmware in package" in line for line in result.log)
        )


class TestVersion(unittest.TestCase):
    def setUp(self):
        self.raw = load()
        self.container = fwpk.Container.parse(self.raw)

    def test_render_parse_roundtrip(self):
        self.assertEqual(version.render(0x203), "0.0.2.3")
        self.assertEqual(version.parse("0.0.2.3"), 0x203)
        self.assertEqual(version.parse(version.render(0x01020304)), 0x01020304)
        for bad in ("1.2.3", "1.2.3.4.5", "a.b.c.d", "1.2.3.256", ""):
            with self.assertRaises(version.VersionError):
                version.parse(bad)

    def test_stock_header_matches_banners(self):
        info = version.check_consistency(self.container)
        self.assertTrue(info["consistent"], info["mismatched"])
        self.assertEqual(info["header"], "0.0.2.3")
        self.assertEqual(len(info["banners"]), 2)
        self.assertEqual({section for section, _, _ in info["banners"]}, {"fw"})

    def test_set_version_patches_header_and_banners(self):
        patched = version.set_version(self.container, 0x204)
        blob = patched.build()
        self.assertEqual(len(blob), len(self.raw))
        reparsed = fwpk.Container.parse(blob)
        self.assertEqual(reparsed.version, 0x204)
        info = version.check_consistency(reparsed)
        self.assertTrue(info["consistent"], info["mismatched"])
        self.assertEqual(info["header"], "0.0.2.4")
        # Only the version byte, the two banner last-chars and the fw entry CRC
        # moved: nothing was resized or shifted.
        fw = self.container.by_name("fw")
        info = version.check_consistency(self.container)
        banner_last = {fw.offset + offset + 6 for _, offset, _ in info["banners"]}
        fw_crc_field = 0x10 + 16 * 1 + 12  # offset of section 1's crc32 in the table
        expected = {0x04} | set(range(fw_crc_field, fw_crc_field + 4)) | banner_last
        diffs = {i for i, (a, b) in enumerate(zip(blob, self.raw)) if a != b}
        self.assertEqual(diffs, expected)

    def test_header_only_bump_is_detected(self):
        # This is the boot-loop trap: header says 0.0.2.4, codec still reports 0.0.2.3.
        patched = version.set_version(self.container, 0x204, keep_banners=True)
        info = version.check_consistency(patched)
        self.assertFalse(info["consistent"])
        self.assertEqual(len(info["mismatched"]), 2)

    def test_bumped_image_triggers_upgrade(self):
        patched = version.set_version(self.container, 0x204)
        blob = patched.build()
        self.assertTrue(apollo_pkg.load_package(blob).ok)
        self.assertTrue(apollo_pkg.decide_upgrade(0x204, self.container.version))
        self.assertFalse(apollo_pkg.decide_upgrade(self.container.version, self.container.version))

    def test_rename_plus_bump_still_valid(self):
        fw = self.container.by_name("fw")
        hey = kws.find_tables(fw.data)[0][0]
        data = kws.patch_record(fw.data, hey, name="go_re_ya")
        patched = version.set_version(
            fwpk.replace_section(self.container, fwpk.SEC_FW, data), 0x204
        )
        blob = patched.build()
        self.assertEqual(len(blob), len(self.raw))
        result = apollo_pkg.load_package(blob)
        self.assertTrue(result.ok, result.errors)
        reparsed = fwpk.Container.parse(blob)
        self.assertTrue(version.check_consistency(reparsed)["consistent"])
        records = kws.find_tables(reparsed.by_name("fw").data)[0]
        self.assertEqual([r.name for r in records], ["go_re_ya", "hi_even"])


class TestEvenota(unittest.TestCase):
    def setUp(self):
        self.stock = load_stock()
        self.segments = evenota.parse(self.stock)

    def test_component_table(self):
        self.assertEqual(len(self.segments), 6)
        self.assertEqual(
            [s.name for s in self.segments],
            [
                "firmware/codec.bin",
                "firmware/ble_em9305.bin",
                "firmware/touch.bin",
                "firmware/box.bin",
                "ota/s200_bootloader.bin",
                "ota/s200_firmware_ota.bin",
            ],
        )
        self.assertEqual(self.segments[0].ps, 326092)

    def test_validate_stock(self):
        self.assertEqual(len(evenota.validate(self.stock)), 6)

    def test_crc32c_matches_stored(self):
        # Independent anchor: the stock TOC says the codec payload crc32c is this.
        self.assertEqual(evenota.crc32c(evenota.extract(self.stock, "firmware/codec.bin")), 0xBDCFEEAC)

    def test_extracted_codec_equals_data_file(self):
        self.assertEqual(evenota.extract(self.stock, "firmware/codec.bin"), load())

    def test_mainapp_preamble(self):
        main = next(s for s in self.segments if s.name == evenota.REQUIRED_SEGMENT)
        payload = main.payload(self.stock)
        self.assertEqual(struct.unpack_from("<I", payload, 0x14)[0], 0x438000)
        self.assertEqual(struct.unpack_from("<I", payload, 0)[0] & 0xFFFFFF, main.ps)

    def test_identity_replace_is_byte_identical(self):
        codec = evenota.extract(self.stock, "firmware/codec.bin")
        self.assertEqual(evenota.replace_component(self.stock, "firmware/codec.bin", codec), self.stock)

    def test_patched_codec_round_trips(self):
        container = fwpk.Container.parse(load())
        fw = container.by_name("fw")
        hey = kws.find_tables(fw.data)[0][0]
        data = kws.patch_record(fw.data, hey, name="go_re_ya")
        patched = version.set_version(fwpk.replace_section(container, fwpk.SEC_FW, data), 0x204)
        blob = patched.build()

        rebuilt = evenota.replace_component(self.stock, "firmware/codec.bin", blob)
        self.assertEqual(len(rebuilt), len(self.stock))
        evenota.validate(rebuilt)  # raises on any stale CRC / preamble problem
        self.assertEqual(evenota.extract(rebuilt, "firmware/codec.bin"), blob)
        # Only the codec component moved.
        for segment in evenota.parse(rebuilt)[1:]:
            original = next(s for s in self.segments if s.name == segment.name)
            self.assertEqual(segment.toc_crc, original.toc_crc)

    def test_stale_component_crc_rejected(self):
        broken = bytearray(self.stock)
        broken[self.segments[0].payload_offset + 0x100] ^= 0xFF
        with self.assertRaises(evenota.EvenotaError):
            evenota.validate(bytes(broken))

    def test_size_change_rejected(self):
        with self.assertRaises(evenota.EvenotaError):
            evenota.replace_component(self.stock, "firmware/codec.bin", b"\0" * 8)


if __name__ == "__main__":
    unittest.main()
