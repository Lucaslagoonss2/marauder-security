#!/usr/bin/env python3
"""MARAUDER SECURITY TUI V05 - passive live audit layer.

Keeps the existing v0.4 UI and firmware command allowlist. Adds a LIVE AUDIT
viewer on F8, capture controls, CSV export, and JSONL/JSON/CSV evidence.
"""
from __future__ import annotations

import csv
from curses_compat import curses
import getpass
import importlib
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

APP_DIR = Path(__file__).resolve().parent
HOST_DIR = APP_DIR.parent
if str(HOST_DIR) not in sys.path:
    sys.path.insert(0, str(HOST_DIR))
from user_paths import log_dir, evidence_dir
from security_analysis import analyze_access_points
LOG_DIR = log_dir()
EVIDENCE_DIR = evidence_dir() / "audit_live"

MAC_RE = re.compile(r"\b(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}\b")
LIST_RE = re.compile(
    r"\[(?P<idx>\d+)\]\[CH:(?P<ch>\d+)\]\s+(?P<name>.+?)\s+(?P<rssi>-?\d+)\s*$"
)


def display_user() -> str | None:
    """Return a display-only user label; never include it in evidence."""
    if os.environ.get("MARAUDER_SHOW_USER", "1").strip().lower() in {"0", "false", "no", "off"}:
        return None
    try:
        name = getpass.getuser().strip()
    except Exception:
        name = ""
    return name or "unknown"


def stamp() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def safe_filename_stamp() -> str:
    return datetime.now().astimezone().strftime("%Y%m%d_%H%M%S")


def as_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def csv_safe(value: Any) -> Any:
    """Prefix spreadsheet formula-like text before writing CSV cells."""
    if not isinstance(value, str):
        return value
    stripped = value.lstrip()
    if stripped.startswith(("=", "+", "-", "@", "\t", "\r")) and not re.fullmatch(r"-?\d+(?:\.\d+)?", stripped):
        return "'" + value
    return value


