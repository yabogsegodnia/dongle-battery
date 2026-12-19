"""AULA F75 over its 2.4G receiver (Compx 3554:fa09).

All traffic is a 20-byte output report 0x13 on the receiver's vendor interface (usage page 0xff02).
Byte 19 is the sum of bytes 0..18, modulo 256.

    13 05 01              ask the model; reply byte 10 is 0xcd for an F75
    13 4a                 ask the battery; reply byte 5 = level 1..100, byte 6 = 0x01 on battery, 0x10 cable in
    13 88 01 00 23 R G B  one colour for the whole board (the board falls back to its own effect
                          unless the colour keeps coming, so resend it every ~100 ms)
"""
import glob
import os
import select
import time

VENDOR_ID, PRODUCT_ID = 0x3554, 0xFA09
VENDOR_PAGE = bytes.fromhex("0602ff0902")  # report descriptor starts with: usage page 0xff02, usage 2
F75 = 0xCD


def packet(*data):
    """A 20-byte 0x13 report with the checksum in the last byte."""
    if len(data) > 19:
        raise ValueError("at most 19 data bytes")
    p = list(data) + [0] * (19 - len(data))
    return bytes(p + [sum(p) & 0xFF])


def valid(reply, command):
    """True if reply is a checksummed answer to command (the receiver also pushes other 0x13 frames)."""
    return (len(reply) >= 20 and reply[0] == 0x13 and reply[1] & 0x7F == command
            and reply[19] == sum(reply[:19]) & 0xFF)


def parse_battery(reply):
    """Percent (1..100), "cable" while charging, None for anything else."""
    if not valid(reply, 0x4A):
        return None
    if reply[6] == 0x10:
        return "cable"  # the level always says 100 while the cable is in
    return reply[5] if 1 <= reply[5] <= 100 else None


def find():
    """/dev/hidrawN of the receiver's vendor interface, None if the receiver is not plugged in."""
    ids = f"{VENDOR_ID:04X}:{PRODUCT_ID:04X}"
    for node in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
        if ids not in os.path.realpath(node + "/device").upper():
            continue
        try:
            with open(node + "/device/report_descriptor", "rb") as f:
                if f.read().startswith(VENDOR_PAGE):
                    return "/dev/" + os.path.basename(node)
        except OSError:
            continue
    return None


class Receiver:
    def __init__(self, path=None):
        path = path or find()
        if path is None:
            raise FileNotFoundError("AULA 2.4G receiver not plugged in")
        self.fd = os.open(path, os.O_RDWR | os.O_NONBLOCK)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def ask(self, command, *args, timeout=0.3):
        """Send 13 <command> <args> and return the first valid reply, None on timeout."""
        os.write(self.fd, packet(0x13, command, *args))
        end = time.monotonic() + timeout
        while (left := end - time.monotonic()) > 0:
            if not select.select([self.fd], [], [], left)[0]:
                return None
            reply = os.read(self.fd, 64)
            if valid(reply, command):
                return reply
        return None

    def model(self):
        """Model id (0xcd = F75), None if the board did not answer (asleep, switched off)."""
        reply = self.ask(0x05, 0x01, timeout=1.0)
        return reply[10] if reply else None

    def battery(self):
        reply = self.ask(0x4A)
        return parse_battery(reply) if reply else None

    def solid(self, r, g, b):
        os.write(self.fd, packet(0x13, 0x88, 0x01, 0x00, 0x23, r, g, b))
        while select.select([self.fd], [], [], 0)[0]:  # drop status reports nobody reads
            os.read(self.fd, 64)

    def close(self):
        os.close(self.fd)


def battery():
    """Keyboard charge: percent, "cable", or None (no receiver, no access, board asleep)."""
    try:
        with Receiver() as rx:
            return rx.battery()
    except OSError:
        return None
