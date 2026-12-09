"""PySerial discovery helpers for USB-attached ESP32 boards."""
from __future__ import annotations
from dataclasses import dataclass
import sys
import re
try:
    from serial.tools import list_ports
except ImportError:
    list_ports = None
from platform_support import supported_port_name

VID_PID = (0x10C4, 0xEA60)
@dataclass(frozen=True)
class SerialDevice:
    device: str
    description: str
    vid: int | None = None
    pid: int | None = None

def discover_ports():
    if list_ports is None:
        return []
    devices = []
    for port in list_ports.comports():
        name = getattr(port, "device", "") or ""
        if not supported_port_name(name):
            continue
        devices.append(SerialDevice(name, getattr(port, "description", "") or "Serial device", getattr(port, "vid", None), getattr(port, "pid", None)))
    def sort_key(item):
        match = re.fullmatch(r"COM([0-9]+)", item.device, re.IGNORECASE)
        return ("COM", int(match.group(1))) if match else (item.device, 0)
    return sorted(devices, key=sort_key)

def choose_port(requested=None, input_fn=input):
    ports = discover_ports()
    if requested:
        return requested
    if not ports:
        if sys.platform == "win32":
            expected = "COMx"
        elif sys.platform == "darwin":
            expected = "/dev/cu.*"
        else:
            expected = "/dev/ttyUSB* ou /dev/ttyACM*"
        raise RuntimeError(f"Nenhuma placa serial detectada ({expected}). Conecte o ESP32 ou informe --port.")
    if len(ports) == 1:
        return ports[0].device
    print("Múltiplos dispositivos seriais detectados:")
    for index, port in enumerate(ports, 1):
        cp = " (CP2102)" if (port.vid, port.pid) == VID_PID else ""
        print(f"  {index}) {port.device} — {port.description}{cp}")
    while True:
        answer = input_fn("Selecione o número da placa (ou Ctrl+C para sair): ").strip()
        if answer.isdigit() and 1 <= int(answer) <= len(ports):
            return ports[int(answer)-1].device
        print("Seleção inválida. Tente novamente.")
