import unittest

from dongle_battery import aula, razer
from dongle_battery.__main__ import waybar


def aula_reply(command, level, power):
    body = [0x13, command, 0, 0, 0, level, power] + [0] * 12
    return bytes(body + [sum(body) & 0xFF])


class Aula(unittest.TestCase):
    def test_packet_checksum(self):
        p = aula.packet(0x13, 0x88, 0x01, 0x00, 0x23, 255, 0, 0)
        self.assertEqual(len(p), 20)
        self.assertEqual(p[19], sum(p[:19]) & 0xFF)
        self.assertEqual(aula.packet(0x13, 0x4A).hex(), "134a" + "00" * 17 + "5d")

    def test_battery_on_battery(self):
        self.assertEqual(aula.parse_battery(aula_reply(0x4A, 73, 0x01)), 73)

    def test_battery_cable(self):
        self.assertEqual(aula.parse_battery(aula_reply(0x4A, 100, 0x10)), "cable")

    def test_reply_with_high_bit(self):
        self.assertEqual(aula.parse_battery(aula_reply(0xCA, 50, 0x01)), 50)

    def test_bad_checksum_or_other_frame(self):
        bad = bytearray(aula_reply(0x4A, 73, 0x01))
        bad[19] ^= 1
        self.assertIsNone(aula.parse_battery(bytes(bad)))
        self.assertIsNone(aula.parse_battery(aula_reply(0x05, 73, 0x01)))
        self.assertIsNone(aula.parse_battery(aula_reply(0x4A, 0, 0x01)))
        self.assertIsNone(aula.parse_battery(b"\x13\x4a"))


class Razer(unittest.TestCase):
    def test_request(self):
        req = razer.request()
        self.assertEqual(len(req), 91)
        self.assertEqual((req[2], req[6], req[7], req[8]), (0x1F, 2, 0x07, 0x80))
        crc = 0
        for b in req[3:89]:
            crc ^= b
        self.assertEqual(req[89], crc)

    def test_parse(self):
        reply = bytearray(91)
        reply[1], reply[7], reply[8], reply[10] = 2, 0x07, 0x80, 242
        self.assertEqual(razer.parse_battery(reply), 95)
        reply[1] = 1  # still busy
        self.assertIsNone(razer.parse_battery(reply))


class Waybar(unittest.TestCase):
    def test_low_class(self):
        out = waybar({"keyboard": 15, "mouse": None})
        self.assertEqual(out["class"], "low")
        self.assertEqual(out["text"], "K 15%")

    def test_charging(self):
        self.assertEqual(waybar({"keyboard": "cable", "mouse": 80})["text"], "K charging M 80%")


if __name__ == "__main__":
    unittest.main()
