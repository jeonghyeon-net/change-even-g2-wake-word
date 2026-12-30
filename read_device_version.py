#!/usr/bin/env python3
"""Read firmware versions from a connected Even G2 over BLE (no OTA).

The protocol was reconstructed from evenRealities-openCFW's evenhub
implementation (MIT). This tool connects to the right/master arm, performs
only the connection handshake (SecAuth, PipeRole, TimeSync), and requests the
settings status. It sends BLE protocol messages but does not start an OTA,
write firmware, or reset the glasses. A timeout in TimeSync does not prevent
the status read.

Requires bleak:  python3 -m pip install bleak
"""

from __future__ import annotations

import argparse
import asyncio
import random
import time
from typing import Callable, Optional

BASE = "00002760-08c2-11e1-9073-0e8ac72e"
EUS_SVC = BASE + "5450"
EUS_WR = BASE + "5401"
EUS_NT = BASE + "5402"
DEVCFG = 0x80
SETTING = 0x09


def crc16(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


def varint(value: int) -> bytes:
    out = bytearray()
    while value > 0x7F:
        out.append((value & 0x7F) | 0x80)
        value >>= 7
    out.append(value)
    return bytes(out)


def f_uint(tag: int, value: int, always: bool = False) -> bytes:
    if not always and value == 0:
        return b""
    return varint((tag << 3) | 0) + varint(value)


def f_bytes(tag: int, value: bytes, always: bool = False) -> bytes:
    if not value and not always:
        return b""
    return varint((tag << 3) | 2) + varint(len(value)) + value


def pb_fields(data: bytes):
    pos = 0

    def read_varint() -> int:
        nonlocal pos
        result = 0
        multiplier = 1
        while True:
            if pos >= len(data):
                raise ValueError("truncated varint")
            byte = data[pos]
            pos += 1
            result += (byte & 0x7F) * multiplier
            multiplier *= 128
            if not byte & 0x80:
                return result

    while pos < len(data):
        key = read_varint()
        tag, wire = key >> 3, key & 7
        if wire == 0:
            yield tag, wire, read_varint()
        elif wire == 2:
            length = read_varint()
            yield tag, wire, data[pos : pos + length]
            pos += length
        elif wire == 5:
            yield tag, wire, data[pos : pos + 4]
            pos += 4
        elif wire == 1:
            yield tag, wire, data[pos : pos + 8]
            pos += 8
        else:
            raise ValueError(f"wire {wire}")


def env(cmd: int, tag: int, magic: int, body: bytes) -> bytes:
    return f_uint(1, cmd, True) + f_uint(2, magic & 0xFF, True) + f_bytes(tag, body, True)


def enc_sec_auth(magic: int, phone_type: int = 4) -> bytes:
    return env(0x04, 3, magic, f_uint(1, 1, True) + f_uint(2, phone_type))


def enc_pipe_role(magic: int, role: int) -> bytes:
    return env(0x05, 4, magic, f_uint(1, role, True))


def enc_time_sync(magic: int, utc: Optional[int] = None, tz: int = -24, compat: bool = True) -> bytes:
    utc = utc if utc is not None else int(time.time())
    body = f_uint(1, utc, True)
    # Negative int8 sign-extended 10-byte varint.
    body += b"\x10" + bytes([(tz & 0x7F) | 0x80]) + b"\xff" * 8 + b"\x01"
    if compat:
        body += b"\x18\xe8" + b"\xff" * 8 + b"\x01"
    return f_uint(1, 0x80, True) + f_uint(2, magic & 0xFF, True) + f_bytes(128, body, True)


def enc_status_request(magic: int) -> bytes:
    inner = f_uint(1, 1, True)
    return f_uint(1, 2, True) + f_uint(2, magic, True) + f_bytes(4, inner, True)


def decode_devcfg(payload: bytes):
    cmd = magic = tag = 0
    for field, wire, value in pb_fields(payload):
        if field == 1:
            cmd = value
        elif field == 2:
            magic = value
        elif wire == 2:
            tag = field
    return cmd, magic, tag


def decode_status(payload: bytes):
    cmd = magic = 0
    sub = None
    for tag, wire, value in pb_fields(payload):
        if tag == 1:
            cmd = value
        elif tag == 2:
            magic = value
        elif tag == 4 and wire == 2:
            sub = value
    if sub is None:
        return None
    fields = {}
    for tag, wire, value in pb_fields(sub):
        fields[tag] = value

    def as_text(tag: int) -> str:
        value = fields.get(tag, b"")
        return value.decode("utf-8", "replace") if isinstance(value, (bytes, bytearray)) else str(value)

    return {"cmd": cmd, "magic": magic, "left": as_text(5), "right": as_text(6)}


def encode_msg(
    service_id: int,
    sync_id: int,
    payload: bytes,
    flags: int = 0x20,
    mtu: int = 247,
    src: int = 1,
    dst: int = 2,
):
    cap = min(255, mtu - 11)
    if cap < 3:
        cap = 3
    crc = crc16(payload)
    body = payload + bytes([crc & 0xFF, crc >> 8])
    sizes = []
    offset = 0
    while offset < len(body):
        size = min(cap, len(body) - offset)
        sizes.append(size)
        offset += size
    if len(sizes) > 1 and sizes[-1] < 2:
        sizes[-2] -= 1
        sizes[-1] += 1
    total = len(sizes)
    out = []
    offset = 0
    for index, size in enumerate(sizes):
        packet = bytearray(8 + size)
        packet[0] = 0xAA
        packet[1] = ((dst << 4) | (src & 0xF)) & 0xFF
        packet[2] = sync_id & 0xFF
        packet[3] = size
        packet[4] = total
        packet[5] = index + 1
        packet[6] = service_id & 0xFF
        packet[7] = flags & 0xFF
        packet[8:] = body[offset : offset + size]
        out.append(bytes(packet))
        offset += size
    return out


class Reassembler:
    """Reassemble TPL packets from one notification stream."""

    def __init__(self):
        self.ctx = {}

    def push(self, packet: bytes):
        if len(packet) < 8 or packet[0] != 0xAA:
            return None
        src = packet[1] & 0xF
        dst = packet[1] >> 4
        sync = packet[2]
        length = packet[3]
        total = packet[4]
        index = packet[5]
        service = packet[6]
        flags = packet[7]
        if length == 0 and len(packet) == 8:
            return service, b"", flags
        if len(packet) < 8 + length or total < 1 or index < 1 or index > total:
            return None
        key = (service, sync, src, dst)
        context = self.ctx.get(key)
        if context is None or len(context["parts"]) != total:
            context = {"parts": [None] * total, "got": 0}
            self.ctx[key] = context
        if context["parts"][index - 1] is not None:
            return None
        context["parts"][index - 1] = packet[8 : 8 + length]
        context["got"] += 1
        if context["got"] < total:
            return None
        self.ctx.pop(key, None)
        all_bytes = b"".join(context["parts"])
        if len(all_bytes) < 2:
            return None
        payload = all_bytes[:-2]
        crc = all_bytes[-2] | (all_bytes[-1] << 8)
        if crc != crc16(payload):
            return None
        return service, payload, flags


async def scan_g2(timeout: float, name_filter: str):
    from bleak import BleakScanner

    discovered = await BleakScanner.discover(timeout=timeout, return_adv=True)
    matches = []
    for device, advertisement in discovered.values():
        name = advertisement.local_name or device.name or ""
        if name_filter.lower() in name.lower():
            matches.append((device, name, advertisement.rssi))
    return matches


async def read_versions(client) -> Optional[dict]:
    mtu = getattr(client, "mtu_size", None) or 247
    received = []
    reassembler = Reassembler()

    def on_notify(_characteristic, data):
        message = reassembler.push(bytes(data))
        if message:
            received.append(message)

    await client.start_notify(EUS_NT, on_notify)
    try:
        sync_counter = [0]

        def next_sync() -> int:
            sync_counter[0] = (sync_counter[0] + 1) & 0xFF
            return sync_counter[0]

        async def send(service: int, payload: bytes, flags: int = 0x20) -> None:
            for packet in encode_msg(service, next_sync(), payload, flags, mtu):
                await client.write_gatt_char(EUS_WR, packet, response=False)

        async def request(
            service: int,
            payload: bytes,
            match: Callable[[bytes], object],
            timeout: float = 3.0,
            flags: int = 0x20,
        ):
            received.clear()
            await send(service, payload, flags)
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                while received:
                    reply_service, reply_payload, _reply_flags = received.pop(0)
                    if reply_service != service:
                        continue
                    try:
                        result = match(reply_payload)
                    except (ValueError, IndexError):
                        result = None
                    if result is not None:
                        return result
                await asyncio.sleep(0.05)
            raise TimeoutError(f"timeout service 0x{service:02x}")

        magic_counter = [random.randrange(256)]

        def next_magic8() -> int:
            magic_counter[0] = (magic_counter[0] + 1) & 0xFF
            return magic_counter[0]

        magic = next_magic8()
        try:
            await request(
                DEVCFG,
                enc_sec_auth(magic),
                lambda payload: (lambda parsed: parsed if parsed[0] == 4 else None)(decode_devcfg(payload)),
                flags=0x00,
            )
            print("SecAuth: ok")
        except Exception as exc:
            print(f"SecAuth: {exc}")

        magic = next_magic8()
        try:
            await request(
                DEVCFG,
                enc_pipe_role(magic, 2),
                lambda payload: (
                    lambda parsed: parsed if parsed[0] == 5 and parsed[1] == magic else None
                )(decode_devcfg(payload)),
            )
            print("PipeRole: ok")
        except Exception as exc:
            print(f"PipeRole: {exc}")

        magic = next_magic8()
        try:
            await request(
                DEVCFG,
                enc_time_sync(magic),
                lambda payload: (
                    lambda parsed: parsed if parsed[0] == 0x80 and parsed[1] == magic else None
                )(decode_devcfg(payload)),
                timeout=2.0,
            )
            print("TimeSync: ok")
        except Exception as exc:
            print(f"TimeSync: {exc} (continuing)")

        versions = None
        for _attempt in range(4):
            magic = random.randrange(0, 0xFFFFFFFF)
            try:
                result = await request(
                    SETTING,
                    enc_status_request(magic),
                    lambda payload: (
                        lambda parsed: parsed if parsed and parsed["magic"] == magic else None
                    )(decode_status(payload)),
                    timeout=4.0,
                )
                versions = result
                print(f"Status: left={result['left'] or 'unknown'} right={result['right'] or 'unknown'}")
                if result["left"] and result["right"]:
                    break
            except Exception as exc:
                print(f"status attempt: {exc}")
            await asyncio.sleep(0.4)
        return versions
    finally:
        try:
            await client.stop_notify(EUS_NT)
        except Exception:
            pass


async def run(args) -> int:
    from bleak import BleakClient

    matches = await scan_g2(args.timeout, args.name_filter)
    if not matches:
        print("No matching G2 advertisement found.")
        return 1
    if args.scan_only:
        for _device, name, rssi in matches:
            print(f"{name} (RSSI {rssi})")
        return 0

    if args.address:
        wanted = args.address.upper()
        selected = [row for row in matches if row[0].address.upper() == wanted]
        if not selected:
            print("Requested address was not in the scan result. Try --scan-only first.")
            return 1
        device, name, _rssi = selected[0]
    else:
        masters = [row for row in matches if "_R_" in row[1]]
        if not masters:
            print("Master/right arm not found. Wake the glasses and try again.")
            return 1
        masters.sort(key=lambda row: row[2] if row[2] is not None else -999)
        device, name, _rssi = masters[0]

    print(f"Connecting to {name} ...")
    async with BleakClient(device, timeout=args.connect_timeout) as client:
        mtu = getattr(client, "mtu_size", None)
        print(f"MTU: {mtu if mtu is not None else 'unknown'}")
        versions = await read_versions(client)
    if not versions:
        print("No version response.")
        return 2
    print(f"LEFT : {versions['left'] or 'unknown'}")
    print(f"RIGHT: {versions['right'] or 'unknown'}")
    return 0 if versions["left"] and versions["right"] else 2


def main() -> int:
    parser = argparse.ArgumentParser(description="Read Even G2 firmware versions over BLE (no firmware writes).")
    parser.add_argument("--timeout", type=float, default=8.0, help="BLE scan seconds (default: 8)")
    parser.add_argument("--name-filter", default="Even G2", help="advertised-name substring (default: Even G2)")
    parser.add_argument("--scan-only", action="store_true", help="list matching advertisements and exit")
    parser.add_argument("--address", help="host-specific BLE address/UUID; default picks the right/master arm")
    parser.add_argument("--connect-timeout", type=float, default=15.0, help="BLE connect seconds (default: 15)")
    args = parser.parse_args()
    try:
        return asyncio.run(run(args))
    except ModuleNotFoundError:
        print("bleak is required: python3 -m pip install bleak")
        return 1
    except Exception as exc:
        print(f"error: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
