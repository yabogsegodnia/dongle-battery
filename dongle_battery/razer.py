"""Razer mice over their HyperSpeed dongle: the battery feature report (openrazer layout).

A 90-byte report (91 with the report id): status, transaction id, remaining packets, protocol type, data size,
command class, command id, 80 argument bytes, CRC (xor of bytes 2..87 of the report), reserved.
Battery: class 0x07, id 0x80, transaction id 0x1f; the level is 0..255 in argument byte 1.
"""
import fcntl
import glob
import os
import time

VENDOR_ID = 0x1532
MICE = {0x00B9: "Basilisk V3 X HyperSpeed"}  # tested; other HyperSpeed mice may need another transaction id
SIZE = 91


def _ioctl(n):
    return (3 << 30) | (SIZE << 16) | (ord("H") << 8) | n  # HIDIOCSFEATURE (6) / HIDIOCGFEATURE (7)


def request():
    req = bytearray(SIZE)
    req[2], req[6], req[7], req[8] = 0x1F, 2, 0x07, 0x80
    for b in req[3:89]:
        req[89] ^= b
    return bytes(req)


def parse_battery(reply):
    """Percent, None unless the reply is a finished (status 2) battery answer."""
    if len(reply) < 11 or reply[1] != 2 or bytes(reply[7:9]) != b"\x07\x80":
        return None
    return round(reply[10] / 255 * 100)


def find():
    """/dev/hidrawN of a known mouse's control interface (usb interface 0), None if none is plugged in."""
    for node in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
        try:
            with open(node + "/device/uevent") as f:
                uevent = f.read().upper()
        except OSError:
            continue
        ours = any(f"HID_ID=0003:{VENDOR_ID:08X}:{pid:08X}" in uevent for pid in MICE)
        if ours and os.path.realpath(node + "/device/..").endswith(":1.0"):
            return "/dev/" + os.path.basename(node)
    return None


def battery():
    """Mouse charge in percent, None if no mouse, no access, or it did not answer (asleep)."""
    path = find()
    if path is None:
        return None
    reply = bytearray(SIZE)
    try:
        fd = os.open(path, os.O_RDWR)
    except OSError:
        return None
    try:
        fcntl.ioctl(fd, _ioctl(6), request())
        time.sleep(0.06)
        fcntl.ioctl(fd, _ioctl(7), reply)
    except OSError:
        return None
    finally:
        os.close(fd)
    return parse_battery(reply)
