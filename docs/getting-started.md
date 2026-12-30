# From scratch: wireless SWD debugging and SCV2 RTT

Current source: **dfa618d-wd-rtt-recover1**. Start with the
[README capability/scope table](../README.md#capabilities-and-scope).
This is the retained workflow, not instructions to migrate to Live Watch or DAP.

## 1. Prepare and solder

Use classic ESP32-WROOM / esp32dev with at least 4 MB flash. S2/S3/C3/C6 require
other firmware/board configurations. The target must use 3.3 V SWD logic.

Power off before soldering. Connect **D14/GPIO14 → SWDIO/PA13**,
**D13/GPIO13 → SWCLK/PA14**, **GND → GND**. Use labels/continuity, not colour or
connector position in a photograph. RX2/TX2 are unrelated UART pins. Short,
insulated wires reduce intermittent errors and shorts.

Supply each board appropriately. Separate supplies keep their 3.3 V outputs
separate but grounds common. A target-powered ESP32 can use verified target
3V3 → ESP32 3V3; do not feed 3.3 V into VIN/5V and assume it is equivalent.
Check current/transients and avoid backfeeding when adding USB. No target-voltage
sensing, level shifting or hardware reset wire is provided by this setup.

The [hardware photographs](../README.md#hardware-and-wiring) illustrate the
assembled harness, F407 DevC and SCV2. The robot bench tests were authorized with
actuators and actuator CAN disconnected. Debug halts do not disable outputs.

## 2. Install source and tools

Clone this repository normally; vendor sources are tracked files, not downloaded
at build time. Review [THIRD_PARTY.md](../THIRD_PARTY.md). Install the tool versions
in [build-tools.lock.json](../build-tools.lock.json), or transfer a known matching
PlatformIO cache to the machine. Toolchains/SDKs were intentionally removed
from Git to keep source size reasonable. A blank machine is not self-contained.

```powershell
./scripts/build-offline.ps1
# Nondefault cache/Python locations can be passed with -CoreDirectory / -Python.
```

The script validates package versions, disables pip/index/component downloads
and blocks Python outbound connections, then builds firmware and runs host/native
tests. Backend/overlay changes are regenerated before incremental builds.
Outputs live in firmware/blackmagic/.pio/build/blackmagic-esp32.

## 3. Flash the ESP32

Use a data-capable USB cable and the correct CP210x/board serial driver. Find
the actual COM port in Device Manager. Close serial monitors before upload.

```powershell
& "$env:USERPROFILE/.platformio/penv/Scripts/python.exe" -m platformio run `
  -d firmware/blackmagic -t nobuild -t upload --upload-port COM5
```

The project uses 115200 baud; the earlier 460800 attempt failed before writing.
This does not back up the previous ESP application. Auto ROM download/reset
worked on the tested board. If needed: hold BOOT, tap EN, release BOOT when
esptool connects. Confirm write verification and normal AP startup afterward.
Do not erase/reflash a working probe merely to attach to a different target.

Image offsets for the current build are:

| Image | Offset | Meaning |
| --- | --- | --- |
| Bootloader | 0x1000 | ESP32 bootloader |
| Partition table | 0x8000 | Must match the application layout |
| Application / firmware.bin | 0x10000 | App-only image, not full provisioning |
| Merged FULL image | 0x0 | Contains the earlier components at their offsets |

Use the build's flasher_args.json / PlatformIO upload recipe as the source of
truth; PlatformIO may rename the IDF output filenames. App-only updating assumes
the matching bootloader and partition layout already exist. The old
[v0.1.0 bundle](https://github.com/weiliangng/wireless-debug/releases/tag/v0.1.0)
contains its full image, flasher and licenses, but is telemetry-only. Its
flash-esp32.py provisions a merged image at 0x0 and uses 460800 baud internally;
it is not the newer project's 115200 upload path. The existing release packager
also explicitly accepts v0.1.0 only.

## 4. Join Wi-Fi without losing normal Internet

The ESP32 AP is WirelessDebug-&lt;AP MAC suffix&gt;, password **33013401**. Tested
SSID: WirelessDebug-95D759. Another ESP32 has another suffix; EN/reset does not
randomize it. Follow the naming convention of the separate ESP serial bridge,
but avoid running overlapping 192.168.4.0/24 probe/bridge networks simultaneously.

```powershell
Get-NetAdapter
./scripts/configure-probe-wifi.ps1 -Ssid WirelessDebug-95D759 `
  -InterfaceAlias 'Wi-Fi 5' -Exclusive
Find-NetRoute -RemoteIPAddress 192.168.4.1
Find-NetRoute -RemoteIPAddress 1.1.1.1
```

Expected: probe via Realtek USB Wi-Fi 5 / 192.168.4.2; Internet via internal
Qualcomm Wi-Fi. Exclusive mode affects saved-network auto-connect only on the
named adapter, preserves profiles and leaves internal Wi-Fi alone. The parser
requires English Windows and refuses unknown profile-list output. The WPA2
profile uses AES/CCMP; an incompatible GCMP profile can fail with a visible AP.

The endpoints are plain TCP, not an HTTP website. WPA2 is the access boundary;
the shared documented password is suitable only for a trusted bench.

## 5. Install and use VS Code

Install STM32CubeCLT (tested 1.22.0) and the recommended extensions:

```powershell
code --install-extension marus25.cortex-debug
code --install-extension ms-vscode.cmake-tools
code --install-extension ms-vscode.cpptools
code --install-extension mcu-debug.rtos-views
code --install-extension mcu-debug.memory-view
code --install-extension mcu-debug.peripheral-viewer
```

Open the target repository folder itself. The F407 integration templates are
under integration/vscode and integration/tools. Review/merge existing settings
instead of blindly overwriting them. Adjust the CubeCLT paths, ELF, target and
Wi-Fi adapter/profile. SCV2 has additional guards and tools in its own checkout;
use that repository's docs/WIRELESS_DEBUG.md and checkpoint reference.

| Target | Build | ELF / expected behavior |
| --- | --- | --- |
| F407 robot_firmware | Debug | build/Debug/standard_bot_v5C.elf; flash/debug to main or matching-ELF attach |
| SCV2 | **MinSizeRel only** | build/MinSizeRel/test.elf; guarded programming to Reset_Handler or attach |

The normal robot app starts its normal tasks when continued. RTTStress/RTTLean
are separate opt-in bench presets with actuator startup bypassed; they are not
the normal application's RTT producer. Never interpret benchmark referee
snapshots as fresh external inputs at the snapshot rate.

Ctrl+Shift+B builds only. F5 starts the selected profile. Attach halts for
inspection without programming/reset. Continue after initialization, then F6
to populate Variables, Watch, Call Stack and xRTOS. F9 adds a breakpoint;
F10/F11/Shift+F11 step. Expand structs and SVD groups deliberately: some hardware
register reads clear flags or consume data. Stack locals/steps may be optimized.

The optional local panels helper seeds watches using VS Code's API:

```powershell
python scripts/package-vscode-panels.py
code --install-extension dist/wireless-debug-workbench-0.1.1.vsix
```

Run **Wireless Debug: Set Up Basic Panels and Watches** in the robot session.
For SCV2, subsequently run its tools/install-vscode-panels.ps1; it retains the
robot operation module and installs the target-specific setup. Settings/watches
persist in VS Code. SCV2's helper defaults to attach, not flash, and preserves a
previously paused session. Paused Watch does not update during execution.

Use RTOS Views: Toggle RTOS Panel after scheduler initialization. GDB exposes
one core thread; xRTOS decodes FreeRTOS RAM/symbols on the host. Unknown stack
limits and imperfect task-root unwinding are documented limits.

### SCV2 reset and programming guards

Its tools/wireless-reset.gdb enables reset catch temporarily, sends synchronous
Black Magic vRun, flushes GDB register/frame/data caches, checks PC against the
flash vector and disables reset catch. This avoids the observed asynchronous
starti startup race while retaining normal Pause/Continue. F407's retained
tested profile uses starti / run-to-main; do not blindly substitute OpenOCD
monitor reset halt commands in Black Magic.

See [SCV2 options and reserved pages](../README.md#scv2-option-bytes-and-flash-preservation).
IDE guards record UID without hard-coding one board, validate capacity/image/boot
bits, deduplicate full backups and compare all load sections, reserved 12 KiB
and six option words while stopped. Never mass erase SCV2 calibration/journal.

## 6. Connect dashboard telemetry and CLI

Use the matching scv2-dashboard checkpoint. Select **Wi-Fi RTT (SWD)**,
192.168.4.1, port 19021, Connect. For source execution in that checkout:

```powershell
.venv/Scripts/python.exe src/scv2_dashboard.py --transport rtt `
  --tcp-host 192.168.4.1 --tcp-port 19021
```

Current compatible SCV2 firmware starts telemetry without a GDB process. Use
RTT CLI for checked text commands. GDB TCP open means CLI and recovery are
disabled even if the MCU is running or detached. Closing GDB unlocks them.
Only one raw telemetry viewer is accepted; do not enable the IDE's RTT decoder.

Reset & Run is explicit, SWD-only and requires fresh recover1 status with no GDB.
It identifies/rescans/resets/runs, never flashes or changes options. Wait for
fresh telemetry to establish liveness. Do not automatically retry an uncertain
CLI/recovery outcome. USB setup/calibration wizards remain USB-specific.

The W1/8881 serial-bridge source is separate; raw RTT carries T4/D2/L1 and host
receive timestamps. Neither graph redraw/connected lines nor recorder dropped=0
guarantees transport continuity. Handover/buffer overflow can lose samples.

## Troubleshooting

| Symptom | Check / boundary |
| --- | --- |
| No ESP32 COM port | Data cable, USB port and board serial driver; target debug traffic itself uses Wi-Fi |
| AP name differs | Another ESP32 has a different stable AP-MAC suffix |
| Wi-Fi exists but no traffic | Adapter association/route, stale scan/profile, subnet collisions; a direct laptop port recovered one incident without driver changes |
| Target missing or unstable | Power, GND, continuity, adjacent-wire shorts and correct D14/D13 mapping; no VTref/NRST fallback |
| Connection task reports another debugger | Close the owning GDB session; do not steal its socket |
| SCV2 reset stops at Reset_Handler | Intentional IDE restart versus reset catch; normal monitoring disables reset catch |
| Blank Watch / xRTOS | Pause with matching debug ELF after scheduler initialization; unavailable/optimized locals are not a transport failure |
| F407 streams no SCV2 RTT | Normal robot app has no benchmark publisher; automatic G431-only discovery is not generic F407 RTT setup |
| Streaming stops on breakpoint | Expected; dashboard must not resume an external debugger |
| Probe power lost while halted | Reconnect debugger, explicit supported recovery or physical reset; no automatic resume |
| CLI timed out | Command may already have executed; never blind-retry a hardware command |
| attach/flash interrupted | Image may be incomplete; reconnect/repair with correct build and preservation guards |

Detailed [event matrix and failures](rtt-coexistence-2026-12-30.md),
[KPI ledger](experiments.md) and [design decisions](design-decisions.md) retain
the measured limits. No new physical hot-plug/power testing is part of this
documentation checkpoint.
