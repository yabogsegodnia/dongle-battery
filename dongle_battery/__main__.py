"""dongle-battery [--json | --waybar]   |   dongle-battery color RRGGBB [--hold]"""
import argparse
import json
import sys
import time

from . import aula, read_all

LOW = 20


def label(value):
    if value is None:
        return "-"
    return "charging" if value == "cable" else f"{value}%"


def waybar(levels):
    shown = {k: v for k, v in levels.items() if v is not None}
    text = " ".join(f"{k[0].upper()} {label(v)}" for k, v in shown.items())
    tooltip = "\n".join(f"{k}: {label(v)}" for k, v in levels.items())
    low = any(isinstance(v, int) and v < LOW for v in shown.values())
    return {"text": text, "tooltip": tooltip, "class": "low" if low else "ok"}


def color(hexcolor, hold):
    try:
        r, g, b = bytes.fromhex(hexcolor.lstrip("#"))
    except ValueError:
        sys.exit(f"colour must be RRGGBB, got {hexcolor!r}")
    try:
        rx = aula.Receiver()
    except OSError as e:
        sys.exit(f"cannot open the AULA receiver: {e}")
    with rx:
        if rx.model() is None:
            sys.exit("keyboard did not answer (asleep or switched off?)")
        while True:
            rx.solid(r, g, b)
            if not hold:
                return
            time.sleep(0.1)  # the board returns to its own effect if the colour stops coming


def main(argv=None):
    p = argparse.ArgumentParser(prog="dongle-battery", description=__doc__)
    p.add_argument("--json", action="store_true", help="print a JSON object")
    p.add_argument("--waybar", action="store_true", help="print one line for a waybar custom module")
    sub = p.add_subparsers(dest="cmd")
    c = sub.add_parser("color", help="one colour on an AULA F75 over the 2.4G receiver")
    c.add_argument("rgb", help="RRGGBB")
    c.add_argument("--hold", action="store_true", help="keep sending until Ctrl+C")
    a = p.parse_args(argv)
    if a.cmd == "color":
        try:
            color(a.rgb, a.hold)
        except KeyboardInterrupt:
            pass
        return
    levels = read_all()
    if a.waybar:
        print(json.dumps(waybar(levels)))
    elif a.json:
        print(json.dumps(levels))
    else:
        for name, value in levels.items():
            print(f"{name:9}{label(value)}")


if __name__ == "__main__":
    main()
