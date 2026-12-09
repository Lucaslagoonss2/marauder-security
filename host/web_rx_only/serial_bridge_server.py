#!/usr/bin/env python3
"""Local MARAUDER web server with a strictly receive-only ESP32 serial bridge."""
from __future__ import annotations

import json
import re
import sys
import threading
import time
from collections import deque
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

try:
    import serial
    from serial import SerialException
except ImportError:
    serial = None
    SerialException = Exception

ROOT = Path(__file__).resolve().parent
HOST_DIR = ROOT.parent
if str(HOST_DIR) not in sys.path:
    sys.path.insert(0, str(HOST_DIR))
from user_paths import log_dir
from platform_support import serial_open_options, supported_port_name
HOST = "127.0.0.1"
PORT = 8080
ALLOWED_HOSTS = {"127.0.0.1:8080", "localhost:8080"}
BAUD = 115200

class SerialState:
    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.connect_lock = threading.Lock()
        self.connection = None
        self.reader: threading.Thread | None = None
        self.stop = threading.Event()
        self.port: str | None = None
        self.error: str | None = None
        self.lines: list[dict] = []
        self.seq = 0
        self.connected_at: float | None = None

    def snapshot(self) -> dict:
        with self.lock:
            return {
                "connected": bool(self.connection and self.connection.is_open),
                "port": self.port,
                "baud": BAUD,
                "error": self.error,
                "connected_at": self.connected_at,
                "lines": list(self.lines[-250:]),
                "last_seq": self.seq,
            }

    def add_line(self, text: str) -> None:
        with self.lock:
            self.seq += 1
            self.lines.append({"seq": self.seq, "time": time.strftime("%H:%M:%S"), "text": text})
            if len(self.lines) > 500:
                self.lines = self.lines[-500:]

    def disconnect(self) -> None:
        self.stop.set()
        with self.lock:
            conn = self.connection
            self.connection = None
            self.port = None
            self.connected_at = None
        if conn:
            try:
                conn.close()
            except Exception:
                pass

    def connect(self, port: str) -> tuple[bool, str]:
        # Serialize attempts so concurrent HTTP clients cannot open two handles.
        with self.connect_lock:
            return self._connect_unlocked(port)

    def _connect_unlocked(self, port: str) -> tuple[bool, str]:
        if serial is None:
            return False, "PySerial is not installed. Run ./install.sh from the release directory."
        if not supported_port_name(port):
            return False, "Port rejected: name is not recognized for this OS. Select a port reported by PySerial."
        self.disconnect()
        try:
            # Configure line states before open to reduce unwanted reset pulses.
            conn = serial.Serial(port=None, baudrate=BAUD, timeout=0.15, write_timeout=0.15, **serial_open_options())
            conn.port = port
            try:
                conn.dtr = False
                conn.rts = False
            except Exception:
                pass
            conn.open()
        except Exception as exc:
            message = f"Could not open {port}: {exc}"
            with self.lock:
                self.error = message
            return False, message

        with self.lock:
            self.connection = conn
            self.port = port
            self.error = None
            self.connected_at = time.time()
            self.lines = []
            self.seq = 0
        self.stop.clear()
        self.add_line(f"[BRIDGE] RECEIVE-ONLY link open on {port} @ {BAUD} baud")
        self.add_line("[BRIDGE] Serial writes are disabled; no commands will be sent to the ESP32")
        self.reader = threading.Thread(target=self._read_loop, daemon=True, name="marauder-serial-rx")
        self.reader.start()
        return True, f"Connected receive-only to {port}. No serial writes are available."

    def _read_loop(self) -> None:
        while not self.stop.is_set():
            with self.lock:
                conn = self.connection
            if conn is None or not conn.is_open:
                break
            try:
                # Bound each read even if a device sends a line without a terminator.
                raw = conn.readline(4096)
                if raw:
                    line = raw.decode("utf-8", errors="replace").rstrip("\r\n\x00")
                    if line:
                        self.add_line(line)
            except Exception as exc:
                with self.lock:
                    self.error = f"Serial read error: {exc}"
                self.add_line(f"[BRIDGE ERROR] {exc}")
                break
        # Keep the connection open until the user explicitly disconnects,
        # allowing the UI to display a read error and the user to inspect it.

