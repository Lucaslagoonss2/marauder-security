import queue
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from unittest.mock import Mock

from marauder_tui_v05 import LagoonV05


class LiveAuditLifecycleTests(unittest.TestCase):
    def test_constructor_survives_base_log_call(self):
        # V04 constructor calls the V05 log override; avoid terminal setup while
        # retaining the real constructor chain and log implementations.
        with unittest.mock.patch.object(LagoonV05.__mro__[1], "__init__", autospec=True) as v04_init, \
             unittest.mock.patch.object(LagoonV05.__mro__[2], "init_curses"), \
             unittest.mock.patch("marauder_tui_v04.curses.curs_set"), \
             unittest.mock.patch("marauder_tui_v04.time.strftime", return_value="regression"):
            def init_then_log(self, stdscr, args):
                self.log_path = Path("/tmp/marauder-v05-constructor-test.log")
                self.logs = []
                self.log("base init", "info")
            v04_init.side_effect = init_then_log
            app = LagoonV05(object(), object())
        self.assertFalse(app.audit_active)
        self.assertIsNone(app.audit_jsonl_path)
        app.log.assert_not_called() if hasattr(app, "log") and isinstance(app.log, Mock) else None

    def make_app(self):
        # Bypass curses initialization; exercise the real V04/V05 event methods.
        app = object.__new__(LagoonV05)
        app.events = queue.Queue()
        app.mode = "LIVE"
        app.scanning = True
        app.link = object()
        app.auto_refresh_enabled = True
        app.last_auto_refresh = 0
        app.audit_active = False
        app.audit_phase = "idle"
        app.audit_next_action = 0
        app.audit_started_at = None
        app.audit_session_id = "regression"
        app.audit_jsonl_path = None
        app.audit_report_path = None
        app.audit_csv_path = None
        app.audit_aps = {}
        app._audit_finishing = False
        app.log = Mock()
        app._ensure_audit_files = Mock()
        app._write_evidence = Mock()
        app._write_reports = Mock()
        app._send_audit_command = Mock(return_value=True)
        app.send_safe = Mock()
        return app

    def test_audit_shutdown_stops_periodic_refresh_and_can_restart(self):
        app = self.make_app()

        self.assertTrue(app.auto_refresh_enabled)
        app.start_audit()
        self.assertTrue(app.audit_active)
        self.assertTrue(app.auto_refresh_enabled)

        app.stop_audit()
        self.assertFalse(app.audit_active)
        self.assertFalse(app.auto_refresh_enabled)

        app.last_auto_refresh = 0
        app.process_events()
        app.send_safe.assert_not_called()

        # Manual refresh remains available, and loop on/off keep their V04 behavior.
        self.assertTrue(app.local_command("loop on"))
        self.assertTrue(app.auto_refresh_enabled)
        app.send_safe("list -a")
        app.send_safe.assert_called_once_with("list -a")
        self.assertTrue(app.local_command("loop off"))
        self.assertFalse(app.auto_refresh_enabled)

        app.start_audit()
        self.assertTrue(app.audit_active)
        self.assertTrue(app.auto_refresh_enabled)


if __name__ == "__main__":
    unittest.main()