class LagoonV05(getattr(importlib.import_module("marauder_tui_v04"), "LagoonV04")):
    """Thin subclass around the known-good v0.4 application."""

    def __init__(self, *args: Any, **kwargs: Any):
        # V04 calls self.log() during its constructor, so initialize every field
        # used by the V05 logging override before entering the base constructor.
        self.audit_active = False
        self.audit_phase = "idle"
        self.audit_next_action = 0.0
        self.audit_started_at: str | None = None
        self.audit_session_id = safe_filename_stamp()
        self.audit_jsonl_path: Path | None = None
        self.audit_report_path: Path | None = None
        self.audit_csv_path: Path | None = None
        self.audit_aps: dict[str, dict[str, Any]] = {}
        self._audit_finishing = False
        self.ui_version = "V05"
        super().__init__(*args, **kwargs)

    # ---------- event/evidence handling ----------
    def _ensure_audit_files(self) -> None:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
        self.audit_jsonl_path = LOG_DIR / f"marauder_audit_{self.audit_session_id}.jsonl"
        self.audit_report_path = EVIDENCE_DIR / f"audit_report_{self.audit_session_id}.json"
        self.audit_csv_path = EVIDENCE_DIR / f"audit_aps_{self.audit_session_id}.csv"

    def _write_evidence(self, event_type: str, **data: Any) -> None:
        if self.audit_jsonl_path is None:
            return
        record = {"timestamp": stamp(), "type": event_type, **data}
        try:
            with self.audit_jsonl_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
        except OSError:
            pass

    def log(self, *args: Any, **kwargs: Any):  # preserve v0.4 log behaviour
        result = super().log(*args, **kwargs)
        message = as_text(args[0]) if args else as_text(kwargs.get("message", ""))
        level = as_text(args[1]) if len(args) > 1 else as_text(kwargs.get("level", "info"))
        if self.audit_active or self.audit_jsonl_path is not None:
            self._write_evidence("console_event", level=level or "info", message=message)
        return result

    def handle_line(self, line: str, *args: Any, **kwargs: Any):
        result = super().handle_line(line, *args, **kwargs)
        if self.audit_active or self.audit_jsonl_path is not None:
            self._parse_ap_line(as_text(line))
        return result

    def _parse_ap_line(self, line: str) -> None:
        match = LIST_RE.search(line)
        if not match:
            return
        name = match.group("name").strip()
        rssi = int(match.group("rssi"))
        channel = int(match.group("ch"))
        mac_match = MAC_RE.search(name)
        bssid = mac_match.group(0).lower() if mac_match else ""
        ssid = name
        if bssid:
            ssid = name.replace(mac_match.group(0), "").strip(" -:") or "<SSID oculto/não informado>"
        key = bssid or f"{ssid.lower()}|ch{channel}"
        row = {
            "ssid": ssid,
            "bssid": bssid,
            "channel": channel,
            "rssi_dbm": rssi,
            "last_seen": stamp(),
            "source": "ESP32 list -a",
        }
        self.audit_aps[key] = row
        self._write_evidence("access_point_observed", **row)

    # ---------- safe command dispatch ----------
    def _send_audit_command(self, command: str) -> bool:
        try:
            sender = getattr(self, "send_safe", None)
            if not callable(sender):
                self.log("AUDIT: função send_safe não encontrada; confira a conexão serial.", "error")
                return False
            result = sender(command)
            return result is not False
        except Exception as exc:
            try:
                self.log(f"AUDIT: falha ao enviar {command}: {exc}", "error")
            except Exception:
                pass
            return False

    def start_audit(self) -> None:
        if self.audit_active:
            self.log("AUDIT LIVE já está em execução. Use F6 para encerrar.", "warn")
            return
        self.audit_session_id = safe_filename_stamp()
        self.audit_aps = {}
        self.audit_started_at = stamp()
        self.audit_active = True
        self.audit_phase = "enabling_wifi"
        self.audit_next_action = time.monotonic() + 1.0
        self._audit_finishing = False
        self._ensure_audit_files()
        self._write_evidence("audit_started", mode="passive_wifi_scan", firmware_commands=["radio wifi on", "scanall", "list -a", "stopscan"])
        self.log("[AUDIT LIVE] Sessão iniciada — modo passivo; nenhuma transmissão de ataque.", "good")
        self.log("[AUDIT LIVE] Ativando o rádio Wi-Fi do ESP32...", "info")
        # v0.4 already refreshes `list -a` periodically while auto_refresh is enabled.
        try:
            parent_local = getattr(super(), "local_command", None)
            if callable(parent_local):
                parent_local("loop on")
        except Exception:
            pass
        self._send_audit_command("radio wifi on")

    def stop_audit(self, send_stop: bool = True) -> None:
        if self._audit_finishing:
            return
        self._audit_finishing = True
        was_active = self.audit_active
        self.audit_active = False
        self.audit_phase = "stopped"
        # V04's periodic refresh checks this flag. Disable it before the
        # remaining shutdown work so no later event loop can request a refresh.
        self.auto_refresh_enabled = False
        self.last_auto_refresh = time.monotonic()
        if send_stop and was_active:
            self._send_audit_command("stopscan")
        self.log("[AUDIT LIVE] Captura encerrada. Consolidando evidências...", "good")
        self._write_evidence("audit_stopped", access_points=len(self.audit_aps))
        self._write_reports()
        self.log(f"[AUDIT LIVE] APs observados: {len(self.audit_aps)}", "info")
        if self.audit_report_path:
            self.log(f"[AUDIT LIVE] Relatório: {self.audit_report_path}", "good")
        self._audit_finishing = False

    def _write_reports(self) -> None:
        rows = sorted(self.audit_aps.values(), key=lambda item: (item["channel"], item["ssid"].lower()))
        channel_counts: dict[str, int] = {}
        for row in rows:
            ch = str(row["channel"])
            channel_counts[ch] = channel_counts.get(ch, 0) + 1

        rssi_values = [row["rssi_dbm"] for row in rows if isinstance(row.get("rssi_dbm"), int)]
        ssid_counts: dict[str, int] = {}
        for row in rows:
            name = row.get("ssid") or "<SSID oculto/não informado>"
            ssid_counts[name] = ssid_counts.get(name, 0) + 1
        repeated_ssids = [
            {
                "ssid": name,
                "observations": count,
                "distinct_bssids": len({row.get("bssid") for row in rows if (row.get("ssid") or "<SSID oculto/não informado>") == name and row.get("bssid")}),
            }
            for name, count in sorted(ssid_counts.items()) if count > 1
        ]

        report = {
            "product": "MARAUDER SECURITY",
            "module": "AUDIT LIVE v0.5",
            "mode": "passive_only",
            "started_at": self.audit_started_at,
            "finished_at": stamp(),
            "access_point_records": len(rows),
            "channel_distribution": channel_counts,
            "rssi_dbm": {
                "min": min(rssi_values) if rssi_values else None,
                "max": max(rssi_values) if rssi_values else None,
                "average": round(sum(rssi_values) / len(rssi_values), 1) if rssi_values else None,
            },
            "repeated_ssid_labels_in_snapshot": repeated_ssids,
            "security_analysis": analyze_access_points(rows),
            "notes": [
                "Registros provenientes da listagem recebida do ESP32.",
                "SSID repetido não prova ponto de acesso malicioso; pode representar múltiplos APs legítimos.",
                "Múltiplos BSSIDs para um SSID também podem ser parte normal de uma rede distribuída.",
                "Múltiplos BSSIDs para um SSID também podem ser parte normal de uma rede distribuída.",
                "RSSI varia com distância, obstáculos e antena; não é indicador isolado de risco.",
                "A captura é passiva e não tenta autenticação, desautenticação ou coleta de credenciais.",
            ],
            "access_points": rows,
            "evidence_jsonl": str(self.audit_jsonl_path) if self.audit_jsonl_path else None,
        }
        if self.audit_report_path:
            self.audit_report_path.parent.mkdir(parents=True, exist_ok=True)
            self.audit_report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        if self.audit_csv_path:
            self.audit_csv_path.parent.mkdir(parents=True, exist_ok=True)
            with self.audit_csv_path.open("w", newline="", encoding="utf-8") as fh:
                writer = csv.DictWriter(fh, fieldnames=["ssid", "bssid", "channel", "rssi_dbm", "last_seen", "source"])
                writer.writeheader()
                writer.writerows([{key: csv_safe(value) for key, value in row.items()} for row in rows])
        self._write_evidence("report_written", json_report=str(self.audit_report_path), csv_report=str(self.audit_csv_path), ap_count=len(rows))

    def export_audit(self) -> None:
        # Preserve the existing v0.4 CSV export as an additional snapshot.
        exporter = getattr(self, "export_snapshot", None)
        if callable(exporter):
            try:
                exporter()
            except Exception as exc:
                self.log(f"Exportação CSV da v0.4 não disponível: {exc}", "warn")
        if self.audit_active:
            self._write_reports()
            self.log("[AUDIT LIVE] Snapshot atualizado; a captura continua ativa.", "good")
        else:
            if self.audit_jsonl_path is None:
                self._ensure_audit_files()
            self._write_reports()
            self.log("[AUDIT LIVE] Exportação concluída.", "good")

    # ---------- keyboard / periodic processing ----------
    def draw(self, *args: Any, **kwargs: Any):
        result = super().draw(*args, **kwargs)
        # Keep the approved V04 composition and its two-line shortcut footer.
        # V05 only updates the labels whose actions changed.
        try:
            win = getattr(self, "stdscr", None)
            if win is not None:
                height, width = win.getmaxyx()
                # Preserve V05's no-hardware signal while keeping the original
                # status-row placement, wording, and color treatment.
                demo = self.mode == "DEMO"
                connected = bool(
                    self.mode == "LIVE" and self.link and self.link.conn
                    and self.link.conn.is_open
                )
                device = "CONNECTED" if connected else "DISCONNECTED"
                port = self.args.port if self.mode == "LIVE" else "LOCAL DEMO"
                self.put(
                    7, 2,
                    f"[+] SESSION: {self.mode:<4}  DEVICE: {device:<12}  PORT: {port}",
                    self.c(3 if demo or not connected else 6, True), width - 4
                )
                user = display_user()
                if user:
                    user_label = f"USER: {user[:24]}"
                    win.addnstr(10, max(2, width - len(user_label) - 3), user_label, len(user_label))
                if height > 1:
                    first = "F1 HELP  F2 STATUS  F3 RADIO  F4 WIFI ON  F5 SCAN  F6 STOP"
                    second = "V05  F8 LIVE AUDIT  F9 ALL OFF  F10 EXIT  F11 AUTO REFRESH  F12 EXPORT CSV"
                    win.addnstr(max(0, height - 2), 0, first, max(0, width - 1))
                    win.addnstr(height - 1, 0, second, max(0, width - 1))
                win.noutrefresh()
                curses.doupdate()
        except Exception:
            pass
        return result

    def show_help(self, *args: Any, **kwargs: Any):
        self.log("LIVE: help | status | radio status | radio wifi on/off | radio all off | scanall | stopscan | list -a", "help")
        self.log("LOCAL: clear | show ap | beacon lab (DEMO only) | audit start | audit stop | audit export | quit", "help")
        self.log("F1 HELP · F2 STATUS · F3 RADIO · F4 WIFI ON · F5 SCAN · F6 STOP · F7 LIST · F8 LIVE AUDIT · F9 ALL OFF · F10 EXIT · F11 AUTO REFRESH · F12 EXPORT CSV", "help")

    def open_live_audit(self):
        # V04 launches the viewer with this instance's exact session log path.
        return super().open_live_audit()

    def handle_key(self, key: int, *args: Any, **kwargs: Any):
        if key == curses.KEY_F8:
            self.open_live_audit()
            return
        if key == curses.KEY_F6:
            if self.audit_active:
                self.stop_audit(send_stop=True)
                return
        if key == curses.KEY_F12:
            self.export_audit()
            return
        return super().handle_key(key, *args, **kwargs)

    def local_command(self, command: str, *args: Any, **kwargs: Any):
        normalized = as_text(command).lower()
        if normalized in {"audit", "audit start", "audit live", "audit start live"}:
            self.start_audit()
            return
        if normalized in {"audit stop", "audit end"}:
            self.stop_audit(send_stop=True)
            return
        if normalized in {"audit export", "audit report"}:
            self.export_audit()
            return
        parent = getattr(super(), "local_command", None)
        if callable(parent):
            return parent(command, *args, **kwargs)
        self.log("Comando local não reconhecido. Use: audit start | audit stop | audit export", "warn")

    def process_events(self, *args: Any, **kwargs: Any):
        result = super().process_events(*args, **kwargs)
        if self.audit_active and self.audit_phase == "enabling_wifi" and time.monotonic() >= self.audit_next_action:
            self.log("[AUDIT LIVE] Iniciando varredura passiva de redes Wi-Fi...", "info")
            sent = self._send_audit_command("scanall")
            if sent:
                self.audit_phase = "scanning"
                self.audit_next_action = time.monotonic()
                self._write_evidence("passive_scan_command_sent", command="scanall")
                self.log("[AUDIT LIVE] Varredura em andamento. F6 encerra; F12 salva snapshot.", "good")
            else:
                self.log("[AUDIT LIVE] Não consegui iniciar scanall. Verifique a serial e tente novamente.", "error")
                self.stop_audit(send_stop=False)
        return result


