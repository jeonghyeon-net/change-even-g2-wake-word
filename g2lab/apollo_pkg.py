"""Emulation of the Apollo (Apollo510B) ``[codec.dfu]`` package validation.

Every message below is copied verbatim from strings in the glasses' main
firmware (``s200_firmware_ota.bin``), so this mirrors the checks the real
glasses perform on ``/firmware/codec.bin`` before they will push it to the
codec over UART DFU. It is a *validator*, not a full DFU handshake emulator.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from typing import List, Optional

from . import fwpk


@dataclass
class LoadResult:
    ok: bool
    version: int = 0
    boot_size: int = 0
    fw_size: int = 0
    image_size: int = 0
    errors: List[str] = field(default_factory=list)
    log: List[str] = field(default_factory=list)


class _Recorder:
    def __init__(self, verbose: bool):
        self.verbose = verbose
        self.lines: List[str] = []

    def __call__(self, message: str) -> None:
        self.lines.append(message)
        if self.verbose:
            print(message)


def load_package(raw: bytes, path: str = "/firmware/codec.bin", *, verbose: bool = False) -> LoadResult:
    """Run the Apollo-side checks against a candidate codec image."""
    log = _Recorder(verbose)
    result = LoadResult(ok=False)

    log(f"[codec.dfu]Start loading firmware package from file system: {path}")

    if len(raw) < 0x10:
        log("[codec.dfu]Failed to read firmware package header")
        result.errors.append("header truncated")
        result.log = log.lines
        return result

    magic = raw[:4]
    if magic != fwpk.MAGIC:
        (found,) = struct.unpack_from("<I", raw, 0)
        expected = struct.unpack("<I", fwpk.MAGIC)[0]
        log(
            f"[codec.dfu]Invalid firmware package magic: 0x{found:08X}, "
            f"expected: 0x{expected:08X}"
        )
        result.errors.append("bad magic")
        result.log = log.lines
        return result

    try:
        container = fwpk.Container.parse(raw)
    except fwpk.FwpkError as exc:
        log(f"[codec.dfu]Failed to read firmware package header: {exc}")
        result.errors.append(str(exc))
        result.log = log.lines
        return result

    result.version = container.version
    log(
        f"[codec.dfu]Firmware package info: version=0x{container.version:08X}, "
        f"firmware count={len(container.sections)}"
    )

    found: dict[str, fwpk.Section] = {}
    for section in container.sections:
        role = fwpk.SEC_NAMES.get(section.type)
        if role is None:
            continue
        found[role] = section
        label = "Boot" if role == "boot" else "FW"
        log(
            f"[codec.dfu]Found {label} firmware: size={section.size}, "
            f"offset=0x{section.offset:08X}, CRC32=0x{section.crc32:08X}"
        )

    missing = [role for role in ("boot", "fw") if role not in found]
    if missing:
        log(
            "[codec.dfu]Missing required firmware in package: "
            f"boot={'ok' if 'boot' in found else 'missing'}, "
            f"fw={'ok' if 'fw' in found else 'missing'}"
        )
        result.errors.append(f"missing sections: {missing}")
        result.log = log.lines
        return result

    for role, label in (("boot", "Boot"), ("fw", "FW")):
        section = found[role]
        calc = section.calc_crc()
        if calc != section.crc32:
            log(
                f"[codec.dfu]{label} firmware CRC32 verification failed: "
                f"calculated=0x{calc:08X}, expected=0x{section.crc32:08X}"
            )
            result.errors.append(f"{role} crc mismatch")
            result.log = log.lines
            return result

    result.boot_size = found["boot"].size
    result.fw_size = found["fw"].size
    log(
        f"[codec.dfu]Firmware loaded successfully: boot={result.boot_size} bytes, "
        f"fw={result.fw_size} bytes"
    )
    log(f"[codec.dfu]Firmware package version: {container.version:#010x}")

    result.image_size = result.fw_size
    log(f"[codec.dfu]flash image size = {result.image_size}")
    if not result.image_size:
        log("[codec.dfu]flash image size err !")
        result.errors.append('empty fw image')
        result.log = log.lines
        return result
    if result.image_size > fwpk.CHIP_FLASH_LIMIT:
        result.errors.append('fw exceeds offline policy of 80 blocks')
        result.log = log.lines
        return result

    result.ok = True
    result.log = log.lines
    return result


def decide_upgrade(package_version: int, codec_version: int, *, verbose: bool = False) -> bool:
    """Mirror ``[codec.dfu]Start checking Codec version ...``.

    Returns True when the glasses would push the package to the codec.
    """
    log = _Recorder(verbose)
    log("[codec.dfu]Start checking Codec version ...")
    log(f"[codec.dfu]Firmware package version: {package_version:#010x}")
    log(f"[codec.dfu]Current Codec version: {codec_version:#010x}")
    if package_version == codec_version:
        log("[codec.dfu]Codec version is same as package version, no upgrade needed")
        return False
    log("[codec.dfu]Codec version is different from package version, starting upgrade ...")
    return True
