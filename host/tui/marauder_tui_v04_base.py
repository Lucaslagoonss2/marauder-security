#!/usr/bin/env python3
"""LAGOON CYBER / MARAUDER CONSOLE v0.3

A Metasploit-console-inspired TUI for the user's ESP32 Marauder
MARAUDER_PASSIVE_ONLY profile. LIVE mode sends only a strict allow-list of
existing status/passive commands. DEMO and Beacon Lab data are synthetic.
No attack, flooding, deauthentication, credential-capture, or arbitrary
serial-command interface is provided.
"""
from __future__ import annotations

import argparse
from curses_compat import curses
import queue
import re
import threading
import time
from dataclasses import dataclass
from typing import Optional

try:
    import serial
except ImportError:
    serial = None

SAFE_COMMANDS: dict[str, str] = {
    "help": "Show firmware help",
    "status": "Show device status",
    "radio status": "Show radio state",
    "radio wifi on": "Enable passive Wi-Fi receiver",
    "radio wifi off": "Disable Wi-Fi receiver",
    "radio all off": "Disable all radios",
    "scanall": "Start passive Wi-Fi discovery",
    "stopscan": "Stop passive discovery",
    "list -a": "List observed access points",
    "sniffbeacon": "Stream received beacons",
}

RE_BEACON = re.compile(
    r"(?P<rssi>-\d{1,3})\s+Ch:\s*(?P<channel>\d{1,2})\s+"
    r"(?P<bssid>(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2})\s+"
    r"ESSID:\s*(?P<ssid>.*?)(?:\s*\[BUF/CLOSE\]|$)", re.I
)
RE_LIST = re.compile(
    r"\[(?P<idx>\d+)\]\[CH:(?P<channel>\d+)\]\s*"
    r"(?P<ssid>.*?)\s+(?P<rssi>-\d{1,3})(?:\s|$)"
)
RE_WIFI = re.compile(
    r"Wi-Fi:\s+enabled=(\w+)\s+initialized=(\w+)\s+"
    r"started=(\w+)\s+scan=(\w+)", re.I
)
RE_HEAP = re.compile(r"Free heap:\s*(\d+)", re.I)


@dataclass
class AP:
    ssid: str
    channel: str = "?"
    rssi: str = "?"
    bssid: str = "—"
    source: str = "BEACON"
    seen: str = ""


class SerialLink:
    def __init__(self, port: str, baud: int, events: queue.Queue):
        self.port = port
        self.baud = baud
        self.events = events
        self.conn = None
        self.stop_event = threading.Event()
        self.reader: Optional[threading.Thread] = None

    def open(self) -> None:
        if serial is None:
            raise RuntimeError("PySerial ausente. Execute ./install.sh ou instale pyserial no ambiente virtual.")
        from platform_support import serial_open_options
        conn = serial.Serial(port=None, baudrate=self.baud, timeout=0.12, write_timeout=0.5, **serial_open_options())
        conn.port = self.port
        # Lower DTR/RTS before opening to reduce (not guarantee against) auto-reset.
        try:
            conn.dtr = False
            conn.rts = False
        except Exception:
            pass
        conn.open()
        self.conn = conn
        self.stop_event.clear()
        self.reader = threading.Thread(target=self._reader, daemon=True, name="marauder-v03-rx")
        self.reader.start()
        self.events.put(("info", f"Serial session open: {self.port} @ {self.baud}"))
        self.events.put(("info", "LIVE command policy: fixed passive/status allow-list only."))
        self.events.put(("warn", "Close Arduino Serial Monitor before connecting this console."))

    def _reader(self) -> None:
        pending = bytearray()
        while not self.stop_event.is_set():
            try:
                if not self.conn or not self.conn.is_open:
                    break
                chunk = self.conn.read(512)
                if not chunk:
                    continue
                pending.extend(chunk)
                while b"\n" in pending:
                    raw, _, rest = pending.partition(b"\n")
                    pending = bytearray(rest)
                    text = raw.decode("utf-8", errors="replace").rstrip("\r\x00\t ")
                    if text.strip():
                        self.events.put(("serial", text))
                # Firmware buffer output may arrive without line endings.
                if len(pending) >= 900:
                    text = pending.decode("utf-8", errors="replace").replace("\x00", " ").strip()
                    pending.clear()
                    if text:
                        self.events.put(("serial", text))
            except Exception as exc:
                self.events.put(("error", f"Serial read error: {exc}"))
                break

    def send(self, command: str) -> None:
        if command not in SAFE_COMMANDS:
            raise ValueError("Blocked: command is not in the passive LIVE allow-list.")
        if not self.conn or not self.conn.is_open:
            raise RuntimeError("ESP32 serial link is closed.")
        self.conn.write((command + "\n").encode("ascii"))
        self.conn.flush()
        self.events.put(("sent", f"{command}"))

    def close(self) -> None:
        self.stop_event.set()
        if self.conn:
            try:
                self.conn.close()
            except Exception:
                pass
            self.conn = None


