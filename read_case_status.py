#!/usr/bin/env python3
"""Read Even G2 charging-case version and telemetry over USB serial.

The retail case exposes a WCH CH340/CH341 serial console at 1,000,000 baud.
This script sends only the read-only queries DEA0 (case firmware) and DEA3
(presence/telemetry). It does not send DEB0 or any write or reset command.
Opening the console may reset the case itself; it does not write temple
firmware.

Requires pyserial:  python3 -m pip install pyserial
Example:  python3 read_case_status.py --port /dev/cu.usbserial-XXXX
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time


def parse_case_status(text: str) -> dict:
    """Parse the case version and DEA3 telemetry into a JSON-friendly dict."""
    version_match = re.search(r"\bB200\s+(\d+\.\d+\.\d+)\b", text)
    pattern = (
        r"B200\s+vol:(-?\d+)\s+pct:(-?\d+),\s*open:(\d+),\s*usb:(\d+),\s*cur:(-?\d+),"
        r"\s*GLS_L:(\d+),\s*GLS_R:(\d+)\s+temp:(-?\d+)"
        r"(?:,\s*chEn:(\d+),\s*aging:(\d+),\s*otaGls:(\d+))?"
    )
    telemetry_matches = list(re.finditer(pattern, text))
    telemetry_match = next(
        (m for m in telemetry_matches if m.group(9) is not None),
        telemetry_matches[0] if telemetry_matches else None,
    )
    if not version_match:
        raise ValueError("case firmware version (B200 x.y.z) not found")
    if not telemetry_match:
        raise ValueError("case telemetry (vol/pct/GLS_L/GLS_R) not found")
    g = telemetry_match.groups()

    def flag(index: int):
        return None if g[index] is None else bool(int(g[index]))

    return {
        "case_version": version_match.group(1),
        "left_present": bool(int(g[5])),
        "right_present": bool(int(g[6])),
        "battery_mv": int(g[0]),
        "battery_percent": int(g[1]),
        "lid_open": bool(int(g[2])),
        "usb_present": bool(int(g[3])),
        "current_raw": int(g[4]),
        "temperature_raw": int(g[7]),
        "charging_enabled": flag(8),
        "aging": flag(9),
        "ota_gls": None if g[10] is None else int(g[10]),
    }


def _drain(port, duration: float) -> bytes:
    deadline = time.monotonic() + duration
    captured = bytearray()
    while time.monotonic() < deadline:
        captured.extend(port.read(4096))
    return bytes(captured)


def read_case_status(port_name: str) -> dict:
    try:
        import serial
    except ModuleNotFoundError as exc:
        raise SystemExit("pyserial is required: python3 -m pip install pyserial") from exc

    port = serial.Serial()
    port.port = port_name
    port.baudrate = 1_000_000
    port.bytesize = serial.EIGHTBITS
    port.parity = serial.PARITY_NONE
    port.stopbits = serial.STOPBITS_ONE
    port.timeout = 0.2
    port.write_timeout = 1.0
    port.dtr = True
    port.rts = True
    try:
        port.open()
        time.sleep(0.05)
        port.rts = False
        captured = bytearray(_drain(port, 2.5))
        port.reset_input_buffer()
        if port.write(b"DEA0\n") != 5:
            raise OSError("DEA0 query write was truncated")
        port.flush()
        captured.extend(_drain(port, 0.9))
        port.reset_input_buffer()
        if port.write(b"DEA3\n") != 5:
            raise OSError("DEA3 query write was truncated")
        port.flush()
        captured.extend(_drain(port, 1.0))
    finally:
        try:
            port.close()
        except Exception:
            pass
    text = bytes(captured).decode("utf-8", "replace")
    return parse_case_status(text)


def main() -> int:
    parser = argparse.ArgumentParser(description="Read G2 case version/telemetry over USB serial (no writes).")
    parser.add_argument("--port", required=True, help="serial port, e.g. /dev/cu.usbserial-XXXX or COM3")
    args = parser.parse_args()
    try:
        status = read_case_status(args.port)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(status, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
