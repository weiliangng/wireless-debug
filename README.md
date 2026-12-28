# Wireless Debug

An ESP32 Wi-Fi SWD probe running actual Black Magic Debug, with a buffered SEGGER
RTT TCP backend. Tested with a standalone STM32F407 DevC and the Realtek USB Wi-Fi
adapter. The normal build, ELF symbols and debugger stay on the PC.

**[Download v0.1.0](https://github.com/weiliangng/wireless-debug/releases/tag/v0.1.0)**:
use the `wireless-debug-esp32-v0.1.0-bundle.zip` asset for a fresh ESP32.
It includes the complete image, application image, probe ELF, flasher, checksums,
build/source manifest and third-party notices. The following guide covers a
fresh board through VS Code flashing and source debugging.

## Hardware required

| Item | Quantity | Requirement / tested hardware |
|---|---:|---|
| ESP32 development board | 1 | Classic ESP32-WROOM / `esp32dev`, at least **4 MB SPI flash**, USB serial and accessible GPIO13/GPIO14/GND. Tested: ESP32-D0WD-V3 rev 3.1 with CP210x USB serial. |
| SWD target board | 1 | Powered **3.3 V logic** target supported by Black Magic, with SWDIO/SWCLK/GND accessible. All physical transfer measurements here used an STM32F407 DevC at 168 MHz, with 1 MiB flash, 128 KiB main SRAM and 64 KiB CCM. Other targets are not validated by these results. |
| Windows PC | 1 | Runs the supplied PowerShell Wi-Fi tasks, VS Code, CMake and GNU Arm GDB; space for the separately installed/cached SDK and toolchains. |
| Dedicated USB Wi-Fi adapter | 1 for the tested setup | Must support the ESP32's **2.4 GHz** AP. Tested: Realtek **8811CU**, Windows alias `Wi-Fi 5`. The internal Qualcomm Wi-Fi remained connected to home internet. |
| ESP32 USB data cable | 1 | Correct connector for the board; data-capable for programming, also supplies probe power. |
| Target power cable/supply | 1 | Tested DevC was independently powered through USB. Supply the board through its normal power connector. |
| Short SWD jumper wires | 3 | D14/GPIO14 → SWDIO, D13/GPIO13 → SWCLK, GND → GND. Around 10 cm is a useful starting length. |
| Soldering iron, solder and headers/wire | As needed | Required for unsoldered pads/headers; existing fitted headers can use suitable jumpers. |

For this dual-adapter bench, plan for **three USB connections** if the PC powers
both boards and hosts the USB Wi-Fi adapter. A suitable powered hub or separate
board power supplies can reduce the PC port requirement. The dedicated USB
adapter is what lets the probe AP and normal internal-Wi-Fi internet coexist;
a single Wi-Fi interface can still join the AP for isolated offline debugging.

A multimeter for continuity/short checks is useful. A logic analyzer or scope is
optional if measuring actual SWCLK; no such wire-clock measurement was recorded
in these experiments. Fresh referee traffic requires a suitable input source,
but SWD flashing/debugging and inspection of stored variables work without one.
The benchmark's referee sender origin was not identified. The ESP32 itself
provides the SWD probe and Wi-Fi access point. Both boards were USB-powered with
their 3.3 V rails separate; the three-wire signal connection is shown next.

## 1. Solder and connect SWD

Use a classic **ESP32-WROOM / ESP32 DevKit (`esp32dev`), at least 4 MB flash**.
ESP32-S2, S3, C3 and C6 need other firmware builds. The tested target uses 3.3 V
logic. Switch both boards off while soldering and check for adjacent-pad shorts.

| ESP32 board label | GPIO | STM32F407 target |
|---|---:|---|
| **D14** | 14 | **SWDIO**, MCU PA13 |
| **D13** | 13 | **SWCLK**, MCU PA14 |
| **GND** | — | **GND** |
| 3V3 | — | Leave disconnected when both boards have their own USB power |

Solder headers or wires to these pads and keep the SWD leads short, preferably
around 10 cm. Connect the target's labelled SWD pads/header: ESP32 D13 does **not**
mean target PA13. RX2/TX2 are UART pins and are not used. Do not connect 5 V to
SWDIO or SWCLK or tie two independently powered 3.3 V rails together. This port
has no target-voltage sensing/level shifting and no working reset output.

For the robot bench, disconnect motors, launcher, actuators and actuator CAN.
The normal robot firmware starts its control tasks when continued past startup.

## 2. Flash the ESP32 probe

Install Python and the board's USB serial driver if Windows does not expose a
COM port (the tested board uses CP210x). Use a data-capable USB cable. Download
and extract the release bundle, or clone this repository and download the full
image into its `dist` directory. Replace `COM5` with your actual port:

```powershell
py -m pip install esptool==4.11.0
# Run inside the extracted release bundle:
py flash-esp32.py --port COM5 --image wireless-debug-esp32-v0.1.0-full.bin
```

In a source checkout, the same flasher is `scripts/flash-esp32.py`. An installed
PlatformIO Python can be used instead of `py` without downloading dependencies:

```powershell
& "$env:USERPROFILE/.platformio/penv/Scripts/python.exe" scripts/flash-esp32.py --port COM5 --image dist/v0.1.0/wireless-debug-esp32-v0.1.0-full.bin
```

The flasher checks the classic ESP32 ROM identity and at least 4 MB flash, writes
the **complete image at 0x0**, verifies the write and checks the boot AP name.
This provisioning replaces the bootloader, partition table, NVS area and old
application. It does not make a backup. Close serial monitors before flashing.
The application-only image belongs at **0x10000**, with the matching partition
layout; it is not a complete provisioning image.

Auto download/reset worked on the tested DevKit. If it stays at `Connecting`,
hold **BOOT**, tap **EN/RESET**, and release BOOT once esptool connects. After
programming, boot output at 115200 baud reports the AP name. Expected here:

```text
Access point "WirelessDebug-95D759" started on channel 1
```

The SSID is `WirelessDebug-<last three AP MAC bytes in uppercase hex>`, following
the serial bridge's stable per-device naming convention. It changes between
boards, not between resets. The fixed password is **`33013401`**.

## 3. Reserve the USB Wi-Fi adapter for the probe

Clone/open this source repository for the Windows setup script. Identify the
USB adapter with `Get-NetAdapter`; on the tested PC it is **Wi-Fi 5 / Realtek
8811CU**, while **Wi-Fi / Qualcomm** supplies normal internet.

```powershell
powershell -NoProfile -File scripts/configure-probe-wifi.ps1 -Ssid WirelessDebug-95D759 -InterfaceAlias 'Wi-Fi 5' -Exclusive
Find-NetRoute -RemoteIPAddress 192.168.4.1
Find-NetRoute -RemoteIPAddress 1.1.1.1
```

`-Exclusive` sets every other saved profile to **manual connection on that
adapter**, sets the probe to automatic, gives it priority 1 and disables network
switching. Profiles/passwords are retained. Other adapters are not changed.
Without the probe powered, the USB adapter should stay disconnected instead of
automatically joining home Wi-Fi. A deliberate manual home-network connection
is still possible. The profile-list parser requires English Windows and refuses
to change other profiles if it cannot recognize its own newly installed profile.

The script creates a WPA2-PSK **AES/CCMP** profile. An old profile that tries
AES-GCMP can fail even when the AP is visible. Re-running the script replaces
that probe profile. It contains the password above, not your home credentials.

Expected routing on this PC:

| Destination | Adapter | Source |
|---|---|---|
| `192.168.4.1:2345` GDB / `:19021` RTT | USB **Wi-Fi 5** | `192.168.4.2` |
| Internet | Internal **Wi-Fi** | `192.168.1.3` |

Windows chooses by destination route; VS Code needs no per-adapter option.
The probe's network must not overlap your home/VPN subnet. These are plain TCP
services, not HTTP endpoints. The ESP32 USB cable is only needed for power,
programming and probe boot logs; target flash/debug/RTT traffic uses Wi-Fi.

The release test held the ESP32 in reset for 12 seconds: the USB adapter stayed
disconnected, then automatically rejoined the probe about 13.2 seconds after
release. The internal adapter retained internet routing. See [network evidence](evidence/release-v0.1.0-wifi.json).

## 4. Install the robot project's VS Code setup

Install STM32CubeCLT (tested **1.22.0**, GNU Arm **14.3.1**) and VS Code. These
provide `arm-none-eabi-gcc`, GDB, CMake and Ninja. Install the extensions:

```powershell
code --install-extension marus25.cortex-debug
code --install-extension ms-vscode.cmake-tools
code --install-extension ms-vscode.cpptools
code --install-extension mcu-debug.rtos-views
code --install-extension mcu-debug.memory-view
```

The tested Cortex-Debug version is **1.12.1**. For an existing robot_firmware
checkout, copy the templates below from the wireless-debug repository:

```powershell
New-Item -ItemType Directory -Force ../robot_firmware/.vscode, ../robot_firmware/tools
Copy-Item integration/vscode/*.json ../robot_firmware/.vscode/
Copy-Item integration/tools/connect-wireless-probe.ps1 ../robot_firmware/tools/
code ../robot_firmware
```

Review existing IDE files before copying over them. Tool paths in `settings.json`
and `tasks.json` point to `C:/ST/STM32CubeCLT_1.22.0`; update for your installation.
Change `ProfileName` in `tools/connect-wireless-probe.ps1` for another probe's
SSID, or `InterfaceAlias` if Windows names its USB adapter differently.
The robot project needs its existing `Debug` CMake preset producing
`build/Debug/standard_bot_v5C.elf`. For another application, change the build task
and ELF path. Its ELF must contain debug symbols (`-g`) for source/variable views.

1. Open **the robot_firmware folder itself** in VS Code.
2. Open Run and Debug, select **Wireless: flash + debug robot (Debug)**, press F5.
3. The tasks configure/build Debug and check the USB-adapter route to the probe.
4. GDB scans SWD, attaches to target 1, programs the ELF, compares all loadable
   sections, software-resets, then stops at `main`.
5. Set source breakpoints, use F10/F11, inspect Watch/Variables/Call Stack and F5
   to continue. Use the reset control to software-reset back to `main`.

**Wireless: attach robot (matching Debug ELF)** attaches and halts without
building, programming or resetting. Use it only when the local ELF matches the
board. Ctrl+Shift+B builds only. Only one GDB client can own the probe at once.
Stopping a debug session may resume the target: do not assume it stays halted.

The connection task uses `${env:SystemRoot}/System32/WindowsPowerShell/v1.0/powershell.exe`
explicitly. A bare `powershell.exe` can be resolved relative to the project by
VS Code when its task environment cannot locate Windows utilities on PATH.

Both reset/restart overrides use `starti`, because this port's generic
`monitor reset` cannot drive NRST. The default OpenOCD `monitor reset halt` and
`monitor halt` startup commands are replaced. SWO, automatic RTT decoding and
extra live-watch GDB connections are disabled. The probe exposes the core as a
single GDB thread. The host-side RTOS Views extension can decode FreeRTOS task
lists from target RAM and ELF symbols, as shown below.

### Basic debug panels and watches

The optional local VS Code helper restores Variables, Watch, Call Stack,
Breakpoints and Debug Console, and hides empty views from other probe backends.
It pauses the active wireless Cortex-Debug session and seeds twelve validated
watches: CPU clock, RTOS ticks/task count/free heap/current task name, the robot,
power and game referee structs, referee receive counters, PC and SP. Structs and
arrays can be expanded in Watch. F5 resumes; pause again to refresh values.
It does not flash, reset or start another GDB client.

Install `wireless-debug-workbench-0.1.1.vsix` from the release, or build it locally
using Python's standard library:

```powershell
python scripts/package-vscode-panels.py
code --install-extension dist/wireless-debug-workbench-0.1.1.vsix
```

With the wireless debug session active, run **Wireless Debug: Set Up Basic Panels
and Watches** from Ctrl+Shift+P. It also performs this setup once on first
activation in the robot project. Watches/layout persist in VS Code; the helper
sets automatic opening on a debug break, inline values and a floating toolbar.
The local diagnostic report is `.vscode/wireless-debug-panels-status.json`.
These are ordinary paused GDB watches. Empty Cortex Live Watch/STM32Cube panels
are not continuous RTT viewers; reopen those views separately for another probe
workflow if needed.

### Reproduce the final VS Code layout

1. Start **Wireless: flash + debug robot (Debug)** with F5, or use the matching-ELF
   attach profile for firmware already on the board.
2. On the standalone bench, continue past `main` long enough for FreeRTOS and the
   application tasks to initialize, then click **Pause** in the debug toolbar.
   Before scheduler startup, task lists and application counters may be empty.
3. Press Ctrl+Shift+P and run **Wireless Debug: Set Up Basic Panels and Watches**.
   This restores the basic panels and saves the twelve watches described above.
   Expand `ref_robot_data`, `ref_power_data` and `ref_game_state` in Watch to
   inspect individual fields. Variables also exposes globals and frame locals.
4. Run **RTOS Views: Toggle RTOS Panel** from Ctrl+Shift+P. Select the **xRTOS**
   tab in the bottom panel (some versions label it **RTOS**). With the target
   paused and the matching debug ELF loaded, the extension detects FreeRTOS and
   displays its task table. The screenshot used RTOS Views **0.0.18** with its
   default `mcu-debug.rtos-views.showRTOS` setting enabled.
5. Keep **Variables**, **Watch** and **Call Stack** on the left, source code in
   the center, and **xRTOS** below the source. **Debug Console** shows GDB/flash
   output; **MEMORY** is available for memory inspection. Expand or resize the
   panels as needed; VS Code saves this workspace layout.
6. Use F9 for a breakpoint, F10 to step over, F11 to step into, Shift+F11 to step
   out and F5 to continue. Pause again to refresh the ordinary variable and RTOS
   views. For continuous telemetry while the MCU runs, use the RTT data path.

![Final VS Code wireless debugging setup with Variables, Watch, Call Stack, source-level debugging and the FreeRTOS task table](docs/images/vscode-final-debug-setup.png)

The supplied screenshot shows the real F407 session paused in the FreeRTOS idle
task, a **168 MHz** clock, **13 tasks**, **25,944 bytes** of free RTOS heap and
referee receive counters. The task table's **RUNNING** label identifies the task
that was active when the CPU halted; the debugger is still paused. Fields shown
as `???` are unavailable in this view/build and are not measured stack sizes or
runtime percentages. This host-decoded table is separate from native GDB thread
enumeration and does not require adding a target-side debug agent.

## 5. Command-line debugging

Build as usual; the entire ELF stays on the PC. No ST-Link/OpenOCD process is
needed because the ESP32 itself provides the GDB server:

```powershell
cmake --preset Debug
cmake --build --preset Debug --parallel 4
arm-none-eabi-gdb build/Debug/standard_bot_v5C.elf
```

```gdb
set remotetimeout 60
set mem inaccessible-by-default off
target extended-remote 192.168.4.1:2345
monitor rtt disable
monitor frequency 4000000
monitor swd_scan
attach 1
load
compare-sections
starti
break main
continue
```

Omit `load`, `compare-sections` and the reset/run commands to inspect existing
firmware. `load` writes the target flash; `attach` halts it. The frequency value
is a software timing limit, not a measured SWCLK rate. Use `print`, `watch`,
`info registers`, `backtrace` and `x/16wx ADDRESS` normally. RTT is optional and
needs an emitter in the target firmware; GDB debugging needs no SEGGER code on
the target. The normal robot Debug image has no benchmark RTT emitter.

The memory-access setting permits deliberate peripheral/system-register reads
outside the probe's advertised flash/RAM map, including the Cortex-M CPUID.

## 6. RTT and measured limits

The probe exposes raw RTT **up-channel 1** at `192.168.4.1:19021`. It buffers up
to 64 KiB on the ESP32 and applies backpressure. A connected GDB session with
RTT enabled and the target running is currently required for polling:

```gdb
monitor rtt channel 1
monitor rtt poll 1 1 100
monitor rtt enable
continue
```

Use a second Python TCP client for the raw binary stream. `monitor rtt_transport`
reports buffering/stalls; `monitor rtt status` reports discovery. Do not use
Cortex-Debug's J-Link/OpenOCD RTT startup commands with this external backend.
The target-side test presets and [integration patch](integration/robot-firmware-rtt.patch)
are optional. They use a sibling robot source checkout at the base commit in
[the manifest](integration/robot-firmware-bench.json); the full robot source and
its toolchain are not bundled here.

The earlier optimized F407 bench measured about **195 KiB/s** total for 64-byte
variable frames with a 1 KiB target ring; a 60-second **112,000 B/s offered** run
had zero rejected/missing frames. Bulk padding traffic reached about 268 KiB/s.
These are standalone-bench results, not guaranteed robot-load throughput. The
actual SWCLK was not measured. RTT polling still shares the serialized GDB/SWD
task; a separate task handles TCP sending. See [full results](docs/optimized-rtt-2026-12-28.md).

The release's paced smoke test delivered **2,500/2,500 records at 32,000 B/s**
with zero target rejection, missing records or CRC errors. A separate 112,000 B/s
offered test encountered a long delivery stall: the target skipped 1,251 offers
when buffers filled, and all 16,249 accepted records arrived intact. Nonblocking
SKIP mode preserves target execution by dropping offers when capacity is
exhausted; buffering does not guarantee loss-free operation at every offered rate.

## Experiments and key performance indicators

The experiment history covers the initial isolated mock, real SEGGER/BMD
local-memory tests, physical F407 sweeps, saturated transfers, buffer-size and
polling changes, fixed-rate soaks, deliberate PC read stalls, release regression,
Wi-Fi recovery, offline/native tests and graphical debugger setup. The detailed
records include failures and intermediate results, not just the final maximum.

| Representative experiment | Offered / accepted / received records | Target rejections | Record / value KiB/s | Result |
|---|---:|---:|---:|---|
| Baseline 1 KiB every 100 ms, 60 s | 600 / 600 / 600 | 0 | 10.01 / N/R | No recorded loss |
| Baseline bulk, 40 MHz software request, 60 s | 600 / 128 / 128 | 472 | 16.72 / N/R | Accepted data intact; offered load exceeded capacity |
| Baseline bulk, 8 MHz software request, 15 s | 150 / 32 / 17 | 118 | Excluded / N/R | **TCP closed: 15 accepted frames missing, 640 trailing bytes** |
| V4 1 KiB ring, saturated 64-byte records, 60 s | 960,000 / 187,486 / 187,486 | 772,514 | 195.34 / 146.51 | Peak small-target result; heavy intentional overload |
| V4 32 KiB ring, bulk padding frames, 15 s | 750 / 505 / 505 | 245 | 268.42 / N/R | Peak bulk transfer; padding is not useful variable payload |
| V4 fixed 112,000 B/s, 1 KiB ring, 60 s | 105,000 / 105,000 / 105,000 | 0 | 109.37 / 82.03 | Zero-rejection measured operating point; producer elapsed 0.84% |
| V4 96,000 B/s plus 2-s PC read pause | 30,000 / 28,199 / 28,199 | 1,801 | 88.11 / 66.08 | Staging filled to 65,536 B; all accepted data retained |
| Release 112,000 B/s, 10 s | 17,500 / 16,249 / 16,249 | 1,251 | 101.52 / 76.14 | Did not reproduce the earlier zero-rejection result |
| Release 32,000 B/s, 5 s | 2,500 / 2,500 / 2,500 | 0 | 31.24 / 23.43 | Paced regression passed |

There is no measured SWCLK value for these runs. High software frequency
requests remove inserted delays. Record rate includes protocol overhead; value
rate counts the twelve 32-bit values in a lean record. Bulk padding results
cannot be described as variable-only throughput. The 921600-baud/8-N-1 UART
reference is a **calculated 90 KiB/s byte capacity**, not a measured A/B test.

Final lean target footprint was **553 B retained SEGGER flash**, **128 B of
SEGGER state/console RAM**, plus the selected ring and **64 B** record: **448 B**,
**704 B** or **1,216 B** stream RAM for 256/512/1024-byte rings. Benchmark
counters, its 1 KiB task stack/TCB, producer code and shared library code are
additional. ESP32 staging is **64 KiB**; its high-water/minimum-heap counters are
since boot. Maximum host interarrival gaps are not one-way latency measurements.

Other retained failures include initial ESP32 boot mode `0x13`, a mock sender
that initially sent no records, an offline Windows command-length failure,
**1 failed native test out of 17** before the final 18-check pass, the smoke
collector's WinError 10038, missing ELF type information, wrong GDB reset/memory
defaults, Wi-Fi/profile and VS Code task-launch errors, and initial UI/harness
failures. The [failure ledger](docs/experiment-failures.md) records the diagnostic,
available KPI, fix and evidence for each, including where a complete failed-run
trace was not retained. Earlier loss-free rates are not guarantees: the release
high-rate trial is kept alongside its worse result.

<!-- EXPERIMENTS_START -->
<!-- Generated by scripts/document-experiments.py; do not hand-edit this block. -->

All **32 retained physical transfer runs**, including the collector/socket failures, are listed below. **OVERLOAD** means accepted data arrived intact but target offers were skipped; **FAIL** means the stored result includes a collector/transport/integrity error. A failed run does not qualify as a throughput maximum. N/R means not recorded.

<details>
<summary>Every retained physical transfer result, including intermediate variants and failures</summary>

| Run / raw JSON | Experiment | Producer s (phases x each) | Offered | Accepted | Received | Target rejected | Record KiB/s | Value KiB/s | Outcome |
|---|---|---|---|---|---|---|---|---|---|
| [R01](evidence/optimized-lean512-1mhz.json) | optimized-lean512-1mhz | 1 x 5 | 80,000 | 2,170 | 2,170 | 77,830 | 27.207 | 20.405 | OVERLOAD |
| [R02](evidence/optimized-lean512-4mhz.json) | optimized-lean512-4mhz | 1 x 15 | 240,000 | 11,340 | 11,340 | 228,660 | 47.247 | 35.435 | OVERLOAD |
| [R03](evidence/optimized-lean512-maxclock.json) | optimized-lean512-maxclock | 1 x 15 | 240,000 | 16,373 | 16,373 | 223,627 | 68.216 | 51.162 | OVERLOAD |
| [R04](evidence/optimized-v2-lean1k-maxclock.json) | optimized-v2-lean1k-maxclock | 1 x 15 | 240,000 | 22,905 | 22,905 | 217,095 | 95.527 | 71.645 | OVERLOAD |
| [R05](evidence/optimized-v3-large-ring-maxclock.json) | optimized-v3-large-ring-maxclock | 1 x 15 | 750 | 396 | 396 | 354 | 210.038 | N/R | OVERLOAD |
| [R06](evidence/optimized-v3-lean1k-128kbps-60s.json) | optimized-v3-lean1k-128kbps-60s | 1 x 60 | 120,000 | 115,678 | 115,678 | 4,322 | 120.528 | 90.396 | OVERLOAD |
| [R07](evidence/optimized-v3-lean1k-60s.json) | optimized-v3-lean1k-60s | 1 x 60 | 960,000 | 150,387 | 150,387 | 809,613 | 156.651 | 117.488 | OVERLOAD |
| [R08](evidence/optimized-v3-lean256-maxclock.json) | optimized-v3-lean256-maxclock | 1 x 15 | 240,000 | 17,840 | 17,840 | 222,160 | 74.403 | 55.802 | OVERLOAD |
| [R09](evidence/optimized-v3-lean512-96kbps-60s.json) | optimized-v3-lean512-96kbps-60s | 1 x 60 | 90,000 | 81,270 | 81,270 | 8,730 | 84.631 | 63.473 | OVERLOAD |
| [R10](evidence/optimized-v3-lean512-maxclock.json) | optimized-v3-lean512-maxclock | 1 x 15 | 240,000 | 27,858 | 27,858 | 212,142 | 116.067 | 87.050 | OVERLOAD |
| [R11](evidence/optimized-v4-large-ring-maxclock.json) | optimized-v4-large-ring-maxclock | 1 x 15 | 750 | 505 | 505 | 245 | 268.421 | N/R | OVERLOAD |
| [R12](evidence/optimized-v4-lean1k-112000Bps-poll1-60s.json) | optimized-v4-lean1k-112000Bps-poll1-60s | 1 x 60 | 105,000 | 105,000 | 105,000 | 0 | 109.368 | 82.026 | CLEAN |
| [R13](evidence/optimized-v4-lean1k-128000Bps-poll1-60s.json) | optimized-v4-lean1k-128000Bps-poll1-60s | 1 x 60 | 120,000 | 119,957 | 119,957 | 43 | 124.953 | 93.715 | OVERLOAD |
| [R14](evidence/optimized-v4-lean1k-128kbps-60s.json) | optimized-v4-lean1k-128kbps-60s | 1 x 60 | 120,000 | 119,940 | 119,940 | 60 | 124.935 | 93.702 | OVERLOAD |
| [R15](evidence/optimized-v4-lean1k-60s.json) | optimized-v4-lean1k-60s | 1 x 60 | 960,000 | 187,486 | 187,486 | 772,514 | 195.343 | 146.508 | OVERLOAD |
| [R16](evidence/optimized-v4-lean1k-maxclock.json) | optimized-v4-lean1k-maxclock | 1 x 15 | 240,000 | 46,690 | 46,690 | 193,310 | 194.529 | 145.897 | OVERLOAD |
| [R17](evidence/optimized-v4-lean1k-pause-backpressure.json) | optimized-v4-lean1k-pause-backpressure | 1 x 20 | 30,000 | 28,199 | 28,199 | 1,801 | 88.113 | 66.085 | OVERLOAD |
| [R18](evidence/optimized-v4-lean1k-pause-buffered.json) | optimized-v4-lean1k-pause-buffered | 1 x 20 | 10,000 | 10,000 | 10,000 | 0 | 31.247 | 23.435 | CLEAN |
| [R19](evidence/optimized-v4-lean256-maxclock.json) | optimized-v4-lean256-maxclock | 1 x 15 | 240,000 | 19,909 | 19,909 | 220,091 | 82.949 | 62.211 | OVERLOAD |
| [R20](evidence/optimized-v4-lean512-96000Bps-60s.json) | optimized-v4-lean512-96000Bps-60s | 1 x 60 | 90,000 | 85,793 | 85,793 | 4,207 | 89.389 | 67.041 | OVERLOAD |
| [R21](evidence/optimized-v4-lean512-96000Bps-poll1-60s.json) | optimized-v4-lean512-96000Bps-poll1-60s | 1 x 60 | 90,000 | 87,586 | 87,586 | 2,414 | 91.210 | 68.407 | OVERLOAD |
| [R22](evidence/optimized-v4-lean512-maxclock.json) | optimized-v4-lean512-maxclock | 1 x 15 | 240,000 | 33,418 | 33,418 | 206,582 | 139.381 | 104.536 | OVERLOAD |
| [R23](evidence/release-v0.1.0-f407-rtt-paced.json) | release-v0.1.0-f407-rtt-paced | 1 x 5 | 2,500 | 2,500 | 2,500 | 0 | 31.238 | 23.428 | CLEAN |
| [R24](evidence/release-v0.1.0-f407-rtt.json) | release-v0.1.0-f407-rtt | 1 x 10 | 17,500 | 16,249 | 16,249 | 1,251 | 101.516 | 76.137 | OVERLOAD |
| [R25](evidence/robot-rtt-100khz.json) | robot-rtt-100khz | 7 x 10 | 700 | 365 | 365 | 335 | 2.346 | N/R | OVERLOAD |
| [R26](evidence/robot-rtt-1mhz.json) | robot-rtt-1mhz | 7 x 10 | 700 | 516 | 516 | 184 | 6.849 | N/R | OVERLOAD |
| [R27](evidence/robot-rtt-max-2mhz.json) | robot-rtt-max-2mhz | 1 x 15 | 150 | 27 | 27 | 123 | 12.902 | N/R | OVERLOAD |
| [R28](evidence/robot-rtt-max-40mhz.json) | robot-rtt-max-40mhz | 1 x 60 | 600 | 128 | 128 | 472 | 16.717 | N/R | OVERLOAD |
| [R29](evidence/robot-rtt-max-4mhz.json) | robot-rtt-max-4mhz | 1 x 15 | 150 | 30 | 30 | 120 | 14.721 | N/R | OVERLOAD |
| [R30](evidence/robot-rtt-max-8mhz.json) | robot-rtt-max-8mhz | 1 x 15 | 150 | 32 | 17 | 118 | excluded | N/R | FAIL |
| [R31](evidence/robot-rtt-smoke.json) | robot-rtt-smoke | 7 x 1 | 70 | 52 | 52 | 18 | excluded | N/R | FAIL |
| [R32](evidence/robot-rtt-soak-1kb.json) | robot-rtt-soak-1kb | 1 x 60 | 600 | 600 | 600 | 0 | 10.007 | N/R | CLEAN |

</details>

The [complete KPI ledger](docs/experiments.md) adds exact SWD/poll/batch settings, per-phase timing, payload rates, rejection/delivery percentages, CRC/padding/duplicate/partial/socket errors, backlog, producer cost, stack headroom, ESP32 staging/stall/heap counters, flash rates and source identities. It also includes all local-memory/mock radio, hardware, build, debugger and Wi-Fi checks. The [failure ledger](docs/experiment-failures.md) documents incomplete/setup attempts and fixes; [machine-readable results](evidence/experiments-index.json) classify every source JSON.
<!-- EXPERIMENTS_END -->

## 7. Actual release bring-up logs

The release's [ESP32 flash/boot transcript](docs/logs/v0.1.0-esp32-flash.txt),
[Cortex-Debug GDB transcript](docs/logs/v0.1.0-vscode-gdb.txt) and
[validation summary](evidence/release-v0.1.0.json) record the exact images and
physical-board checks. Full flash transcripts are included below. Earlier bandwidth evidence remains under `evidence/`.

<details>
<summary>Complete ESP32 provisioning and boot transcript</summary>

```text
IMAGE SHA256 cc48dc86cdb4e302a266f786feefc5782541c59160ac9a5bdc691ba791d4fc33
> <USERPROFILE>\.platformio\penv\Scripts\python.exe <USERPROFILE>\.platformio\packages\tool-esptoolpy\esptool.py --chip esp32 --port COM5 --baud 460800 flash_id
esptool.py v4.11.0
Serial port COM5
Connecting....
Chip is ESP32-D0WD-V3 (revision v3.1)
Features: WiFi, BT, Dual Core, 240MHz, VRef calibration in efuse, Coding Scheme None
Crystal is 40MHz
MAC: 38:18:2b:95:d7:58
Uploading stub...
Running stub...
Stub running...
Changing baud rate to 460800
Changed.
Manufacturer: 5e
Device: 4016
Detected flash size: 4MB
Flash voltage set by a strapping pin to 3.3V
Hard resetting via RTS pin...
> <USERPROFILE>\.platformio\penv\Scripts\python.exe <USERPROFILE>\.platformio\packages\tool-esptoolpy\esptool.py --chip esp32 --port COM5 --baud 460800 write_flash --flash_mode dio --flash_freq 40m --flash_size 4MB 0x0 <WIRELESS_DEBUG>\dist\v0.1.0\wireless-debug-esp32-v0.1.0-full.bin
esptool.py v4.11.0
Serial port COM5
Connecting....
Chip is ESP32-D0WD-V3 (revision v3.1)
Features: WiFi, BT, Dual Core, 240MHz, VRef calibration in efuse, Coding Scheme None
Crystal is 40MHz
MAC: 38:18:2b:95:d7:58
Uploading stub...
Running stub...
Stub running...
Changing baud rate to 460800
Changed.
Configuring flash size...
Flash will be erased from 0x00000000 to 0x000fcfff...
Compressed 1032704 bytes to 649595...
Writing at 0x00000000... (2 %)
Writing at 0x000074c1... (5 %)
Writing at 0x00019ba4... (7 %)
Writing at 0x0002442e... (10 %)
Writing at 0x0002f737... (12 %)
Writing at 0x00039be0... (15 %)
Writing at 0x0003fe35... (17 %)
Writing at 0x00045e33... (20 %)
Writing at 0x0004b33e... (22 %)
Writing at 0x000508a6... (25 %)
Writing at 0x00055f93... (27 %)
Writing at 0x0005b5f5... (30 %)
Writing at 0x00060bb5... (32 %)
Writing at 0x00066526... (35 %)
Writing at 0x0006bcee... (37 %)
Writing at 0x0007178d... (40 %)
Writing at 0x00076f18... (42 %)
Writing at 0x0007c0c3... (45 %)
Writing at 0x000813df... (47 %)
Writing at 0x00086703... (50 %)
Writing at 0x0008be85... (52 %)
Writing at 0x00090ffe... (55 %)
Writing at 0x00096112... (57 %)
Writing at 0x0009b6cd... (60 %)
Writing at 0x000a0fcf... (62 %)
Writing at 0x000a6865... (65 %)
Writing at 0x000abd27... (67 %)
Writing at 0x000b116a... (70 %)
Writing at 0x000b7060... (72 %)
Writing at 0x000bc912... (75 %)
Writing at 0x000c21c8... (77 %)
Writing at 0x000c7b12... (80 %)
Writing at 0x000cd833... (82 %)
Writing at 0x000d70aa... (85 %)
Writing at 0x000dc8c0... (87 %)
Writing at 0x000e2223... (90 %)
Writing at 0x000e7af4... (92 %)
Writing at 0x000ed6c2... (95 %)
Writing at 0x000f346e... (97 %)
Writing at 0x000f8778... (100 %)
Wrote 1032704 bytes (649595 compressed) at 0x00000000 in 16.7 seconds (effective 495.8 kbit/s)...
Hash of data verified.

Leaving...
Hard resetting via RTS pin...
--- USB boot log ---
ets Jul 29 2019 12:21:46



rst:0x1 (POWERON_RESET),boot:0x13 (SPI_FAST_FLASH_BOOT)

configsip: 0, SPIWP:0xee

clk_drv:0x00,q_drv:0x00,d_drv:0x00,cs0_drv:0x00,hd_drv:0x00,wp_drv:0x00

mode:DIO, clock div:2

load:0x3fff0030,len:6280

load:0x40078000,len:15864

load:0x40080400,len:3920

entry 0x4008063c

I (27) boot: ESP-IDF 5.5.3 2nd stage bootloader

I (27) boot: compile time Dec 28 2026 00:08:44

I (28) boot: Multicore bootloader

I (29) boot: chip revision: v3.1

I (31) boot.esp32: SPI Speed      : 40MHz

I (35) boot.esp32: SPI Mode       : DIO

I (39) boot.esp32: SPI Flash Size : 4MB

I (42) boot: Enabling RNG early entropy source...

I (47) boot: Partition Table:

I (49) boot: ## Label            Usage          Type ST Offset   Length

I (56) boot:  0 nvs              WiFi data        01 02 00009000 00006000

I (62) boot:  1 phy_init         RF data          01 01 0000f000 00001000

I (69) boot:  2 factory          factory app      00 00 00010000 00177000

I (75) boot: End of partition table

I (79) esp_image: segment 0: paddr=00010020 vaddr=3f400020 size=26fc8h (159688) map

I (141) esp_image: segment 1: paddr=00036ff0 vaddr=3ffb0000 size=043b4h ( 17332) load

I (147) esp_image: segment 2: paddr=0003b3ac vaddr=40080000 size=04c6ch ( 19564) load

I (155) esp_image: segment 3: paddr=00040020 vaddr=400d0020 size=a9fech (696300) map

I (393) esp_image: segment 4: paddr=000ea014 vaddr=40084c6c size=12198h ( 74136) load

I (422) esp_image: segment 5: paddr=000fc1b4 vaddr=50000000 size=00020h (    32) load

I (434) boot: Loaded app from partition at offset 0x10000

I (434) boot: Disabling RNG early entropy source...

I (445) cpu_start: Multicore app

I (453) cpu_start: GPIO 3 and 1 are used as console UART I/O pins

I (453) cpu_start: Pro cpu start user code

I (453) cpu_start: cpu freq: 240000000 Hz

I (455) app_init: Application information:

I (459) app_init: Project name:     wireless_debug_blackmagic

I (464) app_init: App version:      0.1.0

I (468) app_init: Compile time:     Dec 28 2026 04:41:36

I (473) app_init: ELF file SHA256:  1ddf7756a...

I (478) app_init: ESP-IDF:          5.5.3

I (481) efuse_init: Min chip rev:     v0.0

I (485) efuse_init: Max chip rev:     v3.99

I (489) efuse_init: Chip rev:         v3.1

I (493) heap_init: Initializing. RAM available for dynamic allocation:

I (499) heap_init: At 3FFAE6E0 len 00001920 (6 KiB): DRAM

I (504) heap_init: At 3FFCB618 len 000149E8 (82 KiB): DRAM

I (509) heap_init: At 3FFE0440 len 00003AE0 (14 KiB): D/IRAM

I (515) heap_init: At 3FFE4350 len 0001BCB0 (111 KiB): D/IRAM

I (520) heap_init: At 40096E04 len 000091FC (36 KiB): IRAM

I (527) spi_flash: detected chip: generic

I (529) spi_flash: flash io: dio

I (533) main_task: Started on CPU0

I (536) main_task: Calling app_main()

I (539) blackmagic: Probe and RGB pins floating before Wi-Fi startup

I (557) wifi:wifi driver task: 3ffd3448, prio:23, stack:6656, core=0

I (561) wifi:wifi firmware version: 4df78f2

I (562) wifi:wifi certification version: v7.0

I (562) wifi:config NVS flash: enabled

I (564) wifi:config nano formatting: disabled

I (568) wifi:Init data frame dynamic rx buffer num: 32

I (573) wifi:Init static rx mgmt buffer num: 5

I (577) wifi:Init management short buffer num: 32

I (581) wifi:Init dynamic tx buffer num: 32

I (586) wifi:Init static rx buffer size: 1600

I (590) wifi:Init static rx buffer num: 10

I (593) wifi:Init dynamic rx buffer num: 32

I (598) wifi_init: rx ba win: 6

I (600) wifi_init: accept mbox: 6

I (603) wifi_init: tcpip mbox: 32

I (606) wifi_init: udp mbox: 6

I (609) wifi_init: tcp mbox: 6

I (612) wifi_init: tcp tx win: 5760

I (615) wifi_init: tcp rx win: 5760

I (618) wifi_init: tcp mss: 1440

I (621) wifi_init: WiFi IRAM OP enabled

I (625) wifi_init: WiFi RX IRAM OP enabled

I (798) phy_init: phy_version 4863,a3a4459,Oct 28 2025,14:30:06

W (799) phy_init: failed to load RF calibration data (0x1102), falling back to full calibration

I (869) phy_init: Saving new calibration data due to checksum failure or outdated calibration data, mode(2)

I (879) wifi:mode : softAP (38:18:2b:95:d7:59)

I (883) wifi:Total power save buffer number: 16

I (884) wifi:Init max length of beacon: 752/752

I (885) wifi:Init max length of beacon: 752/752

I (889) esp_netif_lwip: DHCP server started on interface WIFI_AP_DEF with IP: 192.168.4.1

I (895) wifi: Access point "WirelessDebug-95D759" started on channel 1

I (903) wd_rtt: Channel 1 TCP 19021, 64 KiB staging, backpressure enabled

I (904) gdb_if: Listening on TCP port 2345

I (905) blackmagic: GDB: target extended-remote 192.168.4.1:2345


PASS: flash verified; AP WirelessDebug-95D759; password 33013401; GDB 192.168.4.1:2345; RTT :19021
```
</details>

<details>
<summary>GDB flash, verify, debug, reset and attach transcript</summary>

```text
Workstation directory prefixes are normalized; command output is otherwise retained.

=== FLASH / VERIFY / BREAKPOINT / STEP / WATCH / RESET ===
Cortex-Debug: VSCode debugger extension version 1.12.1 git(652d042). Usage info: https://github.com/Marus/cortex-debug#usage(GDB/MI) 1-gdb-version
(GDB/MI) 2-gdb-set mi-async on
(GDB/MI) 3-interpreter-exec console "set print demangle on"
(GDB/MI) 4-interpreter-exec console "set print asm-demangle on"
(GDB/MI) 5-enable-pretty-printing
(GDB/MI) 6-interpreter-exec console "source <USERPROFILE>/.vscode/extensions/marus25.cortex-debug-1.12.1/support/gdbsupport.init"
(GDB/MI) 7-interpreter-exec console "source <USERPROFILE>/.vscode/extensions/marus25.cortex-debug-1.12.1/support/gdb-swo.init"
(GDB/MI) 8-interpreter-exec console "set output-radix 0xa"
Output radix now set to decimal 10, hex a, octal 12.
(GDB/MI) 9-interpreter-exec console "set input-radix 0xa"
Input radix now set to decimal 10, hex a, octal 12.
(GDB/MI) 10-file-exec-and-symbols "<ROBOT_FIRMWARE>/build/Debug/standard_bot_v5C.elf"
(GDB/MI) 11-target-select extended-remote 192.168.4.1:2345
(GDB/MI) 12-interpreter-exec console "set remotetimeout 60"
(GDB/MI) 13-interpreter-exec console "set mem inaccessible-by-default off"
(GDB/MI) 14-interpreter-exec console "monitor rtt disable"
(GDB/MI) 15-interpreter-exec console "monitor frequency 4000000"
Debug iface frequency set to 4000000Hz
(GDB/MI) 16-interpreter-exec console "monitor swd_scan"
Target voltage: Unknown
Available Targets:
No. Att Driver
 1      STM32F40x M4
(GDB/MI) 17-interpreter-exec console "attach 1"
Attaching to program: <ROBOT_FIRMWARE>\build\Debug\standard_bot_v5C.elf, Remote target
0x0800f416 in prvCheckTasksWaitingTermination () at <ROBOT_FIRMWARE>/Middlewares/Third_Party/FreeRTOS/Source/tasks.c:3640
3640	{
Program stopped, probably due to a reset and/or halt issued by debugger
(GDB/MI) 18-interpreter-exec console "load"
Loading section .isr_vector, size 0x188 lma 0x8000000
Loading section .text, size 0x260dc lma 0x8000190
Loading section .rodata, size 0x166c lma 0x8026270
Loading section .ARM, size 0x8 lma 0x80278dc
Loading section .init_array, size 0x4 lma 0x80278e4
Loading section .fini_array, size 0x4 lma 0x80278e8
Loading section .data, size 0x2fc lma 0x80278ec
Start address 0x08013790, load size 162780
Transfer rate: 12 KB/sec, 930 bytes/write.
(GDB/MI) 19-interpreter-exec console "compare-sections"
Section .isr_vector, range 0x8000000 -- 0x8000188: matched.
Section .text, range 0x8000190 -- 0x802626c: matched.
Section .rodata, range 0x8026270 -- 0x80278dc: matched.
Section .ARM, range 0x80278dc -- 0x80278e4: matched.
Section .init_array, range 0x80278e4 -- 0x80278e8: matched.
Section .fini_array, range 0x80278e8 -- 0x80278ec: matched.
Section .data, range 0x80278ec -- 0x8027be8: matched.
(GDB/MI) 20-interpreter-exec console "starti"
The program being debugged has been started already.
Start it from the beginning?
(y or n) [answered Y; input not from terminal]
Starting program: <ROBOT_FIRMWARE>\build\Debug\standard_bot_v5C.elf

Program
 stopped.
Reset_Handler () at <ROBOT_FIRMWARE>/Core/Startup\startup_stm32f407ighx.s:63
63	 	Reset_Handler:    ldr   sp, =_estack     /* set stack pointer */
(GDB/MI) 21-stack-list-frames --thread 1 0 999
(GDB/MI) 22-break-insert -t --function main
Note: automatically using hardware breakpoints for read-only addresses.
(GDB/MI) 23-stack-list-frames --thread 1 0 999
(GDB/MI) 24-exec-continue --all

Temporary breakpoint 1, main () at <ROBOT_FIRMWARE>/Core/Src/main.c:88
88	  HAL_Init();
(GDB/MI) 25-stack-list-frames --thread 1 0 999
(GDB/MI) 26-data-read-memory-bytes "0xe000ed00" 4
(DAP result) {"seq": 227, "type": "response", "request_seq": 9, "command": "readMemory", "success": true, "body": {"address": "0xe000ed00", "data": "QcIPQQ=="}}
(GDB/MI) 27-break-insert "<ROBOT_FIRMWARE>\\Core\\Src\\main.c:95"
(DAP result) {"seq": 230, "type": "response", "request_seq": 10, "command": "setBreakpoints", "success": true, "body": {"breakpoints": [{"line": 95, "id": 2, "instructionReference": "0x0801180c", "verified": true}]}}
(GDB/MI) 28-exec-continue --thread 1

Breakpoint 2, main () at <ROBOT_FIRMWARE>/Core/Src/main.c:95
95	  SystemClock_Config();
(GDB/MI) 29-stack-list-frames --thread 1 0 999
(GDB/MI) 30-exec-next --thread 1
(DAP result) {"seq": 259, "type": "response", "request_seq": 14, "command": "next", "success": true}
(GDB/MI) 31-stack-list-frames --thread 1 0 999
(GDB/MI) 32-var-create --thread 1 --frame 0 watch_674ac0f0d303bf80c08f746af0f6530128818a7fb19bea0336954986f90fe35d @ "SystemCoreClock"
(DAP result) {"seq": 272, "type": "response", "request_seq": 19, "command": "evaluate", "success": true, "body": {"result": "168000000", "type": "uint32_t", "presentationHint": {}, "variablesReference": 0}}
(GDB/MI) 33-break-delete 2
(DAP result) {"seq": 275, "type": "response", "request_seq": 20, "command": "setBreakpoints", "success": true, "body": {"breakpoints": []}}
(GDB/MI) 34-interpreter-exec console "starti"
The program being debugged has been started already.
Start it from the beginning?
(y or n) [answered Y; input not from terminal]
Starting program: <ROBOT_FIRMWARE>\build\Debug\standard_bot_v5C.elf
(GDB/MI) 35-break-insert -t --function main

Program
 stopped.
Reset_Handler () at <ROBOT_FIRMWARE>/Core/Startup\startup_stm32f407ighx.s:63
63	 	Reset_Handler:    ldr   sp, =_estack     /* set stack pointer */
(GDB/MI) 36-stack-list-frames --thread 1 0 999
(GDB/MI) 37-exec-continue --all

Temporary breakpoint 3, main () at <ROBOT_FIRMWARE>/Core/Src/main.c:88
88	  HAL_Init();
(GDB/MI) 38-stack-list-frames --thread 1 0 999
(GDB/MI) 39-break-delete
(GDB/MI) 40-target-detach
[Inferior 1 (Remote target) detached]
(GDB/MI) 41-target-disconnect
GDB session ended. exit-code: 0
(DAP result) {"seq": 349, "type": "response", "request_seq": 26, "command": "disconnect", "success": true}
=== ATTACH WITHOUT FLASH / RESET ===
Cortex-Debug: VSCode debugger extension version 1.12.1 git(652d042). Usage info: https://github.com/Marus/cortex-debug#usage(GDB/MI) 1-gdb-version
(GDB/MI) 2-gdb-set mi-async on
(GDB/MI) 3-interpreter-exec console "set print demangle on"
(GDB/MI) 4-interpreter-exec console "set print asm-demangle on"
(GDB/MI) 5-enable-pretty-printing
(GDB/MI) 6-interpreter-exec console "source <USERPROFILE>/.vscode/extensions/marus25.cortex-debug-1.12.1/support/gdbsupport.init"
(GDB/MI) 7-interpreter-exec console "source <USERPROFILE>/.vscode/extensions/marus25.cortex-debug-1.12.1/support/gdb-swo.init"
(GDB/MI) 8-interpreter-exec console "set output-radix 0xa"
Output radix now set to decimal 10, hex a, octal 12.
(GDB/MI) 9-interpreter-exec console "set input-radix 0xa"
Input radix now set to decimal 10, hex a, octal 12.
(GDB/MI) 10-file-exec-and-symbols "<ROBOT_FIRMWARE>/build/Debug/standard_bot_v5C.elf"
(GDB/MI) 11-target-select extended-remote 192.168.4.1:2345
(GDB/MI) 12-interpreter-exec console "set remotetimeout 60"
(GDB/MI) 13-interpreter-exec console "set mem inaccessible-by-default off"
(GDB/MI) 14-interpreter-exec console "monitor rtt disable"
(GDB/MI) 15-interpreter-exec console "monitor frequency 4000000"
Debug iface frequency set to 4000000Hz
(GDB/MI) 16-interpreter-exec console "monitor swd_scan"
Target voltage: Unknown
Available Targets:
No. Att Driver
 1      STM32F40x M4
(GDB/MI) 17-interpreter-exec console "attach 1"
Attaching to program: <ROBOT_FIRMWARE>\build\Debug\standard_bot_v5C.elf, Remote target
prvIdleTask (pvParameters=0x0) at <ROBOT_FIRMWARE>/Middlewares/Third_Party/FreeRTOS/Source/tasks.c:3432
3432				if( listCURRENT_LIST_LENGTH( &( pxReadyTasksLists[ tskIDLE_PRIORITY ] ) ) > ( UBaseType_t ) 1 )
Program stopped, probably due to a reset and/or halt issued by debugger
(GDB/MI) 18-stack-list-frames --thread 1 0 999
(GDB/MI) 19-break-delete
(GDB/MI) 20-target-detach
[Inferior 1 (Remote target) detached]
(GDB/MI) 21-target-disconnect
GDB session ended. exit-code: 0
(DAP result) {"seq": 117, "type": "response", "request_seq": 5, "command": "disconnect", "success": true}
```
</details>

The [complete Cortex-Debug protocol trace](docs/logs/v0.1.0-vscode-dap.jsonl) is also tracked.


## Pinned sources and rebuilding

| Tracked source | Pin | Location |
|---|---|---|
| ESP32 Black Magic | `dfa618d7b5d6643f934a917fb210e18aa730c745` | `vendor/esp32_blackmagic` |
| SEGGER RTT V8.58.0 | `4d8feab3150f86f37a9d323ddc88d6cdf5673072` | `vendor/segger-rtt` |

Both are ordinary tracked source trees, with original notices retained. No submodules, binary toolchains, SDK archives or Git LFS downloads are stored here. See [provenance](THIRD_PARTY.md) and [source pins](upstream-lock.json).

Performance changes live separately in `firmware/blackmagic/perf`, its build component and `scripts/prepare-blackmagic.py`. Configuration generates patched compilation units in the ignored build directory. The pinned vendor bytes remain unchanged and are hash-checked by the tests.

### Build

Install/cache the versions listed in [build-tools.lock.json](build-tools.lock.json). The firmware uses PlatformIO 6.1.19, platform `espressif32@6.13.0` and ESP-IDF 5.5.3.

```powershell
# First build needs internet to install the pinned tool packages.
py -3.11 -m pip install platformio==6.1.19
py -3.11 -m platformio run -d firmware/blackmagic
platformio run -d firmware/blackmagic
# Build from an already populated local tool cache with network access blocked in Python.
pwsh -File scripts/build-offline.ps1
# If PlatformIO was installed in your own Python rather than its default venv:
pwsh -File scripts/build-offline.ps1 -Python (py -3.11 -c "import sys; print(sys.executable)")
```

The repository is source-only. An offline build requires those tools and their Python dependencies to be installed beforehand. The script checks cached package versions and prevents pip/component downloads. Keep Windows tool-cache paths short because ESP-IDF linker commands can exceed Windows command-length limits. The default PlatformIO cache path was validated on this PC.

The earlier Arduino mock firmware and its extra toolchain have been removed. Current telemetry forwarding accepts **T4, D2 and L1** only.

To create the same downloadable files from an existing build (no rebuild or
upload occurs), run `scripts/package-release.py` with the PlatformIO Python.
The full image is assembled using the build's exact `flasher_args.json` offsets.
`SHA256SUMS` covers the packaged files; the manifest records firmware-source
hashes and the pinned external tools. Binary artifacts stay in GitHub Releases,
not Git history.

## ESP32 endpoints

The firmware creates AP `WirelessDebug-<AP MAC suffix>`, password `33013401`, at `192.168.4.1`.

- TCP **2345** runs the actual Black Magic GDB server.
- TCP **19021** exports raw RTT up-channel **1** through a 64 KiB staging ring with backpressure.
- RTT network input is discarded. It cannot send target commands.

This is a bench AP with an unauthenticated GDB protocol inside it. The compiled preset assigns GPIO14 to SWDIO and GPIO13 to SWCLK. Those pins and common ground were tested against a standalone STM32F407 DevC. The probe uses 240 MHz CPU operation and a 1 kHz FreeRTOS tick. `monitor rtt_transport` reports staging occupancy, high-water level, rejection count, TCP stalls and free heap.

## Bench test

Join the AP with the USB Wi-Fi adapter, then run

```powershell
python scripts/test-blackmagic-radio.py --interface 'Wi-Fi 5' --output evidence/blackmagic-radio.json
python -m unittest discover -s tests -v
```

The radio test explicitly binds the selected Windows interface and source IPv4. It exercises real GDB commands, SEGGER's actual ring buffer, Black Magic's control-block search and RTT reader, TCP, the W1 adapter and the tracked production dashboard parser. Its target-memory callback uses bounded **local ESP32 memory**, with no external SWD access. It also verifies retention without a viewer and later delivery after reconnection.

`monitor rtt_selftest` runs the local-memory bench inside the actual probe firmware and refuses an attached target. That self-test uses synthetic T4 telemetry. Separate `robot-rtt-stress.py` hardware tests flash the standalone F407, exercise breakpoints and stream real referee-variable snapshots over physical SWD and the USB Wi-Fi adapter. See [the original hardware benchmark](docs/robot-rtt-bandwidth-2026-12-27.md) and [the optimized benchmark](docs/optimized-rtt-2026-12-28.md). SCV2 attachment and integration into its ARM firmware remain untested.

The F407 changes are also exported in [an integration patch](integration/robot-firmware-rtt.patch), with the required robot repository base commit in [its manifest](integration/robot-firmware-bench.json). This lets an existing matching robot source checkout reproduce the bench offline. The working robot checkout used here already contains those changes.

## Dashboard

```powershell
$env:PYTHONPATH='host'
python -m wireless_debug --source 192.168.4.1 --source-ip <USB-IPv4> --interface-index <USB-index>
```

Connect SCV2 Dashboard's **Wi-Fi TCP (100 ms)** transport to `127.0.0.1:8881`. W1 timestamps represent host receipt and batching, not target sample age or SWD latency. The intended wired path is SCV2 emitter → SEGGER RTT channel 1 → SWD → ESP32 → TCP → W1 adapter → dashboard.

The target-side nonblocking sink is `integration/scv2_rtt_sink.c`. It is compiled by the ESP32 bench and has not been integrated into the SCV2 ARM application. See [architecture](docs/architecture.md) and [validation](docs/real-firmware-validation.md).
