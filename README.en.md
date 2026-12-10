<div align="center">

<img src="docs/visuals/marauder-security-banner.png" alt="ESP32 MARAUDER — LAGOON CYBER" width="100%">

# MARAUDER SECURITY

**Passive Wi-Fi observation with ESP32 · defensive analysis · offline lab**

[ TUI V05 ] · [ LIVE AUDIT ] · [ WEB RX-ONLY ] · [ LAB MODE ]

</div>

> MARAUDER SECURITY is a hands-on lab project that combines Python tools for observing Wi-Fi networks through an ESP32 passive profile, reviewing session records, and demonstrating offline synthetic scenarios. The project is evolving: fixes, compatibility improvements, and documentation updates will continue as additional tests are performed.

## Overview

The project grew out of practical work with an **ESP32 DevKit V1 / ESP32-WROOM-32**, a CP2102 USB-to-serial adapter, and a 16×2 LCD. Its goal is to keep host-side tools together in a terminal interface, an audit viewer, and a local web panel while clearly separating observed data from fictional demonstrations.

### What it does

- **TUI V05:** terminal interface to inspect device status, start/stop passive observation, and list access points reported by the firmware.
- **LIVE AUDIT:** viewer for the current session records, with evidence exports in the formats implemented by the host application.
- **Web dashboard (RX-only):** receives and displays text spontaneously emitted by the ESP32 serial interface. It does not send commands, start scans, or transmit frames.
- **LAB MODE:** runs offline scenarios with artificial records marked `DEMO/SYNTHETIC`.
- **Defensive analysis:** presents inventory details such as SSID, BSSID, channel, and RSSI when provided by the firmware.

### What it does not do

- It is not an intrusion tool or an offensive testing suite.
- It does not capture passwords, credentials, or traffic contents.
- It does not provide brute force, deauthentication, flooding, Evil Portal, or frame injection in the documented profile.
- It does not provide proven real-network deauthentication or Beacon Flood detection. The available firmware does not expose the counters and metadata required to support that claim.
- It does not monitor Bluetooth in the headless DevKit profile; Bluetooth initialization is blocked as a precaution around NVS.

## Project screenshots

The images below document the state observed during local tests. The cover is generated illustrative artwork; hardware photographs and UI screenshots are project records.

<div align="center">
  <img src="docs/visuals/tui-v05.png" alt="TUI V05 connected to the ESP32" width="100%">
  <p><sub>TUI V05 — LIVE session and observed inventory.</sub></p>
  <img src="docs/visuals/live-audit.png" alt="Session LIVE AUDIT" width="100%">
  <p><sub>LIVE AUDIT — local session records.</sub></p>
</div>

| Hardware and LCD | Web dashboard |
|---|---|
| <img src="docs/visuals/hardware-overview.jpg" alt="ESP32, LCD, and TUI V05" width="100%"> | <img src="docs/visuals/web-dashboard.png" alt="RX-only web dashboard overview" width="100%"> |
| <img src="docs/visuals/lcd-display.jpg" alt="16×2 LCD in operation" width="100%"> | <img src="docs/visuals/web-dashboard-details.png" alt="Console showing received serial messages" width="100%"> |

<div align="center">
  <img src="docs/visuals/lab-mode.png" alt="LAB MODE synthetic inventory-change scenario" width="100%">
  <p><sub>LAB MODE — offline example. Events in this screenshot are entirely synthetic.</sub></p>
</div>

See the [visual documentation](docs/visuals/README.md) for each asset's classification.

## Status and tested environment

**Local test session recorded on December 10, 2026:** Arch Linux, ESP32 DevKit V1 / ESP32-WROOM-32, CP2102, 115200 baud, and a 16×2 LCD with PCF8574 I²C backpack.

During that session, custom v1.20.0 firmware was compiled and uploaded to the board; serial startup output reported the LCD and the `Custom: lucas-rodrigues1100` banner. TUI V05 was used in a LIVE session, displayed observation results, and opened LIVE AUDIT. The web dashboard received ESP32 startup messages over serial, and the `inventory-change` LAB MODE scenario was executed.

This documents a practical test of the specific lab setup. It is not a security certification or a guarantee of operation across all boards, distributions, or firmware versions. See the [audit status](docs/AUDIT-STATUS.md) and [hardware checklist](docs/HARDWARE-CHECKLIST.md) for exact scope and remaining checks.

## Hardware and firmware

**Documented target**

- ESP32 DevKit V1 with ESP32-WROOM-32 module.
- CP2102 USB-to-serial bridge.
- 115200 baud serial connection.
- 16×2 LCD with PCF8574 backpack.

The host software **does not install, compile, flash, or update firmware**. The board must be prepared separately with a compatible passive profile and command dispatcher. Upstream firmware source and its dependencies are not redistributed in this package; see [`firmware/`](firmware/README.md) and [`docs/DEVKIT_HEADLESS.md`](docs/DEVKIT_HEADLESS.md).

## Linux installation

Requirements: Python 3.10+, `venv`, `pip`, package-index access during installation, and a curses-capable terminal.

### 1. Install system prerequisites

**Arch Linux**

```bash
sudo pacman -S --needed python python-pip
```

