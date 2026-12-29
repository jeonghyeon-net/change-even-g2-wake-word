"""Forensic scans that do not need hardware.

Two questions:

1. Does the codec image even contain the acoustic model? Compressed data is
   incompressible, so a 4 KiB sliding compression ratio separates "code and
   tables" from "model blob".
2. Where do the keyword records' ``data_offset`` fields point? The two stock
   values (460 and 567, 107 apart) are not file offsets, so several
   interpretations are scored against the image.
"""

from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass
from typing import Iterable, List

BLOCK = 4096


@dataclass
class BlockStat:
    offset: int
    size: int
    ratio: float


def compression_profile(data: bytes, block: int = BLOCK) -> List[BlockStat]:
    stats = []
    for offset in range(0, len(data), block):
        chunk = data[offset : offset + block]
        if len(chunk) < 256:
            continue
        packed = zlib.compress(chunk, 9)
        stats.append(BlockStat(offset, len(chunk), len(packed) / len(chunk)))
    return stats


def incompressible_blocks(stats: Iterable[BlockStat], threshold: float = 0.90) -> List[BlockStat]:
    return [s for s in stats if s.ratio >= threshold]


def contiguous_runs(stats: List[BlockStat], block: int = BLOCK) -> List[tuple[int, int]]:
    """Merge adjacent high-ratio blocks into ``(start, end)`` byte ranges."""
    runs: List[tuple[int, int]] = []
    for stat in stats:
        if runs and runs[-1][1] == stat.offset:
            runs[-1] = (runs[-1][0], stat.offset + stat.size)
        else:
            runs.append((stat.offset, stat.offset + stat.size))
    return runs


def keyword_offset_candidates(data: bytes, offsets: List[int], *, limit: int = 8) -> List[dict]:
    """Score interpretations of the keyword ``data_offset`` field.

    The stock keywords are 107 bytes apart (567 - 460), so a byte-offset
    interpretation implies two adjacent blocks in *some* address space. We try
    bases aligned to 4 bytes across the image and score how "phoneme table
    like" the resulting windows look: small byte values, plausible entry count
    in the first byte, and no long zero runs.
    """
    if len(offsets) < 2:
        return []
    low, high = min(offsets), max(offsets)
    span = high - low
    if span <= 0 or span > 64 * 1024:
        return []

    candidates = []
    for base in range(0, len(data) - high - span, 4):
        window_lo = data[base + low : base + high]
        window_hi = data[base + high : base + high + span]
        if len(window_lo) != span or len(window_hi) != span:
            continue
        for window, name in ((window_lo, "keyword@low"), (window_hi, "keyword@high")):
            small = sum(1 for b in window if b < 0x40) / len(window)
            zeros = window.count(0) / len(window)
            if small < 0.9 or zeros > 0.5:
                continue
            first = window[0]
            candidates.append(
                {
                    "base": base,
                    "window": name,
                    "first_byte": first,
                    "small_ratio": small,
                    "zero_ratio": zeros,
                    "sample": window[:16].hex(" "),
                }
            )
    candidates.sort(key=lambda c: (-c["small_ratio"], c["zero_ratio"]))
    return candidates[:limit]


def field_neighbourhood(data: bytes, value: int) -> List[int]:
    """Offsets where *value* appears as u32 or u16 (to trace table references)."""
    hits = []
    packed32 = struct.pack("<I", value)
    packed16 = struct.pack("<H", value)
    start = 0
    while True:
        index = data.find(packed32, start)
        if index < 0:
            break
        hits.append(index)
        start = index + 1
    start = 0
    while True:
        index = data.find(packed16, start)
        if index < 0:
            break
        hits.append(index)
        start = index + 1
    return sorted(hits)
