# MARAUDER SECURITY

Linux tools for passive ESP32 observation, defensive inventory analysis, and offline synthetic demonstrations. The release contains the V05 TUI, LIVE AUDIT viewer, a receive-only web serial dashboard, and LAB MODE. Installation does not install or flash firmware.

> **Release state:** release candidate under validation. V05 still needs physical validation; see the [hardware checklist](docs/HARDWARE-CHECKLIST.md) and [audit status](docs/AUDIT-STATUS.md).

## Install

Requires Linux, Python 3.10+, `venv`, `pip`, and a curses-capable terminal. Project installation needs no sudo and does not change USB permissions.

```sh
git clone <REPOSITORY_URL>
cd MARAUDER-SECURITY
./install.sh
./run.sh --demo
```

Run `./run.sh` for LIVE TUI mode. PySerial discovers `/dev/ttyUSB*` and `/dev/ttyACM*`, identifies CP2102 by VID/PID where available, and prompts when multiple boards are present. Select a port explicitly with `./run.sh --port /dev/ttyUSB0 --baud 115200`. Close other serial monitors. If device access is denied, follow your distribution's USB permission guidance; the installer does not use sudo or modify groups.

## Application areas

- **PASSIVE SCAN:** discover and refresh SSID, BSSID, channel, and RSSI; passively observe and export inventory CSV.
- **SECURITY ANALYSIS:** snapshot statistics and indicators such as repeated SSIDs/multiple BSSIDs. These are investigation cues, not proof of vulnerability.
- **LAB MODE:** offline scenarios for inventory changes, one SSID on several BSSIDs, and synthetic management-event volume. Run `./run.sh --lab --list` or `./run.sh --lab --scenario management-events`. Every record is marked `DEMO/SYNTHETIC`; this module has no serial/radio access, transmission, credential capture, or brute force.

The inspected firmware reports radio state, AP inventory, and available beacon/list observations. It does not expose management-frame counters or enough metadata to claim real-network deauthentication/flood detection. Those events are demonstrated only as synthetic LAB MODE data.

## V05 TUI and LIVE AUDIT

Shortcuts: F1 help, F2 status, F3 radio, F4 Wi-Fi on, F5 scan, F6 stop, F7 list, F8 LIVE AUDIT, F9 all off, F10 exit, F11 auto refresh, and F12 CSV export. LIVE accepts only fixed passive/status allowlisted commands. The fixed brand is `[ LAGOON CYBER // ESP32 PASSIVE SECURITY MONITOR ]`.

The TUI displays `USER: name` discreetly by default. Set `MARAUDER_SHOW_USER=0` to hide it; the username is not written to logs or evidence. Logs use `$XDG_STATE_HOME/marauder-security/logs` (default `~/.local/state/marauder-security/logs`). CSV and evidence use `$MARAUDER_DATA_DIR` or `$XDG_DATA_HOME/marauder-security` (default `~/.local/share/marauder-security`).

## Web dashboard (RX-only)

Run `./run.sh --web` and open `http://127.0.0.1:8080`. The dashboard receives serial data and has no serial-write or transmit command. Keep the server bound to loopback. Its browser demo is separate from the serial connection.

## Tests

After installation, run from `release-staging/`:

```sh
./.venv/bin/python -m unittest discover -s host/tests -v
./.venv/bin/python -m unittest discover -s host/tui/tests -v
./.venv/bin/python -m unittest discover -s host/web_rx_only/tests -v
```

HTTP tests open a loopback socket, which some sandboxes prohibit. See `docs/AUDIT-STATUS.md` for actual results. Software-only tests do not replace board validation.

## Hardware, limits, credits, and license

Documented target: ESP32 DevKit V1 (ESP32-WROOM-32), CP2102, 115200 baud, and 16×2 PCF8574 LCD. V04 had a prior physical test reported by the owner; V05 is pending. See `docs/DEVKIT_HEADLESS.md` and `docs/HARDWARE-CHECKLIST.md`.

Passive monitoring is limited to firmware/radio output. RSSI depends on distance and environment; repeated SSIDs may be legitimate. No individual indicator labels a network vulnerable or malicious.

## Operating systems

Linux is the reference platform. Ubuntu/Debian and Fedora are expected to work but were not tested on their own distributions in this review. Windows 10/11 and macOS remain **experimental**: platform behavior is covered by mocks, with no real machine validation. See [PLATFORM-COMPATIBILITY.md](docs/PLATFORM-COMPATIBILITY.md). On Windows use `install.ps1` and `run.ps1`; on macOS use `install-macos.sh` and `run.sh`.

Common prerequisite: Python 3.10+ and package-index access during installation. Arch needs Python with `venv`/pip; Ubuntu/Debian need `python3`, `python3-venv`, and `python3-pip`; Fedora needs `python3` and `python3-pip`; Windows needs x86/x64 CPython (Python Launcher recommended) and a Windows terminal; macOS needs Python 3 and Terminal. Install OS prerequisites with the appropriate package manager; project installers do not request administrator privileges.

The MIT license in `LICENSE` applies exclusively to original MARAUDER SECURITY host software code in this repository. It does not relicense or replace third-party notices/licenses, including the Cyberdeck UI adaptations described in `host/web_rx_only/THIRD_PARTY_NOTICES.md`. See `THIRD_PARTY_NOTICES.md` as well.

This package contains no derived firmware, upstream firmware source, submodules, compiled firmware, or flashing tools. The host communicates with separately installed Marauder firmware; its license and redistribution are separate. The `firmware/` integration documents contain no firmware code.

Videos and images are optional documentation materials and are not required to install, run, or test the software. `docs/visuals/` is reserved for future genuine screenshots; no images were created or included in this preparation.

See `docs/RELEASE-CHECKLIST.md` for provenance, local-data exclusions, screenshots, and publication notes.
