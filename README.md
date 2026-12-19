<p align="center"><img src="docs/icon.svg" width="112" alt="dongle-battery icon"></p>

<h1 align="center">dongle-battery</h1>

<p align="center">Battery levels of 2.4G wireless keyboards and mice on Linux, for the devices the kernel leaves blank.</p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-2b2b2b" alt="MIT">
  <img src="https://img.shields.io/badge/python-3.8%2B-2b2b2b" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/dependencies-none-2b2b2b" alt="no dependencies">
</p>

Plug the AULA F75 receiver or a Razer HyperSpeed dongle into a Linux box and `upower` shows nothing. The charge is there, but only behind vendor HID reports that the Windows apps send. This tool sends the same reports from Python's standard library and prints the answer, so a status bar can show it.

```
$ dongle-battery
keyboard 73%
mouse    95%
```

## Supported devices

| Device | Dongle USB id | Battery | Extra |
|---|---|---|---|
| AULA F75 (2.4G receiver) | `3554:fa09` | yes, plus "charging" when the cable is in | one colour for the whole board |
| Razer Basilisk V3 X HyperSpeed | `1532:00b9` | yes | |

Only these two were tested. Other AULA boards that use the same Compx receiver may answer the same way; other Razer HyperSpeed mice probably need their product id added to `MICE` in `dongle_battery/razer.py` and sometimes a different transaction id. Pull requests with a tested device are welcome.

## Install

```sh
pip install git+https://github.com/yabogsegodnia/dongle-battery
sudo cp udev/70-dongle-battery.rules /etc/udev/rules.d/
sudo udevadm control --reload && sudo udevadm trigger
```

The udev rule gives the logged-in user access to the two dongles' `hidraw` nodes, so nothing has to run as root. Replug the dongles if the rule does not apply straight away.

## Usage

```sh
dongle-battery              # human-readable
dongle-battery --json       # {"keyboard": 73, "mouse": 95}
dongle-battery --waybar     # one JSON line for a waybar custom module
dongle-battery color ff6a00 --hold   # AULA F75 over 2.4G: one colour until Ctrl+C
```

A value is `null` / `-` when the dongle is unplugged, the user has no access, or the device is asleep. Both devices go to sleep when idle, and a sleeping device does not answer, so expect gaps.

From Python:

```python
from dongle_battery import aula, razer, read_all

read_all()       # {"keyboard": 73 or "cable" or None, "mouse": 95 or None}
aula.battery()
razer.battery()
```

### Waybar

```json
"custom/dongles": {
  "exec": "dongle-battery --waybar",
  "return-type": "json",
  "interval": 300
}
```

The module gets the class `low` when a device is under 20 %. Keep the interval long: every read goes over the radio, and polling the mouse every few seconds keeps its radio awake and drains the battery.

## How it works

<p align="center"><img src="docs/report.svg" width="680" alt="Layout of the AULA battery reply"></p>

AULA F75. The receiver has a vendor HID interface (usage page `0xff02`). Every message is a 20-byte output report starting with `0x13`, and the last byte is the sum of the first 19 modulo 256. Sending `13 4a` makes the receiver answer with the battery: byte 5 is the level from 1 to 100, byte 6 is `0x01` on battery and `0x10` with the cable in (then the level always reads 100). The receiver also pushes other `0x13` frames on its own, so replies are matched by command and checksum. `13 05 01` asks for the model (byte 10 is `0xcd` on an F75), and `13 88 01 00 23 R G B` sets one colour for the whole board.

Razer. The mouse uses the same 90-byte feature report as other Razer devices (the layout documented by openrazer): command class `0x07`, id `0x80`, transaction id `0x1f`. The level comes back as 0 to 255 in argument byte 1. The request goes out with `HIDIOCSFEATURE`, the reply comes back with `HIDIOCGFEATURE` 60 ms later.

## Limitations

- Per-key lighting over the 2.4G receiver is not supported on purpose. Streaming per-key frames through the radio froze the keyboard during testing. With the USB cable in, OpenRGB already drives the F75 per key.
- The single colour has to be resent about every 100 ms (`--hold` does that); otherwise the board goes back to its own effect.
- No battery from Bluetooth mode: Bluetooth devices usually report through BlueZ already.

## Credits

The AULA receiver protocol comes from OpenRGB issue #5166 and its draft merge request, and from the `aula-f75-openrgb-wireless` project by FallenG101. The battery command `0x4a` was found in the BatteryHub-AULA-F75HE project. The Razer report layout follows [openrazer](https://github.com/openrazer/openrazer).

## License

MIT
