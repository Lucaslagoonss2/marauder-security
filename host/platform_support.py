"""Small OS adapters shared by serial discovery and serial opening."""
from __future__ import annotations

import os
import re
import sys


def serial_open_options(os_name: str | None = None) -> dict:
    """Return pySerial options supported on this OS.

    pySerial documents exclusive access as POSIX-only. Windows opens a COM
    handle with exclusive sharing semantics in its backend.
    """
    return {"exclusive": True} if (os_name or os.name) == "posix" else {}


def supported_port_name(name: str, platform: str | None = None) -> bool:
    platform = platform or sys.platform
    if platform == "win32":
        return bool(re.fullmatch(r"COM[1-9][0-9]*", name, re.IGNORECASE))
    if platform == "darwin":
        return bool(re.fullmatch(r"/dev/(?:cu|tty)\.[A-Za-z0-9._-]+", name))
    if platform.startswith("linux"):
        return bool(re.fullmatch(r"/dev/(?:ttyUSB[0-9]+|ttyACM[0-9]+)", name))
    return False