def _launch() -> None:
    # Import after adding this directory so v0.4 can find its v0.4_base module.
    sys.path.insert(0, str(APP_DIR))
    core = importlib.import_module("marauder_tui_v04")
    # Make existing launch functions instantiate our subclass when they use a
    # global class name. v0.4 remains unchanged on disk.
    for name, value in list(vars(core).items()):
        if isinstance(value, type) and value.__name__ == "LagoonV04":
            setattr(core, name, LagoonV05)
    for name in ("LagoonV04", "MarauderConsole", "App"):
        if hasattr(core, name):
            setattr(core, name, LagoonV05)

    # The v0.4 launcher calls its dynamically loaded base module's main().
    # Point that launch path at the V05 subclass after safely importing v0.4.
    base_module = getattr(core, "module", None)
    if base_module is not None and hasattr(base_module, "MarauderConsole"):
        base_module.MarauderConsole = LagoonV05

    launcher = getattr(core, "main", None)
    if callable(launcher):
        launcher()
        return

    # Common curses entrypoint fallback, accommodating either constructor
    # signature (no args or stdscr) and either run signature (no args or stdscr).
    import inspect

    def run_screen(stdscr):
        init_sig = inspect.signature(LagoonV05.__init__)
        init_params = [p for p in init_sig.parameters.values() if p.name != "self" and p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD) and p.default is p.empty]
        app = LagoonV05(stdscr) if init_params else LagoonV05()
        run_method = getattr(app, "run", None)
        if not callable(run_method):
            raise RuntimeError("Não encontrei o método run() da interface v0.4.")
        run_sig = inspect.signature(run_method)
        required = [p for p in run_sig.parameters.values() if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD) and p.default is p.empty]
        return run_method(stdscr) if required else run_method()

    from curses_compat import run as run_curses
    run_curses(run_screen)


if __name__ == "__main__":
    _launch()
