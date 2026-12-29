"""Codec firmware version handling.

Two representations of the same value live in the image:

* the FWPK header field -- ``[codec.dfu]Firmware package version: %s (0x%08X)``
* a NUL terminated ASCII banner in *both* the boot and fw payloads
  (``0.0.2.3`` for header ``0x00000203``), referenced from pointer tables
  (``[LVP]MCU Version: [%s]``).

The header value is rendered ``%d.%d.%d.%d`` from its bytes in big-endian
order: ``0x00000203`` -> ``0.0.2.3``.

Patching only the header is dangerous: the codec keeps reporting the old
version from its banner, so ``Codec version is different from package
version`` stays true on every boot and the glasses would re-flash the codec
forever. Always patch both, which is what :func:`set_version` does.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from typing import Dict, List

from . import fwpk


class VersionError(ValueError):
    pass


def render(value: int) -> str:
    return ".".join(str(b) for b in struct.pack(">I", value & 0xFFFFFFFF))


def parse(text: str) -> int:
    parts = text.split(".")
    if len(parts) != 4:
        raise VersionError(f"want a.b.c.d, got {text!r}")
    try:
        nums = [int(p) for p in parts]
    except ValueError:
        raise VersionError(f"non numeric component in {text!r}") from None
    if any(not 0 <= n <= 255 for n in nums):
        raise VersionError(f"component out of range in {text!r}")
    return struct.unpack(">I", bytes(nums))[0]


@dataclass
class BannerLocation:
    section: str
    offsets: List[int] = field(default_factory=list)


def find_banners(container: fwpk.Container, text: str | None = None) -> Dict[str, BannerLocation]:
    """Find the ASCII version banner in every payload section."""
    needle = (text if text is not None else render(container.version)).encode("ascii") + b"\0"
    found: Dict[str, BannerLocation] = {}
    for section in container.sections:
        location = BannerLocation(section=section.name)
        start = 0
        while True:
            index = section.data.find(needle, start)
            if index < 0:
                break
            location.offsets.append(index)
            start = index + 1
        found[section.name] = location
    return found


def banner_versions(container: fwpk.Container) -> List[tuple[str, int, str]]:
    """List every banner-format version string present in the payloads.

    Returns ``(section, offset, text)``. Used to prove header and banner agree.
    """
    results: List[tuple[str, int, str]] = []
    for section in container.sections:
        data = section.data
        for offset in range(len(data) - 8):
            if data[offset : offset + 7].count(b".") != 3:
                continue
            candidate = data[offset : offset + 7]
            if candidate[0:1].isdigit() and data[offset + 7 : offset + 8] == b"\0":
                try:
                    text = candidate.decode("ascii")
                    parse(text)
                except (UnicodeDecodeError, VersionError):
                    continue
                results.append((section.name, offset, text))
    return results


def check_consistency(container: fwpk.Container) -> Dict[str, object]:
    """Compare the header version against every banner found in the payloads."""
    expected = render(container.version)
    found = banner_versions(container)
    mismatched = [(section, offset, text) for section, offset, text in found if text != expected]
    return {
        "header": expected,
        "banners": found,
        "mismatched": mismatched,
        "consistent": not mismatched,
    }


def set_version(container: fwpk.Container, new_version: int, *, keep_banners: bool = False) -> fwpk.Container:
    """Return a container whose header *and* banners carry *new_version*."""
    old_text = render(container.version)
    new_text = render(new_version)
    if not keep_banners and len(old_text) != len(new_text):
        raise VersionError(
            f"banner length would change ({old_text!r} -> {new_text!r}); "
            "pick a version with the same digit widths"
        )

    needle = old_text.encode("ascii") + b"\0"
    replacement = new_text.encode("ascii") + b"\0"
    sections = []
    for section in container.sections:
        data = section.data
        if not keep_banners:
            data = data.replace(needle, replacement)
        sections.append(fwpk.Section(type=section.type, data=data))
    return fwpk.Container(version=new_version, sections=sections)
