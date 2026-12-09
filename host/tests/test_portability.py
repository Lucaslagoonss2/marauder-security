import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

HOST = Path(__file__).resolve().parents[1]
TUI = HOST / "tui"
sys.path.insert(0, str(HOST))
sys.path.insert(0, str(TUI))
import user_paths
import serial_ports
import platform_support
import marauder_tui_v04 as v04

class UserPathTests(unittest.TestCase):
    def test_home_and_xdg_state_data_overrides(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp) / "person-a"
            state = Path(temp) / "state-xdg"
            data = Path(temp) / "data-xdg"
            with mock.patch.dict(os.environ, {"HOME": str(home)}, clear=True):
                self.assertEqual(user_paths.log_dir(), home / ".local/state/marauder-security/logs")
                self.assertEqual(user_paths.evidence_dir(), home / ".local/share/marauder-security/evidence")
            with mock.patch.dict(os.environ, {"HOME": str(home), "XDG_STATE_HOME": str(state), "XDG_DATA_HOME": str(data)}, clear=True):
                self.assertEqual(user_paths.log_dir(), state / "marauder-security/logs")
                self.assertEqual(user_paths.evidence_dir(), data / "marauder-security/evidence")
            with mock.patch.dict(os.environ, {"MARAUDER_DATA_DIR": str(Path(temp)/"chosen")}, clear=True):
                self.assertEqual(user_paths.evidence_dir(), Path(temp)/"chosen/evidence")

    def test_platform_data_directories(self):
        with tempfile.TemporaryDirectory() as temp:
            local = Path(temp) / "LocalAppData"
            with mock.patch.object(user_paths.sys, "platform", "win32"), mock.patch.dict(os.environ, {"LOCALAPPDATA": str(local)}, clear=True):
                self.assertEqual(user_paths.data_dir(), local / "Marauder Security/Data")
                self.assertEqual(user_paths.log_dir(), local / "Marauder Security/State/logs")
            with mock.patch.object(user_paths.sys, "platform", "darwin"), mock.patch.dict(os.environ, {"HOME": temp}, clear=True):
                self.assertEqual(user_paths.data_dir(), Path(temp) / "Library/Application Support/marauder-security")
                self.assertEqual(user_paths.log_dir(), Path(temp) / "Library/Logs/marauder-security/logs")

    def test_log_creation_and_csv_export(self):
        with tempfile.TemporaryDirectory() as temp:
            with mock.patch.dict(os.environ, {"XDG_STATE_HOME": temp}, clear=True):
                logdir = user_paths.log_dir()
                app = object.__new__(v04.LagoonV04)
                app.log_dir = user_paths.log_dir()
                app.log_dir.mkdir(parents=True, exist_ok=True)
                app.log_path = app.log_dir / "session.log"
                app.csv_path = Path(temp) / "aps.csv"
                app.logs = []
                app.aps = {}
                v04.LagoonV04.log(app, "created")
                self.assertTrue(app.log_path.is_file())
                app.csv_path = Path(temp) / "aps.csv"
                app.export_snapshot()
                with app.csv_path.open(encoding="utf-8") as fh:
                    self.assertEqual(fh.readline().strip(), "SSID,BSSID,CHANNEL,RSSI,SOURCE,LAST_SEEN")

class SerialDiscoveryTests(unittest.TestCase):
    def test_cp2102_and_tty_devices_are_discovered(self):
        ports = [
            SimpleNamespace(device="/dev/ttyUSB0", description="CP2102", vid=0x10C4, pid=0xEA60),
            SimpleNamespace(device="/dev/ttyACM0", description="USB CDC", vid=0x303A, pid=0x1001),
            SimpleNamespace(device="/dev/pts/4", description="pty", vid=None, pid=None),
        ]
        with mock.patch.object(serial_ports, "list_ports", SimpleNamespace(comports=lambda: ports)):
            found = serial_ports.discover_ports()
            self.assertEqual([p.device for p in found], ["/dev/ttyACM0", "/dev/ttyUSB0"])
            self.assertIn((0x10C4, 0xEA60), [(p.vid,p.pid) for p in found])

    def test_manual_selection_and_multiple_device_prompt(self):
        ports = [SimpleNamespace(device="/dev/ttyUSB0", description="one", vid=None, pid=None), SimpleNamespace(device="/dev/ttyACM0", description="two", vid=None, pid=None)]
        with mock.patch.object(serial_ports, "discover_ports", return_value=ports):
            self.assertEqual(serial_ports.choose_port("/dev/custom"), "/dev/custom")
            self.assertEqual(serial_ports.choose_port(input_fn=lambda _: "2"), "/dev/ttyACM0")

    def test_no_devices_has_actionable_message(self):
        with mock.patch.object(serial_ports, "discover_ports", return_value=[]):
            with self.assertRaisesRegex(RuntimeError, "Nenhuma placa serial"):
                serial_ports.choose_port()

    def test_windows_and_macos_port_names_are_discovered(self):
        samples = [
            ("win32", ["COM3", "COM12"], ["COM3", "COM12"]),
            ("darwin", ["/dev/cu.usbserial-A12", "/dev/tty.usbserial-A12"], ["/dev/cu.usbserial-A12", "/dev/tty.usbserial-A12"]),
        ]
        for platform, names, expected in samples:
            with self.subTest(platform=platform):
                ports = [SimpleNamespace(device=name, description="USB serial", vid=0x10C4, pid=0xEA60) for name in names]
                with mock.patch.object(serial_ports.sys, "platform", platform), mock.patch.object(serial_ports, "list_ports", SimpleNamespace(comports=lambda: ports)):
                    self.assertEqual([p.device for p in serial_ports.discover_ports()], expected)

    def test_exclusive_open_option_is_posix_only(self):
        self.assertEqual(platform_support.serial_open_options("posix"), {"exclusive": True})
        self.assertEqual(platform_support.serial_open_options("nt"), {})

    def test_platform_specific_port_name_validation(self):
        self.assertTrue(platform_support.supported_port_name("COM12", "win32"))
        self.assertFalse(platform_support.supported_port_name("/dev/ttyUSB0", "win32"))
        self.assertTrue(platform_support.supported_port_name("/dev/cu.usbserial-123", "darwin"))
        self.assertTrue(platform_support.supported_port_name("/dev/ttyACM1", "linux"))
        self.assertFalse(platform_support.supported_port_name("/dev/pts/3", "linux"))

    def test_launcher_imports_when_started_from_other_directory(self):
        with tempfile.TemporaryDirectory() as other:
            result = subprocess.run([sys.executable, str(TUI/"marauder_tui_v05.py"), "--help"], cwd=other, text=True, capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("--port", result.stdout)

if __name__ == "__main__":
    unittest.main()
