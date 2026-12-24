# Troubleshooting

| Symptom | What to check |
| --- | --- |
| Hotspot shows down | Confirm Mobile Hotspot is enabled in Windows Settings; choose the active Wi-Fi Direct virtual adapter. |
| RX/TX stays at zero | Confirm the selected adapter is correct and owned test clients are using the hotspot. Idle interfaces may legitimately show zero. |
| USB serial port missing | Check Device Manager, cable data capability, and the board's USB serial driver. |
| USB connected but firmware fields are blank | Port connection is not firmware compatibility. Try Refresh device info; unrecognized fields are deliberately discarded. |
| Serial port cannot open | Verify the COM number and close other terminals or applications using the port. |
| Unknown command-line argument | Run `py -3 .\nullwave.py --help` to verify that you are using the current file. |
| Browser cannot connect | Confirm the Python process is running and use its printed localhost URL. Try a different `--port` if 8765 is already occupied. |
| HTTP status unavailable | Ensure the known device is reachable on your own network and verify whether the firmware supports the documented JSON endpoint. It is optional and may not be available. |
| Card not detected | Check the microSD seating, supported card format and capacity against the hardware's documentation. Back up files before changing the format. |
| Card capacity unavailable in dashboard | Confirm the Windows reader sees a removable volume with the MARAUDER label and the specified drive letter. Some readers report a fixed drive instead; this release skips those. |
| Touchscreen misaligned or scrambled | Confirm the exact CYD board and display variant; consult the hardware/firmware documentation rather than assuming every CYD image is interchangeable. |

When reporting a problem, include the Windows version, Python version, hardware model and a short sanitized symptom. Remove SSIDs, MAC addresses, private IPs, serial numbers and personal paths.
