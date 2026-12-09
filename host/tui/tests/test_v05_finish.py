import curses
import queue
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from marauder_tui_v05 import LagoonV05, csv_safe, display_user
from marauder_tui_v04 import LagoonV04


class Screen:
    def __init__(self, height=40, width=132):
        self.height, self.width = height, width
        self.writes = []

    def getmaxyx(self):
        return self.height, self.width

    def addnstr(self, y, x, text, n, *args):
        self.writes.append((y, x, str(text)[:n]))

    def noutrefresh(self):
        pass


def app_stub(mode="DEMO", connected=False):
    app = object.__new__(LagoonV05)
    app.mode = mode
    app.link = SimpleNamespace(conn=SimpleNamespace(is_open=connected)) if connected else None
    app.args = SimpleNamespace(port="/dev/ttySIM0")
    app.aps = {}
    app.audit_active = False
    app.auto_refresh_enabled = True
    app.last_auto_refresh = 0
    app.audit_jsonl_path = None
    app.audit_report_path = None
    app.audit_csv_path = None
    app.audit_aps = {}
    app._audit_finishing = False
    app.log = Mock()
    app.put = Mock()
    app.c = Mock(return_value=0)
    app.stdscr = Screen()
    app.send_safe = Mock()
    app.export_audit = Mock()
    app.open_live_audit = Mock()
    return app


class V05FinishTests(unittest.TestCase):
    def test_user_display_can_be_disabled_and_csv_cells_are_formula_safe(self):
        with patch.dict("os.environ", {"MARAUDER_SHOW_USER": "0"}):
            self.assertIsNone(display_user())
        self.assertEqual(csv_safe("=1+1"), "'=1+1")
        self.assertEqual(csv_safe("-42"), "-42")

    def test_demo_frame_marks_no_hardware_and_keeps_synthetic_aps(self):
        app = app_stub("DEMO")
        app.demo_data = LagoonV04.__mro__[1].demo_data.__get__(app, LagoonV05)
        app.demo_data()
        with patch.object(LagoonV04, "draw", return_value=None):
            app.draw()
        all_text = " ".join(call.args[2] for call in app.put.call_args_list if len(call.args) > 2)
        self.assertIn("SESSION: DEMO", all_text)
        self.assertIn("DEVICE: DISCONNECTED", all_text)
        self.assertEqual(len(app.aps), 4)
        self.assertTrue(all(ap.source == "DEMO" for ap in app.aps.values()))

    def test_live_without_connection_is_disconnected(self):
        app = app_stub("LIVE", connected=False)
        app.link = None
        with patch.object(LagoonV04, "draw", return_value=None):
            app.draw()
        status = next(call.args[2] for call in app.put.call_args_list if "SESSION: LIVE" in call.args[2])
        self.assertIn("DEVICE: DISCONNECTED", status)

    def test_live_simulated_connection_is_connected(self):
        app = app_stub("LIVE", connected=True)
        with patch.object(LagoonV04, "draw", return_value=None):
            app.draw()
        status = next(call.args[2] for call in app.put.call_args_list if "SESSION: LIVE" in call.args[2])
        self.assertIn("DEVICE: CONNECTED", status)

    def test_v05_identity_and_shortcuts_keep_the_approved_panel_layout(self):
        app = app_stub("LIVE")
        app.handle_key(curses.KEY_F11)
        self.assertFalse(app.auto_refresh_enabled)
        app.handle_key(curses.KEY_F12)
        app.export_audit.assert_called_once()
        with patch.object(LagoonV04, "draw", return_value=None):
            app.draw()
        footer_writes = [w for w in app.stdscr.writes if w[0] == app.stdscr.height - 1]
        self.assertEqual(len(footer_writes), 1)
        self.assertIn("V05", footer_writes[0][2])
        self.assertIn("F8 LIVE AUDIT", footer_writes[0][2])
        self.assertIn("F11 AUTO REFRESH", footer_writes[0][2])
        self.assertIn("F12 EXPORT CSV", footer_writes[0][2])
        # Session and panel content remain the known-good V04 composition.
        self.assertFalse(any(call.args[0] in (10, 24, 25, 26, 27) for call in app.put.call_args_list))

    def test_f8_opens_current_session_viewer_without_sniffbeacon(self):
        app = app_stub("LIVE")
        app.open_live_audit = Mock()
        app.handle_key(curses.KEY_F8)
        app.open_live_audit.assert_called_once_with()
        app.send_safe.assert_not_called()

    def test_viewer_launch_uses_session_log_and_is_detached(self):
        app = app_stub("LIVE")
        app.log_path = Path("/tmp/session-correct.log")
        app.audit_window = None
        viewer = Path(__file__).resolve().parents[2] / "live_audit" / "marauder_live_audit.py"
        with patch("marauder_tui_v04.shutil.which", return_value="/usr/bin/kitty"), patch("marauder_tui_v04.subprocess.Popen") as popen:
            app.open_live_audit = LagoonV04.open_live_audit.__get__(app, LagoonV05)
            app.open_live_audit()
        argv = popen.call_args.args[0]
        self.assertEqual(argv[-1], str(app.log_path))
        self.assertEqual(argv[-2], str(viewer))
        self.assertTrue(popen.call_args.kwargs["start_new_session"])
        self.assertIs(app.audit_window, popen.return_value)

    def test_closing_viewer_does_not_stop_main_tui(self):
        app = app_stub("LIVE")
        app.running = True
        app.events = queue.Queue()
        process = Mock()
        process.poll.return_value = 0
        app.audit_window = process
        with patch.object(LagoonV04, "process_events", return_value=None):
            app.process_events()
        self.assertTrue(app.running)


if __name__ == "__main__":
    unittest.main()
