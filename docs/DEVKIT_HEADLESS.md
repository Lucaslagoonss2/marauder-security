# LAGOON CYBER MARAUDER LAB — headless profile

## Status

`MARAUDER_DEVKIT_HEADLESS` currently defines `MARAUDER_PASSIVE_ONLY` in
`configs.h`; it does not trigger a security `#error`. The incompatible-board
and hardware-capability checks in `configs.h` remain in place. The profile has
not been reproducibly built or validated on physical hardware in this review.

Statements below describe the implementation as inspected in source code. They
are not proof of the compiled firmware's behavior. Transmission-path isolation
and passive behavior still require a reproducible build and a complete review
of all relevant call paths before they can be described as guaranteed.

---

## Intended hardware and behaviour

- ESP32-WROOM-32 DevKit V1 — CP2102 USB-serial, 115 200 baud.
- No SD card, NeoPixel, TFT, touchscreen, GPS, or external battery.
- Wi-Fi beacon observation only; Bluetooth explicitly blocked for NVS safety.
- Diagnostic status, result listing, and scan control through the serial terminal.
- No offensive functionality.

The profile enables `HAS_BT`, `HAS_NIMBLE_2`, and `HAS_IDF_3`; it does not
select `ESP32_LDDB`. Compile-time checks reject combining the profile with any
other listed board target or with incompatible peripherals.

---

## Terminal commands (passive-only dispatcher)

All commands are gated inside `#ifdef MARAUDER_PASSIVE_ONLY` in `CommandLine.cpp`.
Every unrecognised input is rejected with *"Command unavailable in passive-only
profile"*.

| Command | Effect |
|---|---|
| `help` | List permitted commands |
| `status` | Hardware name, firmware version, free heap, scan state |
| `radio status` | Query Wi-Fi and BT controller state from the driver |
| `radio wifi on` | Initialise Wi-Fi driver in WIFI\_MODE\_NULL (receive-only) |
| `radio wifi off` | Shut down Wi-Fi driver (stops active scan first) |
| `radio bt on` | Blocked explicitly with safety warning (protects NVS) |
| `radio bt off` | Confirms Bluetooth controller is in IDLE mode |
| `radio all off` | Turn off both radios independently |
| `scanall [-serial]` | Passive beacon+AP scan; populates `list -a` |
| `sniffbeacon [-serial]` | Stream beacon frames; does **not** populate `list -a` |
| `sniffbt` | Blocked (Bluetooth disabled for NVS protection) |
| `stopscan` | Stop the active scan |
| `list -a` | Print retained AP list |
| `list -b` | Print retained BLE device list (empty) |

> **Implementation note** — `radio wifi on` only enables the driver; it does
> **not** start a scan. A scan requires a separate `scanall` or `sniffbeacon`
> command. Turning off Wi-Fi while a scan is active stops the scan first.

---

## Radio control — implementation state

### Wi-Fi (`setPassiveWiFi`)

- Uses `nvs_enable = false` in `wifi_init_config_t` — NVS is not read or
  written by the Wi-Fi driver.
- Calls `esp_wifi_set_mode(WIFI_MODE_NULL)` and `esp_wifi_start()`.
- Verifies mode with `esp_wifi_get_mode()` before returning success.
- `setWiFiMode()` rejects any mode other than `WIFI_MODE_NULL` under
  `MARAUDER_PASSIVE_ONLY`.
- Scan start (`startPassiveScan`) installs a management-frame filter
  (`WIFI_PROMIS_FILTER_MASK_MGMT`) and verifies `esp_wifi_get_promiscuous()`
  returns true before marking the scan active.
- `startPassiveScan` refuses to start if `passive_wifi_enabled`,
  `wifi_initialized`, and `passive_wifi_started` are not all true, or if the
  driver mode is not confirmed as `WIFI_MODE_NULL`.
- `setPassiveWiFi(false)` stops active scan, calls `esp_wifi_stop()` and
  `esp_wifi_deinit()`, and confirms `esp_wifi_get_mode()` returns
  `ESP_ERR_WIFI_NOT_INIT`.