STATE = SerialState()

class Handler(SimpleHTTPRequestHandler):
    _rate_lock = threading.Lock()
    _request_times: dict[str, deque[float]] = {}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, fmt, *args):
        message = f"[{self.log_date_time_string()}] {fmt % args}"
        print(message)
        try:
            destination = log_dir()
            destination.mkdir(parents=True, exist_ok=True)
            with (destination / "web_rx_only.log").open("a", encoding="utf-8") as stream:
                stream.write(message + "\n")
        except OSError:
            pass

    def _json(self, status: int, payload: dict) -> None:
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _rate_allowed(self) -> bool:
        now = time.monotonic()
        peer = self.client_address[0]
        with self._rate_lock:
            samples = self._request_times.setdefault(peer, deque())
            while samples and now - samples[0] >= 60:
                samples.popleft()
            if len(samples) >= 120:
                return False
            samples.append(now)
            return True

    def _post_error(self) -> str | None:
        if self.headers.get("Host", "").lower() not in ALLOWED_HOSTS:
            return "Host not allowed."
        origin = self.headers.get("Origin")
        if not origin:
            return "Origin required."
        parsed = urlparse(origin)
        if parsed.scheme != "http" or parsed.netloc.lower() not in ALLOWED_HOSTS or parsed.path or parsed.params or parsed.query or parsed.fragment:
            return "Origin not allowed."
        if parsed.netloc.lower() != self.headers.get("Host", "").lower():
            return "Origin does not match Host."
        content_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
        if content_type != "application/json":
            return "Content-Type must be application/json."
        return None

    def _body(self) -> tuple[dict | None, str | None]:
        try:
            raw_length = self.headers.get("Content-Length")
            if raw_length is None or not raw_length.isdecimal():
                raise ValueError("Invalid Content-Length")
            length = int(raw_length)
            if length <= 0 or length > 2048:
                raise ValueError("Request body size is invalid")
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict):
                raise ValueError("JSON body must be an object")
            return body, None
        except (ValueError, UnicodeError, OSError):
            return None, "Invalid or empty JSON body."

    def do_GET(self):
        if not self._rate_allowed():
            self._json(429, {"ok": False, "message": "Request limit exceeded."})
            return
        path = urlparse(self.path).path
        if path == "/api/serial/status":
            self._json(200, STATE.snapshot())
            return
        super().do_GET()

    def do_POST(self):
        if not self._rate_allowed():
            self._json(429, {"ok": False, "message": "Request limit exceeded."})
            return
        path = urlparse(self.path).path
        if path not in ("/api/serial/connect", "/api/serial/disconnect"):
            self._json(404, {"ok": False, "message": "Endpoint not found."})
            return
        error = self._post_error()
        if error:
            self._json(403, {"ok": False, "message": error})
            return
        body, error = self._body()
        if error:
            self._json(400, {"ok": False, "message": error})
            return
        if path == "/api/serial/connect":
            if set(body) != {"port"} or not isinstance(body["port"], str):
                self._json(400, {"ok": False, "message": "Expected exactly one string field: port."})
                return
            port = body["port"]
            ok, message = STATE.connect(port)
            self._json(200 if ok else 400, {"ok": ok, "message": message, **STATE.snapshot()})
            return
        if path == "/api/serial/disconnect":
            if body:
                self._json(400, {"ok": False, "message": "Disconnect does not accept fields."})
                return
            STATE.disconnect()
            self._json(200, {"ok": True, "message": "Serial link closed.", **STATE.snapshot()})
            return

    def do_PUT(self):
        self._json(405, {"ok": False, "message": "Serial writes are disabled."})

    def do_PATCH(self):
        self._json(405, {"ok": False, "message": "Serial writes are disabled."})

    def do_DELETE(self):
        self._json(405, {"ok": False, "message": "Unsupported."})

if __name__ == "__main__":
    if serial is None:
        raise SystemExit("PySerial missing. Execute ./install.sh from the release directory.")
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"MARAUDER v0.1.7 listening at http://{HOST}:{PORT}")
    print("Serial bridge: RECEIVE-ONLY. No write() calls or radio commands exist.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        STATE.disconnect()
        server.server_close()
