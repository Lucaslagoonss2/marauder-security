import http.client
import io
import json
import threading
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from email.message import Message
from http.server import ThreadingHTTPServer
from unittest import mock

import serial_bridge_server as bridge


class FakeState:
    def __init__(self):
        self.connect_calls = []
        self.disconnect_calls = 0

    def snapshot(self):
        return {"connected": False, "port": None, "lines": [], "last_seq": 0}

    def connect(self, port):
        self.connect_calls.append(port)
        return True, "Connected receive-only."

    def disconnect(self):
        self.disconnect_calls += 1


class TestHandler(bridge.Handler):
    """Allow route tests to use an ephemeral port; production policy is tested directly."""

    def _post_error(self):
        return None


class CountingReader(io.BytesIO):
    def __init__(self, value):
        super().__init__(value)
        self.read_calls = []

    def read(self, size=-1):
        self.read_calls.append(size)
        return super().read(size)


class BridgeHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), TestHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def setUp(self):
        self.state = FakeState()
        self.old_state = bridge.STATE
        bridge.STATE = self.state
        self.host = f"127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        bridge.STATE = self.old_state

    def post(self, path, body=b"{}", content_type="application/json"):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port)
        headers = {"Host": self.host, "Content-Type": content_type,
                   "Content-Length": str(len(body))}
        conn.request("POST", path, body=body, headers=headers)
        response = conn.getresponse()
        result = response.status, json.loads(response.read())
        conn.close()
        return result

    def request(self, method, path, body=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port)
        conn.request(method, path, body=body, headers={"Host": self.host})
        response = conn.getresponse()
        result = response.status, response.read()
        conn.close()
        return result

    @staticmethod
    def production_validator(host, origin, content_type="application/json"):
        handler = object.__new__(bridge.Handler)
        headers = Message()
        if host is not None:
            headers["Host"] = host
        if origin is not None:
            headers["Origin"] = origin
        headers["Content-Type"] = content_type
        handler.headers = headers
        return handler._post_error()

    def test_production_allowlist_and_origin_validation(self):
        self.assertEqual(bridge.ALLOWED_HOSTS, {"127.0.0.1:8080", "localhost:8080"})
        for host, origin in (
            ("127.0.0.1:8080", None),
            ("127.0.0.1:8080", "null"),
            ("127.0.0.1:8080", "https://127.0.0.1:8080"),
            ("evil.test:8080", "http://evil.test:8080"),
            ("127.0.0.1:8081", "http://127.0.0.1:8081"),
            ("127.0.0.1:8080", "http://localhost:8080"),
        ):
            with self.subTest(host=host, origin=origin):
                self.assertIsNotNone(self.production_validator(host, origin))
        for host, origin in (
            ("127.0.0.1:8080", "http://127.0.0.1:8080"),
            ("localhost:8080", "http://localhost:8080"),
        ):
            with self.subTest(host=host, origin=origin):
                self.assertIsNone(self.production_validator(host, origin))
        self.assertIsNotNone(self.production_validator(
            "127.0.0.1:8080", "http://127.0.0.1:8080", "text/plain"))

    def test_rejects_oversize_body_without_reading(self):
        handler = object.__new__(bridge.Handler)
        headers = Message()
        headers["Content-Length"] = "2049"
        handler.headers = headers
        reader = CountingReader(b"x" * 100_000)
        handler.rfile = reader
        body, error = handler._body()
        self.assertIsNone(body)
        self.assertIsNotNone(error)
        self.assertEqual(reader.read_calls, [])
        self.assertEqual(reader.tell(), 0)

    def test_legitimate_connect_and_disconnect_routes(self):
        code, data = self.post("/api/serial/connect", b'{"port":"/dev/ttyUSB0"}')
        self.assertEqual(code, 200)
        self.assertTrue(data["ok"])
        self.assertEqual(self.state.connect_calls, ["/dev/ttyUSB0"])
        code, data = self.post("/api/serial/disconnect")
        self.assertEqual(code, 200)
        self.assertTrue(data["ok"])
        self.assertEqual(self.state.disconnect_calls, 1)

    def test_invalid_json_content_type_and_fields(self):
        self.assertEqual(self.post("/api/serial/connect", b"{")[0], 400)
        self.assertEqual(self.post("/api/serial/connect", b"\xff")[0], 400)
        self.assertEqual(self.post("/api/serial/connect", b"")[0], 400)
        self.assertEqual(self.post("/api/serial/connect", b'{"port":"/dev/ttyUSB0","extra":true}')[0], 400)
        self.assertEqual(self.post("/api/serial/disconnect", b'{"extra":true}')[0], 400)
        self.assertEqual(self.state.connect_calls, [])
        self.assertEqual(self.state.disconnect_calls, 0)

    def test_unknown_post_path_and_disallowed_methods(self):
        self.assertEqual(self.post("/api/serial/unknown")[0], 404)
        self.assertEqual(self.request("PUT", "/api/serial/connect")[0], 405)
        self.assertEqual(self.request("PATCH", "/api/serial/connect")[0], 405)
        self.assertEqual(self.request("DELETE", "/api/serial/connect")[0], 405)
        self.assertEqual(self.request("OPTIONS", "/api/serial/connect")[0], 501)
        self.assertEqual(self.state.connect_calls, [])
        self.assertEqual(self.state.disconnect_calls, 0)


