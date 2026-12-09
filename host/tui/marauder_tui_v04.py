from pathlib import Path
import importlib.util
import sys
import time
import csv
from curses_compat import curses
import subprocess
import re
import os
import shlex
import shutil
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from user_paths import log_dir, export_dir

def csv_safe(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")) and not re.fullmatch(r"-?\d+(?:\.\d+)?", value.lstrip()):
        return "'" + value
    return value

BASE = Path(__file__).with_name("marauder_tui_v04_base.py")
spec = importlib.util.spec_from_file_location("lagoon_v03", BASE)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)

BaseConsole = module.MarauderConsole

class LagoonV04(BaseConsole):
    def __init__(self, stdscr, args):
        self.session_started = time.monotonic()
        self.last_auto_refresh = time.monotonic()
        self.auto_refresh_enabled = True
        self.log_dir = log_dir()
        self.log_dir.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y%m%d_%H%M%S")
        self.log_path = self.log_dir / f"lagoon_v04_{stamp}.log"
        self.csv_path = export_dir() / f"lagoon_v04_aps_{stamp}.csv"
        super().__init__(stdscr, args)

        try:
            self.stdscr.keypad(True)
            self.stdscr.nodelay(True)
            curses.curs_set(1)
        except curses.error:
            pass

        # Entrada de teclado com timeout curto.
        try:
            self.stdscr.keypad(True)
            self.stdscr.nodelay(True)
            # Usa polling de teclado da v0.3.
            curses.curs_set(1)
        except curses.error:
            pass
        self.log("LAGOON CYBER v0.4 initialized", "info")

    def log(self, text, kind="info"):
        try:
            with self.log_path.open("a", encoding="utf-8") as f:
                f.write(
                    f"{time.strftime('%Y-%m-%d %H:%M:%S')} "
                    f"[{kind.upper()}] {text}\n"
                )
        except OSError:
            pass
        super().log(text, kind)

    def send_safe(self, command):
        super().send_safe(command)
        if command == "scanall":
            self.last_auto_refresh = time.monotonic()

    def process_events(self):
        super().process_events()
        now = time.monotonic()
        if (
            self.mode == "LIVE"
            and self.scanning
            and self.auto_refresh_enabled
            and self.link
            and now - self.last_auto_refresh >= 10
        ):
            self.last_auto_refresh = now
            self.send_safe("list -a")
            self.log("Automatic AP table refresh requested", "info")

    def export_snapshot(self):
        try:
            self.csv_path.parent.mkdir(parents=True, exist_ok=True)
            with self.csv_path.open("w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "SSID", "BSSID", "CHANNEL", "RSSI", "SOURCE", "LAST_SEEN"
                ])
                for ap in self.aps.values():
                    writer.writerow([csv_safe(value) for value in (
                        ap.ssid, ap.bssid, ap.channel,
                        ap.rssi, ap.source, ap.seen
                    )])
            self.log(f"CSV exported: {self.csv_path}", "info")
        except (OSError, AttributeError) as exc:
            self.log(f"CSV export failed: {exc}", "error")

    def local_command(self, command):
        command = " ".join(command.lower().split())
        if command == "loop on":
            self.auto_refresh_enabled = True
            self.last_auto_refresh = time.monotonic()
            self.log("Automatic refresh enabled", "info")
            return True
        if command == "loop off":
            self.auto_refresh_enabled = False
            self.log("Automatic refresh disabled", "warn")
            return True
        if command == "export":
            self.export_snapshot()
            return True
        if command == "session log":
            self.log(f"Log: {self.log_path}", "info")
            return True
        return super().local_command(command)

    def open_live_audit(self):
        viewer = Path(__file__).resolve().parents[1] / "live_audit" / "marauder_live_audit.py"

        if not viewer.is_file():
            self.log("LIVE AUDIT viewer não encontrado.", "error")
            return

        current = getattr(self, "audit_window", None)
        if current is not None and current.poll() is None:
            self.log("LIVE AUDIT já está aberto.", "info")
            return

        try:
            command = [sys.executable, str(viewer), str(self.log_path)]
            if os.name == "nt":
                self.audit_window = subprocess.Popen(command, creationflags=subprocess.CREATE_NEW_CONSOLE)
            elif sys.platform == "darwin":
                shell_command = shlex.join(command)
                apple_script = 'tell application "Terminal" to do script "' + shell_command.replace("\\", "\\\\").replace('"', '\\"') + '"'
                self.audit_window = subprocess.Popen(["osascript", "-e", apple_script], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                terminals = (
                    ("kitty", ["--title", "MARAUDER SECURITY // LIVE AUDIT", "--"]),
                    ("gnome-terminal", ["--title", "MARAUDER SECURITY // LIVE AUDIT", "--"]),
                    ("konsole", ["--separate", "--title", "MARAUDER SECURITY // LIVE AUDIT", "-e"]),
                    ("xterm", ["-T", "MARAUDER SECURITY // LIVE AUDIT", "-e"]),
                )
                terminal = next(((shutil.which(name), args) for name, args in terminals if shutil.which(name)), None)
                if terminal is None:
                    raise RuntimeError("Nenhum terminal secundário suportado foi encontrado (kitty, gnome-terminal, konsole ou xterm).")
                executable, prefix = terminal
                self.audit_window = subprocess.Popen(
                    [executable, *prefix, *command],
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, start_new_session=True
                )
            self.log("LIVE AUDIT aberto; acompanhando a sessão atual.", "info")
        except Exception as exc:
            self.log(f"Não foi possível abrir o LIVE AUDIT: {exc}", "error")

    def handle_key(self, key):
        if key == getattr(curses, "KEY_F8", -995):
            self.open_live_audit()
            return

        if key == getattr(curses, "KEY_F11", -999):
            self.auto_refresh_enabled = not self.auto_refresh_enabled
            self.last_auto_refresh = time.monotonic()
            self.log(
                "Automatic refresh " +
                ("enabled" if self.auto_refresh_enabled else "disabled"),
                "info"
            )
            return

        if key == getattr(curses, "KEY_F12", -998):
            self.export_snapshot()
            return

        super().handle_key(key)

    def draw(self):
        super().draw()

        h, w = self.stdscr.getmaxyx()

        if h < 29 or w < 110:
            return

        # Limpa o cabeçalho anterior uma única vez.
        for y in range(0, 7):
            self.put(y, 0, " " * (w - 1), self.c(5))

        # ASCII MARAUDER SECURITY.
        font = {
            "M": ["10001","11011","10101","10101","10101"],
            "A": ["01110","10001","10001","11111","10001"],
            "R": ["11110","10001","11110","10100","10010"],
            "U": ["10001","10001","10001","10001","01110"],
            "D": ["11110","10001","10001","10001","11110"],
            "E": ["11111","10000","11110","10000","11111"],
            "S": ["01111","10000","01110","00001","11110"],
            "C": ["01111","10000","10000","10000","01111"],
            "I": ["11111","00100","00100","00100","11111"],
            "T": ["11111","00100","00100","00100","00100"],
            "Y": ["10001","01010","00100","00100","00100"],
            " ": ["00000","00000","00000","00000","00000"]
        }

        title = "MARAUDER SECURITY"

        art = [
            " ".join(
                "".join("#" if bit == "1" else " " for bit in font[ch][row])
                for ch in title
            )
            for row in range(5)
        ]

        for i, line in enumerate(art):
            self.put(1 + i, 2, line, self.c(1, True), w - 4)

        self.put(
            6, 2,
            "[ LAGOON CYBER // ESP32 PASSIVE SECURITY MONITOR ]",
            self.c(6, True), w - 4
        )

        # Indicadores da sessão.
        self.put(
            0, max(2, w - 24),
            f"{self.mode}  {time.strftime('%H:%M:%S')}",
            self.c(6, True)
        )

        elapsed = int(time.monotonic() - self.session_started)
        hh, rem = divmod(elapsed, 3600)
        mm, ss = divmod(rem, 60)

        real_aps = sum(
            1 for ap in self.aps.values()
            if ap.source not in ("DEMO", "SIM")
        )

        state = "ON" if self.auto_refresh_enabled else "OFF"

        self.put(
            10, 2,
            f"[v0.4] SESSION {hh:02}:{mm:02}:{ss:02} | "
            f"APS {len(self.aps)} | REAL {real_aps} | AUTO {state}",
            self.c(6, True), w - 4
        )

        # Um único rodapé.
        self.put(h - 1, 0, " " * (w - 1), self.c(5))
        self.put(
            h - 1, 2,
            "F4 WIFI | F5 SCAN | F6 STOP | F7 LIST | "
            "F9 OFF | F10 EXIT | F11 AUTO | F12 CSV",
            self.c(2), w - 4
        )

        try:
            self.stdscr.move(
                h - 2,
                min(2 + len('lagoon > ') + len(self.input_buffer), w - 2)
            )
            curses.curs_set(1)
        except curses.error:
            pass
        self.stdscr.refresh()

    def run(self):
        try:
            super().run()
        finally:
            self.export_snapshot()
            self.log("Session closed", "info")

module.MarauderConsole = LagoonV04


def main():
    module.main()


if __name__ == "__main__":
    main()
