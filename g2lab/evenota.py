"""EVENOTA container (the image the Even app / g2flash streams over BLE).

Format notes were cross-checked against ``g2flash.py`` (jimrandomh/g2flash,
community implementation) and the stock image itself.

    +0x00  "EVENOTA\\0"
    +0x08  u32 component count
    +0x40  TOC entry[n], 16 bytes: eid, offset, size, crc32c
    each component at ``offset``:
         128-byte subheader, payload size at sub[8], name at sub[48:128],
         CRC32C echo at sub[12]
         payload of ``ps`` bytes at offset + 128

The CRC is CRC-32C (Castagnoli, poly 0x1EDC6F41) computed MSB-first with
init 0 and no final XOR. A stale CRC makes the glasses fail the component with
``status 7 CHECK_FAIL`` only *after* the whole slow transfer.
"""

from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass
from typing import List, Optional

MAGIC = b"EVENOTA\0"
TOC_OFFSET = 0x40
SUBHEADER_SIZE = 128

APP_PREAMBLE = 0x20
APP_LOAD_ADDR = 0x00438000
OTA_FLAG_ADDR = 0x007FE000
APP_MAX_END = 0x007F8000
REQUIRED_SEGMENT = "ota/s200_firmware_ota.bin"

_CRC32C_TABLE: List[int] = []


class EvenotaError(ValueError):
    """Raised when an image does not follow the EVENOTA layout or fails a check."""


def crc32c(data: bytes) -> int:
    """CRC-32C, MSB-first, init 0, no xorout (matches the glasses)."""
    if not _CRC32C_TABLE:
        for byte in range(256):
            value = byte << 24
            for _ in range(8):
                value = ((value << 1) ^ 0x1EDC6F41) & 0xFFFFFFFF if value & 0x80000000 else (value << 1) & 0xFFFFFFFF
            _CRC32C_TABLE.append(value)
    crc = 0
    for byte in data:
        crc = ((crc << 8) & 0xFFFFFFFF) ^ _CRC32C_TABLE[((crc >> 24) ^ byte) & 0xFF]
    return crc


@dataclass
class Segment:
    index: int
    eid: int
    offset: int
    size: int
    toc_crc: int
    ps: int
    name: str
    sub_crc: int

    @property
    def payload_offset(self) -> int:
        return self.offset + SUBHEADER_SIZE

    def payload(self, img: bytes) -> bytes:
        return img[self.payload_offset : self.payload_offset + self.ps]


def parse(img: bytes) -> List[Segment]:
    if len(img) < TOC_OFFSET:
        raise EvenotaError(f"image too small: {len(img)} bytes")
    if img[: len(MAGIC)] != MAGIC:
        raise EvenotaError(f"bad magic {img[:8]!r}, expected {MAGIC!r}")
    count = struct.unpack_from("<I", img, 8)[0]
    if not 0 < count <= 64:
        raise EvenotaError(f"implausible component count: {count}")
    segments = []
    for index in range(count):
        eid, offset, size, toc_crc = struct.unpack_from("<IIII", img, TOC_OFFSET + index * 16)
        sub = img[offset : offset + SUBHEADER_SIZE]
        if len(sub) < SUBHEADER_SIZE:
            raise EvenotaError(f"component {index} subheader runs past end of image")
        ps = struct.unpack_from("<I", sub, 8)[0]
        if offset + SUBHEADER_SIZE + ps > len(img):
            raise EvenotaError(f"component {index} payload runs past end of image")
        segments.append(
            Segment(
                index=index,
                eid=eid,
                offset=offset,
                size=size,
                toc_crc=toc_crc,
                ps=ps,
                name=sub[48:128].split(b"\0")[0].decode("latin1"),
                sub_crc=struct.unpack_from("<I", sub, 12)[0],
            )
        )
    return segments


def check_mainapp(img: bytes, segment: Segment) -> None:
    """The two preamble fields the bootloader trusts without checking."""
    payload = segment.payload(img)
    if len(payload) < APP_PREAMBLE:
        raise EvenotaError("main-app payload smaller than its 32-byte preamble")
    load_addr = struct.unpack_from("<I", payload, 0x14)[0]
    preamble_len = struct.unpack_from("<I", payload, 0)[0] & 0xFFFFFF
    if load_addr != APP_LOAD_ADDR:
        raise EvenotaError(
            f"main-app preamble load address 0x{load_addr:08x} != 0x{APP_LOAD_ADDR:08x}"
        )
    if preamble_len != segment.ps:
        raise EvenotaError(
            f"main-app preamble length 0x{preamble_len:x} != payload size 0x{segment.ps:x}"
        )
    program_end = APP_LOAD_ADDR + segment.ps - APP_PREAMBLE
    if program_end > APP_MAX_END:
        raise EvenotaError(
            f"main-app would program up to 0x{program_end:08x}, past the safe "
            f"ceiling 0x{APP_MAX_END:08x}"
        )


def validate(img: bytes) -> List[Segment]:
    segments = parse(img)
    if len(segments) not in (5, 6):
        raise EvenotaError(
            f"expected 5-6 components, found {len(segments)}: {[s.name for s in segments]}"
        )
    names = [s.name for s in segments]
    if REQUIRED_SEGMENT not in names:
        raise EvenotaError(f"required component {REQUIRED_SEGMENT!r} missing; have {names}")
    for segment in segments:
        calc = crc32c(segment.payload(img))
        if calc != segment.toc_crc or calc != segment.sub_crc:
            raise EvenotaError(
                f"component {segment.index} ({segment.name}) CRC32C is stale: "
                f"payload={calc:08x} toc={segment.toc_crc:08x} sub={segment.sub_crc:08x}"
            )
    main = next((s for s in segments if s.name == REQUIRED_SEGMENT), None)
    if main is not None:
        check_mainapp(img, main)
    return segments


def extract(img: bytes, name: str) -> bytes:
    for segment in parse(img):
        if segment.name == name:
            return segment.payload(img)
    raise EvenotaError(f"component {name!r} not found")


def replace_component(img: bytes, name: str, payload: bytes) -> bytes:
    """Swap a component payload in place and refresh every stored checksum."""
    segments = parse(img)
    segment = next((s for s in segments if s.name == name), None)
    if segment is None:
        raise EvenotaError(f"component {name!r} not found")
    if len(payload) != segment.ps:
        raise EvenotaError(
            f"new payload is {len(payload)} bytes, component expects {segment.ps} "
            "(length preserving patches only)"
        )

    out = bytearray(img)
    out[segment.payload_offset : segment.payload_offset + segment.ps] = payload

    # The main app keeps a zlib CRC32 of payload[8:] inside its own preamble, so
    # that has to be refreshed before the component CRC32C is computed.
    if segment.name == REQUIRED_SEGMENT:
        preamble_crc = zlib.crc32(bytes(out[segment.payload_offset + 8 : segment.payload_offset + segment.ps])) & 0xFFFFFFFF
        struct.pack_into("<I", out, segment.payload_offset + 4, preamble_crc)

    fresh = bytes(out[segment.payload_offset : segment.payload_offset + segment.ps])
    component_crc = crc32c(fresh)
    struct.pack_into("<I", out, TOC_OFFSET + segment.index * 16 + 12, component_crc)
    struct.pack_into("<I", out, segment.offset + 12, component_crc)
    return bytes(out)