**Ubuntu / Debian**

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip
```

**Fedora**

```bash
sudo dnf install -y python3 python3-pip
```

### 2. Download the project and install dependencies

Clone from the repository's GitHub **Code** button or download the ZIP. Then enter the project root:

```bash
cd <project-folder>
./install.sh
```

The installer creates `.venv` and installs the declared Python dependencies. It does not use `sudo`, change USB groups/permissions, or flash the ESP32.

### 3. Start the application

Preview without hardware:

```bash
./run.sh --demo
```

Start the TUI in LIVE mode with automatic port discovery/selection:

```bash
./run.sh
```

Select a port manually:

```bash
./run.sh --port /dev/ttyUSB0 --baud 115200
```

The device path may change to `/dev/ttyUSB1` or another number after reconnecting USB. Always use the path currently reported by the system.

## How to use it

### TUI V05

Main shortcuts:

| Key | Action |
|---|---|
| `F1` | Help |
| `F2` | Device status |
| `F3` | Radio status |
| `F4` | Enable Wi-Fi |
| `F5` | Start passive observation/scan |
| `F6` | Stop scan |
| `F7` | List observed networks |
| `F8` | Open session LIVE AUDIT |
| `F9` | Turn radios off |
| `F10` | Exit |
| `F11` | Toggle auto refresh |
| `F12` | Export CSV |

Opening the serial port may reset some USB-to-serial boards. Wait for the ESP32 boot output before interpreting messages. Only observe networks and devices you are authorized to monitor.

### LIVE AUDIT

The viewer displays records from the current session. TUI V05 opens LIVE AUDIT with `F8`. It is not a second independent serial connection; it works from the local session records.

### Web dashboard (RX-only)

Start the bridge from the project root:

```bash
./run.sh --web
```

Open:

```text
http://127.0.0.1:8080
```

In **LIVE SERIAL PORT**, enter only the detected port path, for example `/dev/ttyUSB0`, then click **CONNECT LIVE · RX ONLY**. The default speed is 115200 baud.

The dashboard receives serial messages, such as boot output, and does not send commands to the ESP32. The network table may remain empty with `NO DEMO DATA`; that is expected because the web dashboard does not run scans. Use TUI V05 for network observation.

**Important:** TUI and Web dashboard cannot hold the same serial port open simultaneously. Disconnect the Web serial link or close the TUI before switching interfaces. The server is bound to `127.0.0.1`; do not expose it directly to a network.

### LAB MODE

List scenarios:

```bash
./run.sh --lab --list
```

Run a scenario:

```bash
./run.sh --lab --scenario inventory-change
```

Other scenarios:

```bash
./run.sh --lab --scenario duplicate-ssid
./run.sh --lab --scenario management-events
```

Running `./run.sh --lab` without `--scenario` only lists the available options. LAB MODE is offline, does not open serial, does not access the radio, and marks all events as `DEMO/SYNTHETIC`.

## Troubleshooting

Common issues observed during development and testing, with diagnostic steps and fixes, are documented in the [Troubleshooting Guide](docs/TROUBLESHOOTING.md).

Quick summary:

- **Serial port not found:** reconnect USB and identify the current device path; it may change between `/dev/ttyUSB0` and `/dev/ttyUSB1`.
- **`Resource temporarily unavailable` / port busy:** close the other serial application. Use TUI or Web, never both connected at once.
- **Web dashboard says offline:** manually select the current port; enter only `/dev/ttyUSB0`, not the status text.
- **Web is connected but shows no networks:** expected. The panel is RX-only; run scans in TUI.
- **`NAVI STANDBY`:** this is the state of the visual NAVI element, not the ESP32 connection status. Check `ESP32 LINK ACTIVE` and `LIVE RX ACTIVE`.

## Data interpretation and limitations

RSSI changes with distance, obstacles, antenna, and environment. A repeated SSID may legitimately belong to several access points. Inventory changes deserve comparison with the observed location and time window, but do not prove intrusion. Deauthentication and beacon-burst events shown by LAB MODE are synthetic, not real detections.

Screenshots may show SSIDs and BSSIDs from the test environment. Review them before sharing information about networks belonging to others.

## Operating systems

Linux is the reference platform for this release. Arch Linux was the reported development and test environment. Ubuntu/Debian and Fedora compatibility is expected but was not validated on real installations in this review. Windows 10/11 and macOS remain experimental: current tests use mocks and do not replace real terminal, USB driver, and hardware testing. See the [platform compatibility matrix](docs/PLATFORM-COMPATIBILITY.md).

## Automated tests

After installing dependencies:

```bash
.venv/bin/python -m unittest discover -s host/tests -v
.venv/bin/python -m unittest discover -s host/tui/tests -v
.venv/bin/python -m unittest discover -s host/web_rx_only/tests -v
```

Current results and test limitations are recorded in [`docs/AUDIT-STATUS.md`](docs/AUDIT-STATUS.md). Host automated tests do not replace ESP32 hardware validation.

## Ongoing development

This repository will continue to receive fixes and improvements. Priorities include broader test coverage, clearer serial diagnostics, installation documentation for additional Linux distributions, real Windows/macOS validation, and documentation updates as new tests are completed. Firmware changes will be handled separately and receive their own review.

Bug reports are welcome. When opening an issue, include your operating system, Python version, detected serial port, and exact error message — but do not attach credentials or private data.

## Credits and license

The MIT license in [`LICENSE`](LICENSE) covers **only original MARAUDER SECURITY host software code** in this repository. It does not change the licenses of upstream firmware, submodules, libraries, fonts, or third-party components. See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) and component-specific notices.

---

<div align="center">

**MARAUDER SECURITY · LAGOON CYBER**

*Responsible observation. Clear evidence. Explicit limits.*

</div>
