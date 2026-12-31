import json
import struct
import unittest
import zlib
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from g2lab import evenota, fwpk, version
from prepare_ota import bump_package_version
from verify_kit import CODEC, KitError, verify_files, verify_kit


def build_codec(package_version: int, model: bytes = b"model") -> bytes:
    banner = version.render(package_version).encode("ascii") + b"\0"
    return fwpk.Container(
        version=package_version,
        sections=[
            fwpk.Section(fwpk.SEC_BOOT, b"codec-boot"),
            fwpk.Section(fwpk.SEC_FW, model + b"|" + banner + b"tail"),
        ],
    ).build(check_limit=False)


def build_image(codec: bytes, bootloader: bytes = b"boot") -> bytes:
    payloads = [
        ("firmware/ble_em9305.bin", b"ble"),
        ("firmware/box.bin", b"box"),
        ("firmware/touch.bin", b"touch"),
        ("ota/s200_bootloader.bin", bootloader),
        ("ota/s200_firmware_ota.bin", None),
        (CODEC, codec),
    ]
    main = bytearray(0x100)
    struct.pack_into("<I", main, 0x14, evenota.APP_LOAD_ADDR)
    struct.pack_into("<I", main, 0, len(main))
    struct.pack_into("<I", main, 4, zlib.crc32(main[8:]) & 0xFFFFFFFF)
    payloads[-2] = ("ota/s200_firmware_ota.bin", bytes(main))
    count = len(payloads)
    cursor = (0x40 + count * 16 + 15) & ~15
    offsets = []
    for _, payload in payloads:
        offsets.append(cursor)
        cursor += 128 + len(payload)
    image = bytearray(cursor)
    image[:8] = evenota.MAGIC
    struct.pack_into("<I", image, 8, count)
    for index, ((name, payload), offset) in enumerate(zip(payloads, offsets)):
        crc = evenota.crc32c(payload)
        struct.pack_into(
            "<IIII", image, 0x40 + index * 16, index + 1, offset, 128 + len(payload), crc
        )
        struct.pack_into("<I", image, offset + 8, len(payload))
        struct.pack_into("<I", image, offset + 12, crc)
        image[offset + 48 : offset + 48 + len(name)] = name.encode("ascii")
        image[offset + 128 : offset + 128 + len(payload)] = payload
    return bytes(image)


