"""Battery levels of 2.4G wireless keyboards and mice that Linux does not report on its own."""
from . import aula, razer

__version__ = "0.1.0"
DEVICES = {"keyboard": aula.battery, "mouse": razer.battery}


def read_all():
    """{"keyboard": .., "mouse": ..}: percent, "cable" (keyboard charging) or None (absent or asleep)."""
    return {name: read() for name, read in DEVICES.items()}