class MarauderConsole:
    def __init__(self, stdscr, args):
        self.stdscr = stdscr
        self.args = args
        self.events: queue.Queue = queue.Queue()
        self.link: Optional[SerialLink] = None
        self.mode = "DEMO" if args.demo else "LIVE"
        self.running = True
        self.input_buffer = ""
        self.history: list[str] = []
        self.history_index: Optional[int] = None
        self.wifi = "unknown"
        self.initialized = "unknown"
        self.started = "unknown"
        self.scanning = False
        self.bluetooth = "blocked / NVS safety"
        self.heap = "—"
        self.firmware = "—"
        self.hardware = "—"
        self.aps: dict[str, AP] = {}
        self.logs: list[tuple[str, str, str]] = []
        self.last_rx = "—"
        self.demo_populated = False
        self.init_curses()

    def init_curses(self):
        self.stdscr.nodelay(True)
        self.stdscr.keypad(True)
        try:
            curses.curs_set(1)
        except curses.error:
            pass
        if curses.has_colors():
            curses.start_color()
            try:
                curses.use_default_colors()
            except curses.error:
                pass
            # msfconsole-inspired red / cyan / muted terminal palette.
            curses.init_pair(1, 203 if curses.COLORS >= 256 else curses.COLOR_RED, -1)
            curses.init_pair(2, 110 if curses.COLORS >= 256 else curses.COLOR_CYAN, -1)
            curses.init_pair(3, 220 if curses.COLORS >= 256 else curses.COLOR_YELLOW, -1)
            curses.init_pair(4, 141 if curses.COLORS >= 256 else curses.COLOR_MAGENTA, -1)
            curses.init_pair(5, 255 if curses.COLORS >= 256 else curses.COLOR_WHITE, -1)
            curses.init_pair(6, 114 if curses.COLORS >= 256 else curses.COLOR_GREEN, -1)

    def c(self, pair: int, bold: bool = False):
        attr = curses.color_pair(pair) if curses.has_colors() else curses.A_NORMAL
        return attr | (curses.A_BOLD if bold else 0)

    def put(self, y: int, x: int, text: str, attr: int = 0, maxlen: Optional[int] = None):
        h, w = self.stdscr.getmaxyx()
        if y < 0 or y >= h or x < 0 or x >= w:
            return
        limit = max(0, w - x - 1)
        if maxlen is not None:
            limit = min(limit, maxlen)
        try:
            self.stdscr.addnstr(y, x, str(text), limit, attr)
        except curses.error:
            pass

    def box(self, y: int, x: int, h: int, w: int, title: str, pair: int = 1):
        H, W = self.stdscr.getmaxyx()
        if h < 2 or w < 2 or y < 0 or x < 0 or y + h > H or x + w > W:
            return
        try:
            win = curses.newwin(h, w, y, x)
            win.attrset(self.c(pair))
            win.box()
            win.addnstr(0, 2, f" {title} ", max(0, w - 5), self.c(pair, True))
            win.noutrefresh()
        except curses.error:
            pass

    def log(self, text: str, kind: str = "info"):
        self.logs.append((time.strftime("%H:%M:%S"), kind.upper(), str(text)))
        self.logs = self.logs[-160:]

    @staticmethod
    def normalize_line(text: str) -> str:
        text = text.replace("[BUF/BEGIN]", " ").replace("[BUF/CLOSE]", " ").replace("\x00", " ")
        return "".join(ch if ch.isprintable() else " " for ch in text).strip()

    def upsert_ap(self, ap: AP):
        ap.seen = time.strftime("%H:%M:%S")
        if ap.bssid != "—":
            key = ap.bssid.lower()
            old = self.aps.get(key)
            if old and old.source == "DEMO" and ap.source != "DEMO":
                pass
            self.aps[key] = ap
            return
        for existing in self.aps.values():
            if existing.ssid == ap.ssid:
                existing.channel = ap.channel
                existing.rssi = ap.rssi
                existing.source = "LIST + BEACON" if existing.bssid != "—" else "LIST"
                existing.seen = ap.seen
                return
        self.aps[f"list:{ap.ssid}:{ap.channel}"] = ap

    def handle_line(self, raw: str):
        clean = self.normalize_line(raw)
        if not clean:
            return
        self.last_rx = time.strftime("%H:%M:%S")
        self.log(clean, "rx")
        low = clean.lower()
        if "listening for wi-fi beacons" in low:
            self.scanning = True
        if "stopping scan" in low:
            self.scanning = False
        wm = RE_WIFI.search(clean)
        if wm:
            self.wifi, self.initialized, self.started, scan = wm.groups()
            self.scanning = scan.lower() == "yes"
        hm = RE_HEAP.search(clean)
        if hm:
            self.heap = hm.group(1)
        if clean.startswith("Firmware:"):
            self.firmware = clean.split(":", 1)[1].strip()
        if clean.startswith("Hardware:"):
            self.hardware = clean.split(":", 1)[1].strip()
        if "bluetooth:" in low and "blocked" in low:
            self.bluetooth = "blocked / NVS safety"
        if "wi-fi enabled" in low:
            self.wifi = "yes"
        elif "wi-fi disabled" in low:
            self.wifi = "no"
        bm = RE_BEACON.search(clean)
        if bm:
            d = bm.groupdict()
            ssid = (d["ssid"] or "").strip().strip("\x00") or "<hidden>"
            self.upsert_ap(AP(ssid, d["channel"], d["rssi"], d["bssid"].upper(), "BEACON"))
        lm = RE_LIST.search(clean)
        if lm:
            d = lm.groupdict()
            ssid = (d["ssid"] or "").strip() or "<hidden>"
            self.upsert_ap(AP(ssid, d["channel"], d["rssi"], "—", "LIST"))

    def process_events(self):
        while True:
            try:
                kind, value = self.events.get_nowait()
            except queue.Empty:
                break
            if kind == "serial":
                self.handle_line(value)
            elif kind == "error":
                self.log(value, "error")
            else:
                self.log(value, kind)

    def demo_data(self):
        records = [
            AP("LAB-ROUTER", "1", "-42", "02:11:22:33:44:01", "DEMO"),
            AP("LAB-IOT", "6", "-61", "02:11:22:33:44:02", "DEMO"),
            AP("LAB-GUEST", "11", "-73", "02:11:22:33:44:03", "DEMO"),
            AP("LAB-HIDDEN", "3", "-81", "02:11:22:33:44:04", "DEMO"),
        ]
        for ap in records:
            self.upsert_ap(ap)
        self.wifi, self.initialized, self.started = "yes", "yes", "yes"
        self.demo_populated = True

    def demo_burst(self):
        if self.mode != "DEMO":
            self.log("Beacon Lab is local DEMO only; no RF action is available in LIVE mode.", "warn")
            return
        for i in range(1, 25):
            self.upsert_ap(AP(
                f"SIM-BEACON-{i:02d}", str((i % 11) + 1), str(-35 - ((i * 7) % 55)),
                f"02:7A:00:00:{(i // 256):02X}:{i:02X}", "SIM"
            ))
        self.log("Beacon Lab: 24 synthetic beacon records added locally; no RF transmission.", "demo")

    def local_command(self, command: str) -> bool:
        if command in ("quit", "exit"):
            self.running = False
            return True
        if command == "clear":
            self.logs.clear()
            return True
        if command in ("beacon lab", "beacon-lab", "sim burst"):
            self.demo_burst()
            return True
        if command in ("show ap", "show aps"):
            self.log(f"{len(self.aps)} AP record(s) currently in the table.", "info")
            return True
        if command == "help":
            self.show_help()
            if self.mode == "LIVE":
                self.send_safe("help")
            return True
        return False

    def send_safe(self, command: str):
        if command not in SAFE_COMMANDS:
            self.log("Blocked: command is not in the LIVE passive allow-list.", "error")
            return
        if self.mode == "DEMO":
            self.log(f"DEMO: {command} (not sent to hardware)", "demo")
            self.demo_command(command)
            return
        try:
            if not self.link:
                raise RuntimeError("Serial link is not open.")
            self.link.send(command)
            if command == "scanall":
                self.scanning = True
            elif command == "stopscan":
                self.scanning = False
            elif command == "radio wifi on":
                self.wifi = "yes"
            elif command in ("radio wifi off", "radio all off"):
                self.wifi = "no"
                self.scanning = False
        except Exception as exc:
            self.log(str(exc), "error")

    def demo_command(self, command: str):
        if command in ("status", "radio status", "list -a", "help"):
            if command == "list -a" and not self.demo_populated:
                self.demo_data()
        elif command == "radio wifi on":
            self.wifi, self.initialized, self.started = "yes", "yes", "yes"
        elif command in ("radio wifi off", "radio all off"):
            self.wifi, self.initialized, self.started = "no", "no", "no"
            self.scanning = False
        elif command == "scanall":
            self.scanning = True
            if not self.demo_populated:
                self.demo_data()
        elif command == "stopscan":
            self.scanning = False

    def execute(self, raw: str):
        command = " ".join(raw.strip().lower().split())
        if not command:
            return
        self.history.append(command)
        self.history = self.history[-80:]
        self.history_index = None
        self.log(f"lagoon > {command}", "cmd")
        if self.local_command(command):
            return
        if command in SAFE_COMMANDS:
            self.send_safe(command)
            return
        self.log("Unknown or blocked command. Type help for the allowed command list.", "warn")

    def show_help(self):
        self.log("LIVE: help | status | radio status | radio wifi on/off | radio all off | scanall | stopscan | list -a | sniffbeacon", "help")
        self.log("LOCAL: clear | show ap | beacon lab (DEMO only) | quit", "help")
        self.log("F1 help · F2 status · F3 radio · F4 Wi-Fi on · F5 scan · F6 stop · F7 list · F8 beacon stream · F9 radios off · F10 quit", "help")

    def command_key(self, key: int):
        mapping = {
            curses.KEY_F1: "help",
            curses.KEY_F2: "status",
            curses.KEY_F3: "radio status",
            curses.KEY_F4: "radio wifi on",
            curses.KEY_F5: "scanall",
            curses.KEY_F6: "stopscan",
            curses.KEY_F7: "list -a",
            curses.KEY_F8: "sniffbeacon",
            curses.KEY_F9: "radio all off",
        }
        if key in mapping:
            self.execute(mapping[key])
        elif key == curses.KEY_F10:
            self.running = False

    def draw(self):
        self.stdscr.erase()
        h, w = self.stdscr.getmaxyx()
        if h < 29 or w < 96:
            self.put(0, 1, "Increase terminal size to at least 96 columns x 29 rows.", self.c(3, True))
            self.put(2, 1, "F10 / Ctrl+C to quit", self.c(2))
            self.stdscr.noutrefresh()
            return

        # Compact ASCII banner inspired by classic security consoles.
        banner = [
            r"  _                              ____      _                 ",
            r" | |    __ _  __ _  ___  ___ _ __/ ___|   _| |__   ___ _ __  ",
            r" | |   / _` |/ _` |/ _ \/ _ \ '__\___ \  | | '_ \ / _ \ '__|",
            r" | |__| (_| | (_| |  __/  __/ |   ___) | | | |_) |  __/ |   ",
            r" |_____\__,_|\__, |\___|\___|_|  |____/  |_|_.__/ \___|_|   ",
            r"             |___/ [ LAGOON CYBER // ESP32 PASSIVE SECURITY MONITOR ]",
        ]
        for i, line in enumerate(banner):
            self.put(i, 2, line, self.c(1 if i < 5 else 2, i == 0))
        mode_color = 6 if self.mode == "LIVE" else 3
        self.put(0, max(2, w - 22), f"{self.mode}  {time.strftime('%H:%M:%S')}", self.c(mode_color, True))
        self.put(6, 2, "=" * (w - 4), self.c(2))

        connected = self.mode == "DEMO" or bool(self.link and self.link.conn and self.link.conn.is_open)
        conn_text = "CONNECTED" if connected else "DISCONNECTED"
        conn_color = 6 if connected else 4
        self.put(7, 2, f"[+] SESSION: {self.mode:<4}  DEVICE: {conn_text:<12}  PORT: {self.args.port if self.mode == 'LIVE' else 'LOCAL DEMO'}", self.c(conn_color, True))
        self.put(8, 2, f"[+] WIFI: {self.wifi.upper():<8} INIT: {self.initialized.upper():<8} STARTED: {self.started.upper():<8} SCAN: {'RUNNING' if self.scanning else 'STOPPED'}", self.c(6 if self.wifi == 'yes' else 3))
        self.put(9, 2, f"[!] BLUETOOTH: {self.bluetooth.upper()}   [*] FW: {self.firmware}   [*] HEAP: {self.heap}   [*] LAST RX: {self.last_rx}", self.c(3))

        panel_y = 11
        log_h = min(8, max(6, h // 5))
        log_y = h - log_h - 3
        panel_h = max(7, log_y - panel_y - 1)
        left_x, left_w = 1, 39
        right_x, right_w = 41, w - 42
        self.box(panel_y, left_x, panel_h, left_w, "MODULES / AUXILIARY", 1)
        self.box(panel_y, right_x, panel_h, right_w, f"ACCESS POINTS / {len(self.aps)} OBSERVED", 2)

        left_lines = [
            ("01  auxiliary/wifi/beacon_monitor", 2),
            ("    passive beacon receiver", 5),
            ("02  auxiliary/wifi/network_inventory", 2),
            ("    AP list / channel / RSSI", 5),
            ("03  auxiliary/esp32/radio_status", 2),
            ("    Wi-Fi state / heap / firmware", 5),
            ("04  auxiliary/wifi/beacon_lab", 3),
            ("    synthetic DEMO only / no RF", 5),
            ("", 5),
            ("[F1] help   [F2] status", 6),
            ("[F3] radio  [F4] Wi-Fi on", 6),
            ("[F5] scan   [F6] stop", 6),
            ("[F7] list   [F8] beacons", 6),
            ("[F9] all off [F10] quit", 6),
        ]
        for i, (line, pair) in enumerate(left_lines[:panel_h - 2]):
            self.put(panel_y + 1 + i, left_x + 2, line, self.c(pair, i in (0, 2, 4, 6)))

        self.put(panel_y + 1, right_x + 2, "#   SSID                         CH   RSSI    BSSID                 SOURCE", self.c(5, True))
        self.put(panel_y + 2, right_x + 2, "-" * (right_w - 5), self.c(2))
        rows = sorted(self.aps.values(), key=lambda ap: (ap.ssid.lower(), ap.channel))
        max_rows = panel_h - 4
        if not rows:
            self.put(panel_y + 4, right_x + 4, "No AP records yet. Use F4 then F5 to observe beacons.", self.c(3))
        for i, ap in enumerate(rows[:max_rows]):
            line = f"{i:02d}  {ap.ssid[:27]:<28} {ap.channel:<4} {ap.rssi:<7} {ap.bssid:<21} {ap.source}"
            self.put(panel_y + 3 + i, right_x + 2, line, self.c(6 if ap.source in ("BEACON", "LIST + BEACON") else 5))

        self.box(log_y, 1, log_h, w - 2, "CONSOLE / SESSION OUTPUT", 4)
        visible = self.logs[-(log_h - 2):]
        for idx, (stamp, kind, text) in enumerate(visible):
            color = 4 if kind == "ERROR" else 3 if kind in ("WARN", "DEMO") else 6 if kind in ("RX", "INFO") else 5
            line = f"{stamp}  {kind:<5} {text}"
            self.put(log_y + 1 + idx, 3, line, self.c(color), w - 6)

        self.put(h - 2, 2, f"lagoon > {self.input_buffer}", self.c(6, True), w - 4)
        self.put(h - 1, 2, "F1 HELP  F2 STATUS  F3 RADIO  F4 WIFI ON  F5 SCAN  F6 STOP  F7 LIST  F8 LIVE AUDIT  F9 ALL OFF  F10 EXIT", self.c(2), w - 4)
        self.stdscr.noutrefresh()

    def handle_key(self, key: int):
        if key == curses.KEY_RESIZE:
            self.stdscr.clear()
            return
        if key == curses.KEY_F10:
            self.running = False
            return
        if key in (curses.KEY_F1, curses.KEY_F2, curses.KEY_F3, curses.KEY_F4,
                   curses.KEY_F5, curses.KEY_F6, curses.KEY_F7, curses.KEY_F8, curses.KEY_F9):
            self.command_key(key)
            return
        if key in (10, 13, curses.KEY_ENTER):
            raw = self.input_buffer
            self.input_buffer = ""
            self.execute(raw)
            return
        if key in (curses.KEY_BACKSPACE, 127, 8):
            self.input_buffer = self.input_buffer[:-1]
            return
        if key == 27:  # Escape clears current input only.
            self.input_buffer = ""
            return
        if key == curses.KEY_UP and self.history:
            if self.history_index is None:
                self.history_index = len(self.history) - 1
            else:
                self.history_index = max(0, self.history_index - 1)
            self.input_buffer = self.history[self.history_index]
            return
        if key == curses.KEY_DOWN and self.history_index is not None:
            self.history_index = min(len(self.history), self.history_index + 1)
            self.input_buffer = self.history[self.history_index] if self.history_index < len(self.history) else ""
            return
        if 32 <= key <= 126 and len(self.input_buffer) < 110:
            self.input_buffer += chr(key)

    def run(self):
        if self.mode == "DEMO":
            self.demo_data()
            self.log("DEMO mode: sample APs are synthetic; no serial or RF used.", "demo")
            self.log("Type 'beacon lab' to add 24 synthetic records locally.", "info")
        else:
            try:
                self.link = SerialLink(self.args.port, self.args.baud, self.events)
                self.link.open()
            except Exception as exc:
                self.log(f"Could not open {self.args.port}: {exc}", "error")
                self.log("Close Arduino Serial Monitor and check the uucp group/permissions.", "warn")
        self.show_help()
        while self.running:
            self.process_events()
            self.draw()
            key = self.stdscr.getch()
            if key != -1:
                self.handle_key(key)
            time.sleep(0.025)
        if self.link:
            self.link.close()


def main():
    parser = argparse.ArgumentParser(description="LAGOON CYBER Marauder Console v0.3")
    parser.add_argument("--port", default=None, help="Porta serial; por padrão detecta automaticamente")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--demo", action="store_true", help="Synthetic local demo; no serial/RF")
    args = parser.parse_args()
    if not args.demo:
        try:
            from serial_ports import choose_port
            args.port = choose_port(args.port)
        except (RuntimeError, KeyboardInterrupt) as exc:
            raise SystemExit(str(exc))
    else:
        args.port = args.port or "DEMO"
    from curses_compat import run as run_curses
    run_curses(lambda stdscr: MarauderConsole(stdscr, args).run())


if __name__ == "__main__":
    main()
