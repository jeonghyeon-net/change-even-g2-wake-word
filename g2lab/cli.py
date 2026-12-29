"""Command line entry point: inspect and patch a codec image offline.

    python3 -m g2lab.cli info data/codec.bin
    python3 -m g2lab.cli rename data/codec.bin --out /tmp/patched.bin hey_even=go_re_ya
"""

from __future__ import annotations

import argparse
import sys

from . import apollo_pkg, evenota, fwpk, kws, version


def _load(path: str):
    container = fwpk.Container.from_file(path)
    fw = container.by_name("fw")
    if fw is None:
        raise SystemExit("image has no 'fw' section")
    return container, fw


def cmd_info(args) -> int:
    container, fw = _load(args.image)
    print(f"image       : {args.image} ({len(open(args.image, 'rb').read())} bytes)")
    print(f"fwpk version: {container.version:#010x}")
    for row in container.verify():
        state = "OK" if row["ok"] else "MISMATCH"
        print(
            f"  {row['section']:<5} type={row['type']} off={row['offset']:#08x} "
            f"size={row['size']:>7} crc32={row['stored_crc32']:08x} {state}"
        )

    tables = kws.find_tables(fw.data)
    print(f"keyword tables: {len(tables)}")
    for index, table in enumerate(tables):
        print(f"  table {index} at fw+{table[0].offset:#x} ({len(table)} records)")
        for record in table:
            print(f"    {record}")
    return 0


def cmd_rename(args) -> int:
    container, fw = _load(args.image)
    tables = kws.find_tables(fw.data)
    if not tables:
        raise SystemExit("no keyword table found")
    records = {record.name: record for table in tables for record in table}

    data = fw.data
    for assignment in args.assignments:
        if "=" not in assignment:
            raise SystemExit(f"expected OLD=NEW, got {assignment!r}")
        old, new = assignment.split("=", 1)
        if old not in records:
            raise SystemExit(f"unknown keyword {old!r}, have {sorted(records)}")
        data = kws.patch_record(data, kws.parse_record(data, records[old].offset), name=new)
        print(f"renamed {old} -> {new}")

    patched = fwpk.replace_section(container, fwpk.SEC_FW, data)
    if args.bump_version:
        new = container.version + 1
        patched = version.set_version(patched, new)
        print(f"version bumped {version.render(container.version)} -> {version.render(new)}")
    blob = patched.build()
    check = apollo_pkg.load_package(blob, path=args.image, verbose=True)
    if not check.ok:
        print("Apollo validation FAILED", file=sys.stderr)
        return 1
    with open(args.out, "wb") as fh:
        fh.write(blob)
    print(f"wrote {args.out} ({len(blob)} bytes, {len(blob) - len(open(args.image, 'rb').read()):+d})")
    return 0


def cmd_version(args) -> int:
    container = fwpk.Container.from_file(args.image)
    print(f"header version: {version.render(container.version)} (0x{container.version:08x})")
    info = version.check_consistency(container)
    for section, offset, text in info["banners"]:
        state = "ok" if text == info["header"] else "MISMATCH"
        print(f"  banner {section}+{offset:#08x}: {text} [{state}]")
    if not info["consistent"]:
        print(
            "WARNING: header and banners disagree; the codec would re-flash on every boot",
            file=sys.stderr,
        )

    if not args.bump:
        return 0 if info["consistent"] else 1

    new = container.version + 1
    patched = version.set_version(container, new)
    print(f"bumped {info['header']} -> {version.render(new)}")
    blob = patched.build()
    check = apollo_pkg.load_package(blob, path=args.image, verbose=True)
    if not check.ok:
        print("Apollo validation FAILED", file=sys.stderr)
        return 1
    print(
        "upgrade would be triggered on stock codec: "
        f"{apollo_pkg.decide_upgrade(new, container.version)}"
    )
    with open(args.out, "wb") as fh:
        fh.write(blob)
    print(f"wrote {args.out} ({len(blob)} bytes)")
    return 0


def cmd_stock(args) -> int:
    with open(args.stock, "rb") as fh:
        stock = fh.read()
    segments = evenota.validate(stock)
    print(f"EVENOTA ok: {len(segments)} components")
    for segment in segments:
        print(f"  [{segment.index}] {segment.name:<28} ps={segment.ps:>8} crc32c={segment.toc_crc:08x}")

    codec = evenota.extract(stock, "firmware/codec.bin")
    container = fwpk.Container.parse(codec)
    print(f"codec: {version.render(container.version)} ({len(codec)} bytes)")

    fw = container.by_name("fw")
    data = fw.data
    records = {record.name: record for table in kws.find_tables(data) for record in table}
    for assignment in args.assignments:
        old, new = assignment.split("=", 1)
        if old not in records:
            raise SystemExit(f"unknown keyword {old!r}, have {sorted(records)}")
        data = kws.patch_record(data, kws.parse_record(data, records[old].offset), name=new)
        print(f"renamed {old} -> {new}")

    patched = fwpk.replace_section(container, fwpk.SEC_FW, data)
    new_version = container.version + 1 if args.bump_version else container.version
    if args.bump_version:
        patched = version.set_version(patched, new_version)
        print(f"version {version.render(container.version)} -> {version.render(new_version)}")
    codec_blob = patched.build()

    check = apollo_pkg.load_package(codec_blob, verbose=True)
    if not check.ok:
        print("Apollo codec validation FAILED", file=sys.stderr)
        return 1

    rebuilt = evenota.replace_component(stock, "firmware/codec.bin", codec_blob)
    evenota.validate(rebuilt)
    print(
        "upgrade would be triggered on stock codec: "
        f"{apollo_pkg.decide_upgrade(new_version, container.version)}"
    )
    with open(args.out, "wb") as fh:
        fh.write(rebuilt)
    print(f"wrote {args.out} ({len(rebuilt)} bytes, {len(rebuilt) - len(stock):+d})")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="g2lab", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    info = sub.add_parser("info", help="show sections and keyword records")
    info.add_argument("image")
    info.set_defaults(func=cmd_info)

    rename = sub.add_parser("rename", help="rename keyword records and repack")
    rename.add_argument("image")
    rename.add_argument("assignments", nargs="+", metavar="OLD=NEW")
    rename.add_argument("--out", default="codec.patched.bin")
    rename.add_argument(
        "--bump-version",
        action="store_true",
        help="also bump the package version (required for the glasses to re-flash the codec)",
    )
    rename.set_defaults(func=cmd_rename)

    ver = sub.add_parser("version", help="show or bump the codec version")
    ver.add_argument("image")
    ver.add_argument("--bump", action="store_true", help="write image+1 with matching banners")
    ver.add_argument("--out", default="codec.bumped.bin")
    ver.set_defaults(func=cmd_version)

    stock = sub.add_parser("stock", help="patch the codec inside a full EVENOTA image")
    stock.add_argument("--stock", required=True, help="path to the EVENOTA image")
    stock.add_argument("assignments", nargs="*", metavar="OLD=NEW")
    stock.add_argument("--bump-version", action="store_true")
    stock.add_argument("--out", default="stock.patched.bin")
    stock.set_defaults(func=cmd_stock)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