class VerifyKitTests(unittest.TestCase):
    def setUp(self):
        self.version = "2.5.1.12"
        self.stock_codec = build_codec(0x203)
        self.lab_codec = build_codec(0x204, b"mode2")
        self.assertEqual(len(self.stock_codec), len(self.lab_codec))
        self.stock = build_image(self.stock_codec)
        self.lab = evenota.replace_component(self.stock, CODEC, self.lab_codec)
        self.index = self._write_index(self.stock)

    def _write_index(self, stock: bytes) -> Path:
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / "index.json"
        path.write_text(
            json.dumps(
                [
                    {
                        "version": self.version,
                        "sha256": sha256(stock).hexdigest(),
                        "codec": sha256(evenota.extract(stock, CODEC)).hexdigest(),
                    }
                ]
            )
        )
        return path

    def _files(self, stock: bytes, lab: bytes) -> dict[str, bytes]:
        stock_name = f"STOCK-{self.version}.bin"
        lab_name = f"LAB-goraeya-{self.version}.bin"
        hashes = {stock_name: sha256(stock).hexdigest(), lab_name: sha256(lab).hexdigest()}
        return {
            stock_name: stock,
            lab_name: lab,
            "hashes.json": json.dumps(hashes).encode(),
        }

    def test_valid_directory_and_zip(self):
        files = self._files(self.stock, self.lab)
        report = verify_files(files, self.version, self.index)
        self.assertEqual(report["changed_components"], [CODEC])
        self.assertTrue(report["bootloader_identical"])
        self.assertTrue(report["main_app_identical"])
        self.assertTrue(report["bootloader_included_in_ota"])
        self.assertGreater(report["main_app"]["bytes_below_safety_ceiling"], 0)
        self.assertEqual(report["codec"]["stock_version"], "0.0.2.3")
        self.assertEqual(report["codec"]["lab_version"], "0.0.2.4")
        self.assertTrue(report["codec"]["version_changed"])
        self.assertTrue(report["codec"]["upgrade_would_trigger_model"])
        self.assertFalse(report["ready_to_flash"])
        self.assertTrue(any("부트로더" in issue for issue in report["blocking_issues"]))
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for name, data in files.items():
                (directory / name).write_bytes(data)
            self.assertEqual(verify_kit(directory, self.version, self.index), report)
            archive = directory / "kit.zip"
            with ZipFile(archive, "w") as z:
                for name, data in files.items():
                    z.writestr(name, data)
            self.assertEqual(verify_kit(archive, self.version, self.index), report)
            (directory / "hashes.json").write_text("{}")
            with self.assertRaises(KitError):
                verify_kit(directory, self.version, self.index)

    def test_same_codec_version_is_reported_inert(self):
        lab_codec = build_codec(0x203, b"mode2")
        lab = evenota.replace_component(self.stock, CODEC, lab_codec)
        report = verify_files(self._files(self.stock, lab), self.version, self.index)
        self.assertFalse(report["codec"]["version_changed"])
        self.assertFalse(report["codec"]["upgrade_would_trigger_model"])
        self.assertTrue(any("코덱 패키지 버전이 순정과 같음" in issue for issue in report["blocking_issues"]))
        self.assertFalse(report["ready_to_flash"])

    def test_rejects_header_banner_mismatch(self):
        container = fwpk.Container.parse(self.stock_codec)
        mismatched = version.set_version(container, 0x204, keep_banners=True).build(
            check_limit=False
        )
        lab = evenota.replace_component(self.stock, CODEC, mismatched)
        with self.assertRaisesRegex(KitError, "header and version banners disagree"):
            verify_files(self._files(self.stock, lab), self.version, self.index)

    def test_rejects_bootloader_change(self):
        lab = evenota.replace_component(self.stock, "ota/s200_bootloader.bin", b"evil")
        with self.assertRaisesRegex(KitError, "must change only"):
            verify_files(self._files(self.stock, lab), self.version, self.index)

    def test_rejects_manifest_mismatch(self):
        files = self._files(self.stock, self.lab)
        files["hashes.json"] = json.dumps(
            {"STOCK-2.5.1.12.bin": "0" * 64, "LAB-goraeya-2.5.1.12.bin": "0" * 64}
        ).encode()
        with self.assertRaisesRegex(KitError, "SHA-256 mismatch"):
            verify_files(files, self.version, self.index)

    def test_rejects_wrong_stock_index(self):
        index = self._write_index(build_image(build_codec(0x203, b"other")))
        with self.assertRaisesRegex(KitError, "not the pinned digest"):
            verify_files(self._files(self.stock, self.lab), self.version, index)

    def test_bump_package_version_updates_header_and_banners(self):
        bumped = bump_package_version(self.stock_codec)
        self.assertEqual(len(bumped), len(self.stock_codec))
        container = fwpk.Container.parse(bumped)
        self.assertEqual(container.version, 0x204)
        info = version.check_consistency(container)
        self.assertTrue(info["consistent"])
        self.assertEqual(info["header"], "0.0.2.4")
        self.assertTrue(all(item["ok"] for item in container.verify()))

    def test_bump_package_version_rejects_inconsistent_codec(self):
        container = fwpk.Container.parse(self.stock_codec)
        mismatched = version.set_version(container, 0x204, keep_banners=True).build(
            check_limit=False
        )
        with self.assertRaisesRegex(ValueError, "already disagree"):
            bump_package_version(mismatched)


if __name__ == "__main__":
    unittest.main()
