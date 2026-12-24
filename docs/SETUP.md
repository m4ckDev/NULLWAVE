# Setup guide

## 1. Verify your hardware

The original lab uses a Windows 11 computer and an ESP32-2432S028 CYD, the dual-USB variant. Confirm the model printed on the board. Similar CYD variants have different display and touch hardware; check compatibility before changing any firmware. NULLWAVE does not install firmware or modify the board's configuration.

## 2. Create your own Wi-Fi lab

In Windows Settings, open Network & internet → Mobile hotspot. Select the connection you intend to share, choose Wi-Fi, enter a unique SSID and strong password, and select 2.4 GHz if your adapter supports it. Only connect authorized test devices. Verify the hotspot is active in Settings before starting NULLWAVE.

Wireless signals extend beyond the room. Windows Internet connection sharing is not a substitute for an isolated test network; use separate test equipment and avoid sensitive production systems.

## 3. Start NULLWAVE

Use PowerShell in the cloned repository. Install the optional serial dependency:

```powershell
py -3 -m pip install -r requirements.txt
```

Identify the serial port by checking Device Manager or running:

```powershell
Get-PnpDevice -Class Ports
```

If the board is not recognized, try a known-good USB data cable and check the official driver for your board's USB serial chip. Do not assume charging-only cables support data.

Once Windows reports the port, launch with the correct port (COM3 is an example):

```powershell
py -3 .\nullwave.py --serial-port COM3
```

Select your hotspot's virtual adapter in NULLWAVE. Connect USB and refresh device information. The console listens at 115200 baud. If a serial terminal is open, close it first to avoid port contention.

## 4. Optional storage and health checks

Use the documented flags in the README only when the relevant device IP or card-reader drive letter is confirmed. HTTP health checks are manual and only work if the existing firmware actually exposes a compatible JSON endpoint. The card-reader check uses a removable volume labeled MARAUDER and reports only capacity.

## 5. Shutdown

Disconnect the USB link, close the dashboard, and stop the console with Ctrl+C. Turn off Mobile Hotspot in Settings when the lab is not in use.
