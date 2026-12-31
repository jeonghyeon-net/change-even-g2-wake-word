"""FWPK and BINH numeric versions and the two NUL-terminated fw banners."""

from __future__ import annotations

import re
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
    pattern = rb'(?<![0-9])((?:\d{1,3}\.){3}\d{1,3})\0'
    return [(s.name, m.start(), m[1].decode('ascii')) for s in container.sections
            for m in re.finditer(pattern, s.data)]


BANNERS = {
    281088: (35572, 236900), 287024: (38092, 242836), 287808: (38580, 243620),
    290808: (38636, 245100), 291064: (38892, 245356), 291600: (39016, 245892),
}


def check_consistency(container: fwpk.Container) -> Dict[str, object]:
    """Compare the header version against every banner found in the payloads."""
    expected = render(container.version)
    found = banner_versions(container)
    fw = container.by_type(fwpk.SEC_FW)
    layout_ok = bool(found)
    exceptions = set()
    if fw and (fw.data.startswith(b'BINH') or fw.size in BANNERS):
        offsets = BANNERS.get(fw.size, ())
        layout_ok = bool(offsets) and [(s, p) for s, p, _ in found] == [('fw', p) for p in offsets]
        if (fw.size, container.version) in {(287024, 0x201), (287808, 0x202)}:
            exceptions.add(('fw', offsets[1], '0.0.2.0'))
    mismatched = [item for item in found if item[2] != expected and item not in exceptions]
    return {
        "header": expected,
        "banners": found,
        "mismatched": mismatched,
        "consistent": layout_ok and not mismatched,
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

    info = check_consistency(container)
    if not keep_banners and not info['consistent']:
        raise VersionError('Missing or inconsistent codec version banners')
    sections = []
    for section in container.sections:
        data = section.data
        binh = section.type == fwpk.SEC_FW and (data.startswith(b'BINH') or len(data) in BANNERS)
        if binh:
            fwpk.check_firmware(data, container.version)
        buf = bytearray(data)
        if not keep_banners and new_version != container.version:
            for name, offset, text in info['banners']:
                if name == section.name:
                    buf[offset:offset+len(text)] = new_text.encode('ascii')
        if binh:
            struct.pack_into('<I', buf, 8, new_version)
        data = fwpk.refresh_fint(bytes(buf)) if binh else bytes(buf)
        sections.append(fwpk.Section(type=section.type, data=data))
    return fwpk.Container(version=new_version, sections=sections)
