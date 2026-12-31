"""Offline verification of a G2 wake-word lab kit. Never connects to hardware.

Checks the pinned stock/LAB digests, every EVENOTA component, and that the
image changes only ``firmware/codec.bin``. Also reports the main-application
MRAM headroom and warns that the six-component OTA still includes the
bootloader as a transfer target.
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
import zlib
from hashlib import sha256
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from build_mix45 import DIGEST
from check31 import FIELDS
from g2lab import evenota, fwpk, portable, version
from g2lab.apollo_pkg import decide_upgrade

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "firmware" / "index.json"
CODEC = "firmware/codec.bin"
BOOTLOADER = "ota/s200_bootloader.bin"
MAIN = evenota.REQUIRED_SEGMENT


class KitError(ValueError):
    """The supplied kit is incomplete, mismatched, or changes unsafe bytes."""


def _readable_entries(path: Path, version: str) -> dict[str, bytes]:
    if path.is_dir():
        required = {
            f"STOCK-{version}.bin",
            f"LAB-goraeya-{version}.bin",
            "hashes.json",
        }
        missing = sorted(name for name in required if not (path / name).is_file())
        if missing:
            raise KitError(f"kit directory is missing: {missing}")
        return {name: (path / name).read_bytes() for name in sorted(required)}
    if not path.is_file():
        raise KitError(f"kit path does not exist: {path}")
    try:
        with ZipFile(path) as archive:
            names = archive.namelist()
            if len(names) != len(set(names)):
                raise KitError("kit ZIP contains duplicate entry names")
            for name in names:
                if not name or name.startswith("/") or "/" in name or "\\" in name:
                    raise KitError(f"unexpected path in kit ZIP: {name!r}")
            required = {
                f"STOCK-{version}.bin",
                f"LAB-goraeya-{version}.bin",
                "hashes.json",
            }
            missing = sorted(required - set(names))
            if missing:
                raise KitError(f"kit ZIP is missing: {missing}")
            return {name: archive.read(name) for name in sorted(required)}
    except BadZipFile as error:
        raise KitError(f"not a readable ZIP: {path}") from error


def _component_summary(image: bytes) -> dict:
    segments = evenota.validate(image)
    names = [segment.name for segment in segments]
    if len(names) != len(set(names)):
        raise KitError(f"duplicate EVENOTA component names: {names}")
    components = {}
    for segment in segments:
        payload = segment.payload(image)
        components[segment.name] = {
            "payload_size": segment.ps,
            "sha256": sha256(payload).hexdigest(),
            "crc32c": f"{evenota.crc32c(payload):08x}",
        }
    main = next(segment for segment in segments if segment.name == MAIN)
    payload = main.payload(image)
    load_addr = struct.unpack_from("<I", payload, 0x14)[0]
    preamble_len = struct.unpack_from("<I", payload, 0)[0] & 0xFFFFFF
    if preamble_len != main.ps:
        raise KitError(
            f"main-app preamble length 0x{preamble_len:x} != payload size 0x{main.ps:x}"
        )
    preamble_crc = struct.unpack_from("<I", payload, 4)[0]
    calculated_crc = zlib.crc32(payload[8:]) & 0xFFFFFFFF
    if preamble_crc != calculated_crc:
        raise KitError(
            "main-app preamble zlib CRC32 does not match payload[8:] "
            f"(stored {preamble_crc:08x}, calculated {calculated_crc:08x})"
        )
    program_end = load_addr + main.ps - evenota.APP_PREAMBLE
    return {
        "components": components,
        "main_app": {
            "payload_size": main.ps,
            "load_address": f"0x{load_addr:08x}",
            "program_end": f"0x{program_end:08x}",
            "ota_flag_address": f"0x{evenota.OTA_FLAG_ADDR:08x}",
            "bytes_below_ota_flag": evenota.OTA_FLAG_ADDR - program_end,
            "safety_ceiling": f"0x{evenota.APP_MAX_END:08x}",
            "bytes_below_safety_ceiling": evenota.APP_MAX_END - program_end,
        },
    }


def _check_mix45(stock_raw: bytes, lab_raw: bytes) -> None:
    stock, base = portable.locate(stock_raw)
    lab = fwpk.Container.parse(lab_raw)
    src = stock.by_type(fwpk.SEC_FW)
    dst = lab.by_type(fwpk.SEC_FW)
    if dst.size != src.size or lab.version not in (stock.version, stock.version + 1):
        raise KitError('Unexpected codec layout or version')
    fwpk.check_firmware(src.data, stock.version)
    fwpk.check_firmware(dst.data, lab.version)
    expected = bytearray(src.data)
    patch = bytearray()
    for start, size in FIELDS:
        region = slice(base + start, base + start + size)
        patch.extend(dst.data[region])
        expected[region] = dst.data[region]
    if sha256(patch).hexdigest() != DIGEST:
        raise KitError('LAB model does not match mix45')
    if lab.version != stock.version:
        struct.pack_into('<I', expected, 8, lab.version)
        banner = version.render(lab.version).encode('ascii') + b'\0'
        for _, pos, text in version.banner_versions(stock):
            expected[pos:pos+len(text)+1] = banner
    src.data = fwpk.refresh_fint(bytes(expected))
    stock.version = lab.version
    if stock.build() != lab_raw:
        raise KitError('LAB differs outside the allowed codec fields')


def _codec_upgrade_summary(stock: bytes, lab: bytes) -> dict:
    stock_raw = evenota.extract(stock, CODEC)
    lab_raw = evenota.extract(lab, CODEC)
    stock_container = fwpk.Container.parse(stock_raw)
    lab_container = fwpk.Container.parse(lab_raw)
    for c, raw in ((stock_container, stock_raw), (lab_container, lab_raw)):
        if [s.type for s in c.sections] != [1, 2] or c.build(check_limit=False) != raw:
            raise KitError('Non-canonical codec or invalid FWPK CRC')
    if evenota.replace_component(stock, CODEC, lab_raw) != lab:
        raise KitError('LAB differs outside the codec payload and its OTA CRCs')
    stock_info = version.check_consistency(stock_container)
    lab_info = version.check_consistency(lab_container)
    if not stock_info["consistent"]:
        raise KitError("stock codec FWPK header and version banners disagree")
    if not lab_info["consistent"]:
        raise KitError(
            "LAB codec FWPK header and version banners disagree; "
            "the codec could be re-flashed on every boot"
        )
    fw = stock_container.by_type(fwpk.SEC_FW)
    if fw.data.startswith(b'BINH') or fw.size in version.BANNERS:
        try:
            _check_mix45(stock_raw, lab_raw)
        except ValueError as exc:
            raise KitError(str(exc)) from exc
    changed = lab_container.version != stock_container.version
    # This models the stock Apollo codec-DFU version check from observed log
    # strings. It is not a hardware-validated guarantee.
    would_trigger = decide_upgrade(lab_container.version, stock_container.version)
    return {
        "stock_version": version.render(stock_container.version),
        "lab_version": version.render(lab_container.version),
        "stock_version_hex": f"0x{stock_container.version:08x}",
        "lab_version_hex": f"0x{lab_container.version:08x}",
        "version_changed": changed,
        "header_banner_consistent": True,
        "upgrade_would_trigger_model": bool(would_trigger),
        "note": (
            "버전 비교는 공개 로그 문자열을 재현한 오프라인 모델입니다. "
            "실기 DFU 실행이나 성공을 보장하지 않습니다."
        ),
    }


def verify_files(files: dict[str, bytes], version: str, index_path: Path = INDEX) -> dict:
    """Verify an already-loaded kit and return a JSON-serializable report."""
    names = {f"STOCK-{version}.bin", f"LAB-goraeya-{version}.bin", "hashes.json"}
    missing = sorted(names - set(files))
    if missing:
        raise KitError(f"kit is missing: {missing}")
    manifest = json.loads(files["hashes.json"].decode("utf-8"))
    expected_manifest_names = {f"STOCK-{version}.bin", f"LAB-goraeya-{version}.bin"}
    if set(manifest) != expected_manifest_names:
        raise KitError(f"hashes.json names do not match version {version}: {sorted(manifest)}")
    digests = {}
    for name in sorted(expected_manifest_names):
        actual = sha256(files[name]).hexdigest()
        if actual != manifest[name]:
            raise KitError(f"SHA-256 mismatch for {name}: {actual} != {manifest[name]}")
        digests[name] = actual
    entries = json.loads(Path(index_path).read_bytes())
    entry = next((item for item in entries if item.get("version") == version), None)
    if entry is None:
        raise KitError(f"version {version} is not in firmware/index.json")
    stock_name = f"STOCK-{version}.bin"
    if digests[stock_name] != entry["sha256"]:
        raise KitError(
            f"stock digest {digests[stock_name]} is not the pinned digest for {version}"
        )
    stock = _component_summary(files[stock_name])
    lab = _component_summary(files[f"LAB-goraeya-{version}.bin"])
    stock_components = stock["components"]
    lab_components = lab["components"]
    if set(stock_components) != set(lab_components):
        raise KitError("STOCK and LAB component sets differ")
    changed = sorted(
        name
        for name in stock_components
        if stock_components[name] != lab_components[name]
    )
    if changed != [CODEC]:
        raise KitError(f"LAB must change only {CODEC}; changed components: {changed}")
    if stock_components[CODEC]["payload_size"] != lab_components[CODEC]["payload_size"]:
        raise KitError("codec payload size changed; length-preserving patch expected")
    if stock_components[MAIN] != lab_components[MAIN]:
        raise KitError("LAB main application differs from stock")
    if stock_components.get(BOOTLOADER) != lab_components.get(BOOTLOADER):
        raise KitError("LAB bootloader differs from stock")
    if stock_components[CODEC]["sha256"] != entry.get("codec"):
        raise KitError("stock codec digest does not match firmware/index.json")
    codec_gate = _codec_upgrade_summary(files[stock_name], files[f"LAB-goraeya-{version}.bin"])
    blocking_issues = [
        f"{version} 메인 앱이 죽었을 때 검증된 복구 경로가 없음",
        f"이 LAB 이미지의 {version} 실기 코덱 적용·호출어 동작 검증이 없음",
    ]
    if BOOTLOADER in lab_components:
        blocking_issues.insert(0, 'OTA에 부트로더가 포함되고 기본 g2flash에는 구성 요소 선택 기능이 없음')
    if not codec_gate["version_changed"]:
        blocking_issues.insert(
            0,
            f"코덱 패키지 버전이 순정과 같음({codec_gate['lab_version']}); "
            "Apollo 버전 검사가 DFU를 건너뛸 수 있음",
        )
    elif not codec_gate["upgrade_would_trigger_model"]:
        blocking_issues.insert(
            0,
            f"코덱 패키지 버전({codec_gate['lab_version']})이 Apollo 버전 검사에서 "
            "DFU 대상으로 판정되지 않을 수 있음",
        )
    return {
        "version": version,
        "kit_sha256": digests,
        "stock_matches_index": True,
        "component_count": len(lab_components),
        "changed_components": changed,
        "bootloader_identical": True,
        "main_app_identical": True,
        "codec_size_preserved": True,
        "codec": codec_gate,
        "main_app": lab["main_app"],
        "bootloader_included_in_ota": BOOTLOADER in lab_components,
        "ready_to_flash": False,
        "blocking_issues": blocking_issues,
        "warning": (
            "파일 무결성만 확인했습니다. 6개 구성 요소 OTA는 부트로더도 전송 대상이며 "
            "기본 g2flash에는 구성 요소 선택 기능이 없습니다. 실기 설치나 복구는 "
            "검증되지 않았습니다."
        ),
    }


def verify_kit(path: Path, version: str, index_path: Path = INDEX) -> dict:
    return verify_files(_readable_entries(path, version), version, index_path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="extracted kit directory or kit ZIP")
    parser.add_argument("version", help="expected device version, e.g. 2.5.1.12")
    parser.add_argument("--json", action="store_true", help="emit the full report JSON")
    parser.add_argument(
        "--ready",
        action="store_true",
        help="exit nonzero unless the kit has no known installation blockers",
    )
    args = parser.parse_args(argv)
    try:
        report = verify_kit(args.path, args.version)
    except (KitError, ValueError, OSError, json.JSONDecodeError) as error:
        print(f"검사 실패: {error}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 2 if args.ready and not report["ready_to_flash"] else 0
    main_app = report["main_app"]
    print(f"검사 통과: G2 {report['version']} 오프라인 키트")
    print(f"- STOCK SHA-256: {report['kit_sha256']['STOCK-' + report['version'] + '.bin']}")
    print(f"- LAB SHA-256: {report['kit_sha256']['LAB-goraeya-' + report['version'] + '.bin']}")
    print(f"- 구성 요소 {report['component_count']}개, 변경: {', '.join(report['changed_components'])}")
    print("- 부트로더·메인 앱: 순정과 동일 / 코덱 크기 유지")
    codec_gate = report["codec"]
    print(
        f"- 코덱 버전: 순정 {codec_gate['stock_version']} → "
        f"LAB {codec_gate['lab_version']} / "
        f"업그레이드 판정: {'시도' if codec_gate['upgrade_would_trigger_model'] else '건너뜀'}"
    )
    print(
        "- 메인 앱 프로그램 끝: "
        f"{main_app['program_end']} (OTA 플래그까지 {main_app['bytes_below_ota_flag']} B, "
        f"g2flash 안전선까지 {main_app['bytes_below_safety_ceiling']} B)"
    )
    print(f"- 설치 준비: {'GO' if report['ready_to_flash'] else 'NO-GO'}")
    for issue in report["blocking_issues"]:
        print(f"  - {issue}")
    print(f"주의: {report['warning']}")
    return 2 if args.ready and not report["ready_to_flash"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
