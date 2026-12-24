# NULLWAVE_

**Local-first wireless lab observability for Windows 11 and ESP32 CYD.**

![Platform](https://img.shields.io/badge/platform-Windows%2011-1e3528?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.10%2B-1e3528?style=flat-square)
![Interface](https://img.shields.io/badge/interface-localhost-1e3528?style=flat-square)

NULLWAVE is a lightweight, self-hosted dashboard for monitoring your own Windows mobile hotspot and ESP32 Cheap Yellow Display (CYD) device. It combines Windows network-interface statistics with optional USB device-health telemetry in a minimalist, green-on-black browser console.

No database, cloud account, or frontend build step is required.

## Features

| Module | Function |
| --- | --- |
| Hotspot | Displays the configured lab SSID and Windows virtual-adapter state |
| Throughput | Live receive/transmit rates, time-series chart and selectable interface |
| Interfaces | Adapter names, link state, speed and byte counters |
| Device link | Optional USB serial connection and read-only device information |
| Radio summaries | Aggregate numeric counters, when supported by the connected firmware |
| Health | Optional, manually requested HTTP health check for one confirmed private device |
| Storage | Optional capacity check for a verified removable Windows card-reader volume |

NULLWAVE is an observability console, not an access-point implementation: Windows creates and manages the hotspot. The console does not inspect client traffic or collect packet contents, authentication material, or network identifiers from the CYD's serial stream.

## Architecture

```mermaid
flowchart LR
  C["Owned lab clients"] --- H["Windows 11 mobile hotspot"]
  H --- W["Windows adapter counters"]
  D["ESP32 CYD"] --- S["USB serial"]
  D -. "Optional health status" .-> N["NULLWAVE Python server"]
  W --> N
  S --> N
  N --> B["Local browser (127.0.0.1:8765)"]
```

The Windows mobile hotspot can share an Ethernet connection over Wi-Fi. It is not a guarantee of network segmentation or radio isolation.

## Requirements

- Windows 11 with a supported Wi-Fi adapter and Mobile Hotspot capability.
- Python 3.10 or later and PowerShell.
- Optional: ESP32-2432S028 CYD (Cheap Yellow Display) with compatible firmware and a USB data cable.
- Optional: `pyserial` for the USB link; a CH340 serial driver may be needed if Windows does not recognize the board.
- Optional: a removable microSD card and card reader.

## Quick start

Open **PowerShell** in the desired project directory.

```powershell
git clone https://github.com/m4ckDev/NULLWAVE.git
cd NULLWAVE
py -3 -m pip install -r requirements.txt
```

### 1. Configure your Windows hotspot

In Windows, open **Settings → Network & internet → Mobile hotspot**.

- Share your existing connection over Wi-Fi.
- Set the network name to `NULLWAVE` (or your own unique lab name).
- Use a strong, unique password.
- Select the 2.4 GHz band if available for the CYD.
- Enable the hotspot and confirm your owned test client can connect.

### 2. Launch the console

```powershell
py -3 .\nullwave.py
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765) if the browser does not open automatically. Choose the active Windows Wi-Fi Direct virtual adapter in the throughput dropdown.

### 3. Connect the CYD over USB (optional)

Use a USB data cable and check **Device Manager → Ports (COM & LPT)**. Replace the example COM3 with the port Windows actually assigns.

```powershell
py -3 .\nullwave.py --serial-port COM3
```

Click **Connect USB**, then **Refresh device info**. A connected serial port confirms that Windows opened the port; it does not guarantee that all firmware fields are available.

Use **Pause telemetry** or **Disconnect** when finished. **Stop device activity** requests a stop; verify the device screen to confirm it stopped.

### 4. Optional health panels

A device-specific HTTP status interface is not guaranteed. If your existing firmware exposes a compatible JSON `/status` API, supply its known private IPv4 address:

```powershell
py -3 .\nullwave.py --serial-port COM3 --device-ip "<DEVICE_PRIVATE_IP>"
```

Replace the placeholder with the address shown in your own device or router's authorized client list. Click the HTTP health-check button. The dashboard does not scan a subnet or automatically discover devices.

For the local card-reader check, safely remove your device's card and insert it into your Windows reader. The card must be verified as removable and have the volume label `MARAUDER`. Replace the example drive letter with the actual one.

```powershell
py -3 .\nullwave.py --sd-drive F:
```

This checks capacity only, not the contents of the card. Never format a card or disk without identifying it and backing up needed data.

## Command-line options

| Option | Default | Description |
| --- | --- | --- |
| `--port` | `8765` | Local web server port |
| `--ssid` | `NULLWAVE` | Dashboard display label; does not rename the hotspot |
| `--serial-port` | `COM3` | Confirmed Windows USB serial port |
| `--device-ip` | Unset | One confirmed private IPv4 address for optional HTTP health |
| `--sd-drive` | Unset | Removable card-reader drive letter |
| `--no-open` | Off | Do not automatically open the browser |

Stop the server with **Ctrl+C**.

## Project structure

```text
NULLWAVE/
├── nullwave.py             # Python backend, local API and embedded dashboard
├── requirements.txt       # Optional USB serial dependency
├── README.md
├── CHANGELOG.md
├── SECURITY.md
├── .gitignore
├── docs/
│   ├── SETUP.md
│   └── TROUBLESHOOTING.md
└── tests/
    └── test_nullwave.py    # Offline unit tests
```

## Documentation

- [Windows and CYD setup](docs/SETUP.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Security and privacy](SECURITY.md)
- [Changelog](CHANGELOG.md)

Run the offline tests:

```powershell
py -3 -m unittest discover -s tests -v
```

## Compatibility and limitations

The original dashboard was used on Windows 11, and the USB serial connection was reported working with an ESP32-2432S028 CYD. The current release includes offline-tested parsing and health checks; actual HTTP firmware support, exact serial message formats and card-reader compatibility still require hardware validation. Missing fields are intentionally left unavailable rather than estimated.

The console does not provide per-client packet inspection, network sniffing, credential collection, remote device attack control or automated network scanning. It reads aggregate and device-health information only. Keep all lab activity on devices and networks you own or are explicitly authorized to assess.

## Credits

NULLWAVE is an independent dashboard project by [m4ckDev](https://github.com/m4ckDev). ESP32 Marauder is a separate upstream project by [justcallmekoko](https://github.com/justcallmekoko). This repository does not bundle its firmware.

No software license has been selected yet.
