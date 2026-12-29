"""Wake-word ("keyword") records inside the codec firmware.

The GX8002 runs NationalChip's LVP stack. Its keyword spotter keeps a small
table of *named* keywords, each with its own threshold, which matches the
runtime log format ``[LVP_MAX_DECODE]awaken ctx:%d,Kws:%s[%d],th:%d,S:%d,%d``.

Record layout (88 bytes, verified against firmware/codec.bin):

    +0x00  char[32]  name, NUL padded ("hey_even", "hi_even")
    +0x28  u16, u16  unknown pair, both 54 in stock firmware
    +0x48  u32       entry count for this keyword (2 in stock firmware)
    +0x4c  u32       offset of the keyword's acoustic/word data
    +0x50  u32       keyword id (100, 101)
    +0x54  u32       enabled flag (1)

The two stock records sit at section-relative 0xF704 and 0xF75C in the ``fw``
section, i.e. 88 bytes apart.
"""

from __future__ import annotations

import re
import struct
from dataclasses import dataclass
from typing import List, Optional

RECORD_SIZE = 88
NAME_SIZE = 32

OFF_NAME = 0x00
OFF_U16PAIR = 0x28
OFF_COUNT = 0x48
OFF_DATA = 0x4C
OFF_ID = 0x50
OFF_ENABLED = 0x54

# The field is 32 bytes wide and must stay NUL terminated, so at most 31 bytes
# of name are usable.
_NAME_RE = re.compile(rb"[a-z][a-z0-9_]{0,30}\Z")


class KeywordError(ValueError):
    pass


@dataclass
class KeywordRecord:
    offset: int  # byte offset inside the section
    name: str
    count: int
    data_offset: int
    keyword_id: int
    enabled: int
    u16_pair: tuple[int, int]

    def __str__(self) -> str:
        return (
            f"{self.offset:#07x} {self.name:<12} count={self.count} "
            f"data_off={self.data_offset:#x} id={self.keyword_id} enabled={self.enabled}"
        )


def _read_name(sec: bytes, offset: int) -> Optional[str]:
    raw = sec[offset : offset + NAME_SIZE]
    if len(raw) < NAME_SIZE:
        return None
    name = raw.split(b"\0", 1)[0]
    if not _NAME_RE.match(name):
        return None
    # Must be NUL padded: no stray bytes after the terminator.
    if raw[len(name) :] != b"\0" * (NAME_SIZE - len(name)):
        return None
    return name.decode("ascii")


def parse_record(sec: bytes, offset: int, *, strict: bool = True) -> Optional[KeywordRecord]:
    name = _read_name(sec, offset)
    if name is None:
        return None
    if offset + RECORD_SIZE > len(sec):
        return None
    (count,) = struct.unpack_from("<I", sec, offset + OFF_COUNT)
    (data_offset,) = struct.unpack_from("<I", sec, offset + OFF_DATA)
    (keyword_id,) = struct.unpack_from("<I", sec, offset + OFF_ID)
    (enabled,) = struct.unpack_from("<I", sec, offset + OFF_ENABLED)
    lo, hi = struct.unpack_from("<HH", sec, offset + OFF_U16PAIR)
    if strict:
        if not 1 <= count <= 256:
            return None
        if data_offset >= 1 << 24:
            return None
        if keyword_id > 0xFFFF:
            return None
        if enabled not in (0, 1):
            return None
    return KeywordRecord(offset, name, count, data_offset, keyword_id, enabled, (lo, hi))


def parse_table(sec: bytes, start: int, count: Optional[int] = None) -> List[KeywordRecord]:
    """Walk contiguous 88-byte records starting at *start*."""
    records: List[KeywordRecord] = []
    offset = start
    while offset + RECORD_SIZE <= len(sec) and (count is None or len(records) < count):
        record = parse_record(sec, offset)
        if record is None:
            break
        records.append(record)
        offset += RECORD_SIZE
    return records


def find_tables(sec: bytes, *, min_records: int = 2) -> List[List[KeywordRecord]]:
    """Locate keyword tables by looking for runs of valid, contiguous records."""
    tables: List[List[KeywordRecord]] = []
    offset = 0
    while offset + RECORD_SIZE <= len(sec):
        if parse_record(sec, offset) is None:
            offset += 4
            continue
        # Only start a run where the previous 88 bytes are not itself a record,
        # so that a run is reported from its first element.
        if offset >= RECORD_SIZE and parse_record(sec, offset - RECORD_SIZE) is not None:
            offset += 4
            continue
        run = parse_table(sec, offset)
        if len(run) >= min_records:
            tables.append(run)
            offset += RECORD_SIZE * len(run)
        else:
            offset += RECORD_SIZE
    return tables


def _patch_u32(sec: bytearray, offset: int, value: int) -> None:
    struct.pack_into("<I", sec, offset, value)


def patch_record(
    sec: bytes,
    record: KeywordRecord,
    *,
    name: Optional[str] = None,
    count: Optional[int] = None,
    data_offset: Optional[int] = None,
    keyword_id: Optional[int] = None,
    enabled: Optional[int] = None,
) -> bytes:
    """Return a patched copy of *sec* with *record* updated in place."""
    out = bytearray(sec)
    base = record.offset
    if name is not None:
        encoded = name.encode("ascii")
        if len(encoded) > NAME_SIZE - 1 or not _NAME_RE.match(encoded):
            raise KeywordError(f"invalid keyword name {name!r}: want [a-z][a-z0-9_]+, <=31 chars")
        out[base + OFF_NAME : base + OFF_NAME + NAME_SIZE] = encoded.ljust(NAME_SIZE, b"\0")
    if count is not None:
        _patch_u32(out, base + OFF_COUNT, count)
    if data_offset is not None:
        _patch_u32(out, base + OFF_DATA, data_offset)
    if keyword_id is not None:
        _patch_u32(out, base + OFF_ID, keyword_id)
    if enabled is not None:
        _patch_u32(out, base + OFF_ENABLED, 1 if enabled else 0)
    return bytes(out)
