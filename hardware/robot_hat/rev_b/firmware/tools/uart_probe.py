#!/usr/bin/env python3
"""Read-only UART bring-up client. It never sends SET_TARGETS/ENABLE_OUTPUTS."""
import argparse
import binascii
import json
import struct
import time

SOF = b"\xa5\x5a"
VERSION = 1
MAX_PAYLOAD = 64
HELLO, STATUS, PING, DISABLE, POWER = 0x01, 0x02, 0x03, 0x12, 0x20


def encode(command, sequence, payload=b""):
    if len(payload) > MAX_PAYLOAD:
        raise ValueError("payload too long")
    body = struct.pack("<BBHH", VERSION, command, sequence, len(payload)) + payload
    return SOF + body + struct.pack("<H", binascii.crc_hqx(body, 0xFFFF))


def read_exact(port, length, deadline):
    out = bytearray()
    while len(out) < length and time.monotonic() < deadline:
        out.extend(port.read(length - len(out)))
    if len(out) != length:
        raise TimeoutError("UART response timed out")
    return bytes(out)


def response(port, command, sequence):
    deadline = time.monotonic() + 0.15
    seen = bytearray()
    while bytes(seen[-2:]) != SOF:
        seen.extend(read_exact(port, 1, deadline))
        if len(seen) > 2:
            del seen[:-2]
    header = read_exact(port, 6, deadline)
    version, reply, seq, length = struct.unpack("<BBHH", header)
    if version != VERSION or length > MAX_PAYLOAD:
        raise ValueError("unsupported/corrupt reply header")
    tail = read_exact(port, length + 2, deadline)
    if binascii.crc_hqx(header + tail[:-2], 0xFFFF) != struct.unpack("<H", tail[-2:])[0]:
        raise ValueError("reply CRC mismatch")
    if (reply, seq) != (command | 0x80, sequence):
        raise ValueError("reply command or sequence mismatch")
    return tail[:-2]


def status_fields(p):
    if len(p) != 23:
        raise ValueError(f"status payload length {len(p)}: {p.hex()}")
    fields = struct.unpack("<BIIBBBBHIHH", p)
    names = ["result", "faults", "uptime_ms", "pca_ready_mask", "ina_present",
             "link_active", "outputs_enabled", "calibration_version",
             "firmware_version", "last_sequence", "command_timeout_ms"]
    return dict(zip(names, fields))


def power_fields(p):
    if len(p) != 32:
        raise ValueError(f"power payload length {len(p)}: {p.hex()}")
    fields = struct.unpack("<BBHIiIhHIii", p)
    names = ["result", "sample_flags", "diagnostic", "sample_ms", "shunt_count",
             "bus_count", "temperature_count", "reserved", "bus_uv", "shunt_nv", "die_temp_mc"]
    return dict(zip(names, fields))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", help="Observed Pi UART device path; do not assume a tty number")
    parser.add_argument("--seconds", type=float, default=3.0)
    args = parser.parse_args()
    try:
        import serial
    except ImportError as exc:
        raise SystemExit("Install host dependency: python3 -m pip install pyserial") from exc
    seq = 0
    with serial.Serial(args.port, 115200, timeout=0.02, write_timeout=0.1) as port:
        def request(command):
            nonlocal seq
            seq = (seq + 1) & 0xFFFF
            port.write(encode(command, seq))
            return response(port, command, seq)
        port.reset_input_buffer()
        print(json.dumps({"hello": status_fields(request(HELLO))}))
        end = time.monotonic() + max(0, args.seconds)
        try:
            while time.monotonic() < end:
                if request(PING) != b"\x00":
                    raise RuntimeError("PING rejected; establish a new HELLO session")
                print(json.dumps({"status": status_fields(request(STATUS)),
                                  "power": power_fields(request(POWER))}))
                time.sleep(0.1)
        finally:
            request(DISABLE)


if __name__ == "__main__":
    main()
