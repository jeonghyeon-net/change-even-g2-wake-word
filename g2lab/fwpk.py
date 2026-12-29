"""FWPK container format -- Even Realities G2 codec firmware (NationalChip GX8002).

Reverse engineered from ``firmware/codec.bin`` inside the official EVENOTA
image. Layout (little endian):

    0x00  char[4]  magic "FWPK"
    0x04  u32      format version (observed 0x00000203)
    0x08  u32      section count (observed 2)
    0x0c  u32      reserved (0)
    0x10  entry[n], 16 bytes each:
            u32 type     1 = boot (codec stage1/stage2), 2 = fw
            u32 size
            u32 offset   absolute offset inside the image
            u32 crc32    IEEE/zlib CRC32 over the section bytes

Sections are stored back to back starting at ``0x10 + 16*n``. The Apollo side
reads exactly this: ``[codec.dfu]Found Boot firmware: size=%d, offset=0x%08X,
CRC32=0x%08X`` and ``[codec.dfu]Found FW firmware: ...``.
"""

from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass, field
from typing import Iterable, List

MAGIC = b"FWPK"

_HDR = struct.Struct("<4sIII")
_ENT = struct.Struct("<IIII")

SEC_BOOT = 1
SEC_FW = 2
SEC_NAMES = {SEC_BOOT: "boot", SEC_FW: "fw"}
SEC_TYPES = {v: k for k, v in SEC_NAMES.items()}

# The codec flash write path is described as an "80-block codec component" with
# 4 KiB blocks, i.e. 327,680 bytes. Anything larger cannot be uploaded.
CHIP_FLASH_BLOCKS = 80
CHIP_BLOCK_SIZE = 4096
CHIP_FLASH_LIMIT = CHIP_FLASH_BLOCKS * CHIP_BLOCK_SIZE


class FwpkError(ValueError):
    """Raised when an image does not follow the FWPK container layout."""


def crc32(data: bytes) -> int:
    return zlib.crc32(data) & 0xFFFFFFFF


@dataclass
class Section:
    type: int
    data: bytes
    crc32: int = 0
    offset: int = 0

    @property
    def size(self) -> int:
        return len(self.data)

    @property
    def name(self) -> str:
        return SEC_NAMES.get(self.type, f"type{self.type}")

    def calc_crc(self) -> int:
        return crc32(self.data)

    def crc_ok(self) -> bool:
        return self.crc32 == self.calc_crc()


@dataclass
class Container:
    version: int
    sections: List[Section] = field(default_factory=list)

    # -- parsing ---------------------------------------------------------
    @classmethod
    def parse(cls, raw: bytes) -> "Container":
        if len(raw) < 0x10:
            raise FwpkError(f"image too small: {len(raw)} bytes")
        magic, version, count, _reserved = _HDR.unpack_from(raw, 0)
        if magic != MAGIC:
            raise FwpkError(f"bad magic {magic!r}, expected {MAGIC!r}")
        if not 0 < count <= 16:
            raise FwpkError(f"implausible section count: {count}")
        if 0x10 + 16 * count > len(raw):
            raise FwpkError("section table runs past end of image")

        sections = []
        for i in range(count):
            sec_type, size, offset, crc = _ENT.unpack_from(raw, 0x10 + 16 * i)
            if offset + size > len(raw):
                raise FwpkError(
                    f"section {i} ({size} bytes at {offset:#x}) runs past EOF"
                )
            sections.append(
                Section(type=sec_type, data=raw[offset : offset + size], crc32=crc, offset=offset)
            )
        return cls(version=version, sections=sections)

    @classmethod
    def from_file(cls, path) -> "Container":
        with open(path, "rb") as fh:
            return cls.parse(fh.read())

    # -- serialisation ---------------------------------------------------
    def build(self, *, check_limit: bool = True) -> bytes:
        """Serialise with recomputed offsets and CRCs (byte identical if unmodified)."""
        count = len(self.sections)
        offset = 0x10 + 16 * count
        table = [_HDR.pack(MAGIC, self.version, count, 0)]
        blobs = []
        for section in self.sections:
            table.append(_ENT.pack(section.type, len(section.data), offset, crc32(section.data)))
            blobs.append(section.data)
            offset += len(section.data)
        out = b"".join(table) + b"".join(blobs)
        if check_limit and len(out) > CHIP_FLASH_LIMIT:
            raise FwpkError(
                f"image is {len(out)} bytes, codec flash limit is {CHIP_FLASH_LIMIT}"
            )
        return out

    # -- helpers ---------------------------------------------------------
    def by_type(self, sec_type: int) -> Section | None:
        for section in self.sections:
            if section.type == sec_type:
                return section
        return None

    def by_name(self, name: str) -> Section | None:
        if name not in SEC_TYPES:
            raise KeyError(f"unknown section name {name!r}, known: {sorted(SEC_TYPES)}")
        return self.by_type(SEC_TYPES[name])

    def verify(self) -> List[dict]:
        """Return a per-section CRC report; ``ok`` is False for any mismatch."""
        report = []
        for section in self.sections:
            calc = section.calc_crc()
            report.append(
                {
                    "section": section.name,
                    "type": section.type,
                    "offset": section.offset,
                    "size": section.size,
                    "stored_crc32": section.crc32,
                    "calc_crc32": calc,
                    "ok": calc == section.crc32,
                }
            )
        return report


def replace_section(container: Container, sec_type: int, data: bytes) -> Container:
    """Return a copy of *container* with one section's payload swapped."""
    sections = [
        Section(type=s.type, data=data) if s.type == sec_type else Section(s.type, s.data)
        for s in container.sections
    ]
    return Container(version=container.version, sections=sections)