### Wi-Fi Callbacks (`apSnifferCallbackFull` & `beaconSnifferCallback`)

Both callbacks have dedicated `#ifdef MARAUDER_PASSIVE_ONLY` implementations
applying defense in depth:
- **Layer 1 (Driver):** Promiscuous filter mask restricted to
  `WIFI_PROMIS_FILTER_MASK_MGMT`.
- **Layer 2 (Callback Entry):** Checks `buf != nullptr`, verifies active scan
  mode (`WIFI_SCAN_AP_STA` for `apSnifferCallbackFull`, `WIFI_SCAN_AP` for
  `beaconSnifferCallback`), and checks `type == WIFI_PKT_MGMT`.
- **Layer 3 (Frame Subtype):** Strictly checks `payload[0] == 0x80` (Beacon
  subtype). Deauth (0xC0), probe request (0x40), probe response (0x50), and data
  frames (`WIFI_PKT_DATA`) are dropped immediately.
- **Layer 4 (Bounds & Length):** Validated via `validPassiveBeacon()` ensuring
  `sig_len >= 42`, Element ID 0 (`payload[36] == 0`), SSID length `payload[37] <= 32`,
  and `payload[37] <= length - 42`.
- **Layer 5 (Isolation):** All deauth, probe, station association, `recon_obj`
  queues, and screen rendering routines are completely excluded from compilation
  in the passive profile. Non-passive profiles retain the full original code under
  `#else`.

### Complete Isolation of `esp_wifi_80211_tx()` and `send_deauth`

All 20 calls to `esp_wifi_80211_tx()` in the entire firmware have been audited and
isolated under `#ifndef MARAUDER_PASSIVE_ONLY`:
- `sendSAECommitFrame`: guarded under `#ifndef MARAUDER_PASSIVE_ONLY`.
- `broadcastCustomBeacon` (both overloads): guarded, empty stubs in passive.
- `broadcastSetSSID`: guarded, empty stub in passive.
- `broadcastRandomSSID`: guarded, empty stub in passive.
- `sendProbeAttack`: guarded, empty stub in passive.
- `sendDeauthFrame` (both overloads): guarded, empty stubs in passive.
- `sendEapolBagMsg1` (both overloads): guarded, empty stubs in passive.
- `sendAssociationSleep`: guarded, empty stub in passive.
- `sendBadMsgAttack`: guarded, empty stub in passive.
- `sendAssocSleepAttack`: guarded, empty stub in passive.
- `wifiSnifferCallback`: guarded, empty stub in passive.
- `eapolSnifferCallback` (and its active `send_deauth` transmission block):
  guarded under `#ifndef MARAUDER_PASSIVE_ONLY`, empty stub in passive.

**Source review only:** the listed source guards indicate that the calls are
excluded in the passive preprocessor branches. No compiled binary was inspected,
so this does not establish the contents of a binary.

### Bluetooth (`setPassiveBluetooth`) & NVS Protection

- **Root Cause:** NimBLE-Arduino 2.3.8 hardcodes an automatic recovery path inside
  `NimBLEDevice::init()`: if `nvs_flash_init()` returns `ESP_ERR_NVS_NO_FREE_PAGES`
  or `ESP_ERR_NVS_NEW_VERSION_FOUND`, the library executes `nvs_flash_erase()`
  automatically, wiping the entire default NVS partition (PHY calibration, BLE
  bonding, user data).
- **Defense Implementation:** Because an external application pre-check cannot
  guarantee non-destructive initialization on marginal or corrupted partitions
  without patching the upstream library, `setPassiveBluetooth(true)` explicitly
  **blocks initialization**. It prints an informative diagnostic message, keeps
  `passive_bt_enabled = false`, and returns `false`.
- `NimBLEDevice::init()` is never called.
- NVS is never erased, formatted, or modified.
- `radio bt off` and `radio all off` verify the BT controller is in IDLE mode.

---

## ReconMission Isolation

`ReconMission` was audited completely:
- It is an in-memory observation logger/dashboard (records deauth frames, probe
  requests, repeat beacons to SD/screen).