class SerialStateTests(unittest.TestCase):
    def setUp(self):
        self.state = bridge.SerialState()

    def test_connect_and_disconnect_with_mock_serial(self):
        connection = mock.MagicMock()
        connection.is_open = True
        serial_module = mock.Mock()
        serial_module.Serial.return_value = connection
        with mock.patch.object(bridge, "serial", serial_module), \
             mock.patch.object(bridge.threading, "Thread") as thread_class:
            ok, message = self.state.connect("/dev/ttyUSB0")
            self.assertTrue(ok, message)
            serial_module.Serial.assert_called_once_with(
                port=None, baudrate=bridge.BAUD, timeout=0.15, write_timeout=0.15, exclusive=True)
            self.assertEqual(connection.port, "/dev/ttyUSB0")
            self.assertFalse(connection.dtr)
            self.assertFalse(connection.rts)
            connection.open.assert_called_once_with()
            self.assertTrue(self.state.snapshot()["connected"])
            self.assertEqual(self.state.snapshot()["port"], "/dev/ttyUSB0")
            thread_class.return_value.start.assert_called_once_with()

            self.state.disconnect()
            connection.close.assert_called_once_with()
            self.assertFalse(self.state.snapshot()["connected"])
            self.assertIsNone(self.state.snapshot()["port"])

        connection.write.assert_not_called()
        connection.writelines.assert_not_called()

    def test_connect_failure_is_reported_without_serial_writes(self):
        serial_module = mock.Mock()
        serial_module.Serial.side_effect = OSError("mock open failure")
        with mock.patch.object(bridge, "serial", serial_module):
            ok, message = self.state.connect("/dev/ttyUSB0")
        self.assertFalse(ok)
        self.assertIn("mock open failure", message)
        self.assertFalse(self.state.snapshot()["connected"])
        self.assertIn("mock open failure", self.state.snapshot()["error"])
        serial_module.Serial.assert_called_once()

    def test_invalid_port_is_rejected_before_serial_initialization(self):
        serial_module = mock.Mock()
        with mock.patch.object(bridge, "serial", serial_module):
            ok, message = self.state.connect("/dev/ttyUSB0;echo")
        self.assertFalse(ok)
        self.assertIn("Port rejected", message)
        serial_module.Serial.assert_not_called()

    def test_bridge_port_allowlist_tracks_host_platform(self):
        serial_module = mock.Mock()
        with mock.patch.object(bridge, "serial", serial_module), mock.patch.object(bridge.sys, "platform", "win32"), mock.patch.object(bridge.threading, "Thread"):
            ok, message = self.state.connect("COM7")
        self.assertTrue(ok, message)
        self.assertEqual(self.state.snapshot()["port"], "COM7")
        self.state.disconnect()
        serial_module.Serial.reset_mock()
        with mock.patch.object(bridge, "serial", serial_module), mock.patch.object(bridge.sys, "platform", "darwin"), mock.patch.object(bridge.threading, "Thread"):
            ok, message = self.state.connect("/dev/cu.usbserial-A12")
        self.assertTrue(ok, message)
        serial_module.Serial.assert_called_once()
        self.state.disconnect()


class RequestLimitTests(unittest.TestCase):
    def test_local_request_rate_is_capped(self):
        handler = object.__new__(bridge.Handler)
        handler.client_address = ("127.0.0.1", 12345)
        with bridge.Handler._rate_lock:
            bridge.Handler._request_times.pop("127.0.0.1", None)
        self.assertTrue(all(handler._rate_allowed() for _ in range(120)))
        self.assertFalse(handler._rate_allowed())


if __name__ == "__main__":
    unittest.main()