- It possesses **no transmission, frame injection, or network attack capability**.
- In `MARAUDER_PASSIVE_ONLY`:
  - `recon_obj.main()` is excluded from `loop()`.
  - The `recon` command is excluded from `CommandLine.cpp`.
  - `recon_obj.stop()` is removed from the passive `stopscan` command.
  - All calls in Wi-Fi and BLE callbacks (`queueDeauth`, `queueProbe`,
    `queueRepeat`) are completely excluded from compilation.
  - `ReconMission` has zero active or background presence in the passive profile.

---

## Security isolation summary — blocked paths

| Path | Guard |
|---|---|
| Evil Portal object and `setup()` | `#ifndef MARAUDER_PASSIVE_ONLY` in `.ino` |
| `EvilPortal::setup()` / `cleanup()` / `has_ap` | `#ifndef MARAUDER_PASSIVE_ONLY` in `WiFiScan.cpp` |
| Settings from SPIFFS / `settings_obj.begin()` | `#ifndef MARAUDER_PASSIVE_ONLY` in `.ino` |
| `recon_obj.main()` | `#ifndef MARAUDER_PASSIVE_ONLY` in `.ino` |
| `recon_obj` queue calls in callbacks | `#ifndef MARAUDER_PASSIVE_ONLY` in `WiFiScan.cpp` |
| Wi-Fi mode ≠ WIFI\_MODE\_NULL | `setWiFiMode()` guard in `WiFiScan.cpp` |
| Wi-Fi disconnect / restore / MAC randomisation | `#ifndef MARAUDER_PASSIVE_ONLY` guards |
| `startWardriverWiFi()` | `#ifndef MARAUDER_PASSIVE_ONLY` |
| Active BLE scanning / advertising / BT attacks | `#ifdef MARAUDER_PASSIVE_ONLY` stubs / blocked |
| `radio bt on` | Explicitly blocked in `setPassiveBluetooth()` |
| `RunBeaconScan()` active path | `#else` block gated by `#ifdef MARAUDER_PASSIVE_ONLY` / `#endif` |
| `RunAPScan()` active path | same pattern |
| `RunEvilPortal()` active path | `#ifndef MARAUDER_PASSIVE_ONLY` |
| Frame transmission (`esp_wifi_80211_tx`) | 100% excluded (all 20 call sites) |
| `send_deauth` active block in `eapolSnifferCallback` | Excluded under `#ifndef MARAUDER_PASSIVE_ONLY` |
| Attack loops in `WiFiScan::main()` | Excluded under `#ifndef MARAUDER_PASSIVE_ONLY` |
| Original CLI dispatcher (all attack commands) | Replaced wholesale by passive dispatcher |

---

## Previous preprocessor checker result

```
OK   esp32_marauder/WiFiScan.cpp
OK   esp32_marauder/WiFiScan.h
OK   esp32_marauder/CommandLine.cpp
OK   esp32_marauder/configs.h
OK   esp32_marauder/esp32_marauder.ino
OK   esp32_marauder/EvilPortal.cpp
OK   esp32_marauder/EvilPortal.h
```

The checker output above is a result recorded by an earlier review, not a test
run performed in this review. `git diff --check` for current changes is reported
in `docs/AUDIT-STATUS.md`.

---

## GPIO notes

- GPIO4 is not allocated (was LDDB SD chip-select, also a boot-strapping pin).
- GPIO17 is not allocated (was LDDB NeoPixel).
- GPIO1 / GPIO3 — USB-serial; flash-connected pins remain reserved.

---

## Status and Readiness

1. **Passive Wi-Fi:** guards and dispatcher behavior are described from source
   inspection; strict passivity has not been established by a reproducible build
   or exhaustive binary-level validation.
2. **Bluetooth:** source inspection shows the passive path blocks initialization
   with an NVS safety diagnostic.
3. **ReconMission:** exclusion is described from source inspection only.
4. **Build and hardware:** no build or physical validation was performed for
   this review. Confirm runtime behavior on the intended hardware before use.

---

*Historical source notes updated 2026-12-08. See `docs/AUDIT-STATUS.md` for the
current review scope and verification status.*
