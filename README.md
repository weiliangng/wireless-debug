# Wireless Debug

An inexpensive **ESP32-WROOM Wi-Fi SWD probe** running Black Magic Debug, with
buffered SEGGER RTT telemetry and bidirectional CLI. The compiler, matching ELF
and GDB debugger stay on the laptop; the ESP32 runs the GDB **server**.

**Current source / tested firmware: `dfa618d-wd-rtt-recover1`.** This checkpoint
includes autonomous SCV2 streaming, GDB priority, checked CLI, ownership status
and explicit recovery. The published [v0.1.0 release](https://github.com/weiliangng/wireless-debug/releases/tag/v0.1.0)
is older and telemetry-only. Build current source for CLI/recovery; this
documentation checkpoint does not create a new binary release.

![SCV2 dashboard receiving wireless RTT telemetry](docs/images/scv2-dashboard-rtt-graphs.png)

*User-supplied usage example: raw RTT over Wi-Fi, GDB disconnected, graphs and
manual recovery available. Recording “dropped” counts do not establish zero
transport sequence loss or a maximum data rate.*

## Capabilities and scope

| Feature | Current implementation / tested scope |
| --- | --- |
| Wi-Fi programming/debugging | Physical F407 DevC and SCV2 G431: flash/readback, source breakpoints, stepping, registers and memory |
| VS Code | Cortex-Debug; Variables, paused Watch, Call Stack, memory, SVD peripherals and host-decoded FreeRTOS task views |
| Autonomous RTT | SCV2 G431xB, ID 0x468, 128 KiB flash / 32 KiB SRAM; starts without a monitoring GDB process |
| Full text CLI | Existing SCV2 handlers over checked RTT up/down channels; GDB must be fully disconnected |
| Debug + telemetry | One SWD owner; GDB takes priority, streaming follows observed run/stop state |
| Explicit recovery | Dashboard Reset & Run target, only in SWD mode with GDB disconnected; no automatic reset or flashing |
| Source ownership | Black Magic and SEGGER sources tracked/pinned; additional changes live in reviewable overlays/backends |
| Offline build | Preinstalled pinned tool cache; compiler/SDK binaries are deliberately not vendored |

Automatic RTT/CLI/recovery is deliberately **SCV2-specific**. F407 debugging and
RTT benchmarks are tested, but autonomous G431 discovery is not a generic all-MCU
service. Normal robot Debug firmware does not automatically emit benchmark RTT
records. **Native Live Watch / Live Expressions is not implemented.**

## Start here

1. [Wire SWD and establish power ownership](#hardware-and-wiring).
2. [Build/flash the ESP32](#build-and-flash-the-probe).
3. [Connect the dedicated Wi-Fi adapter](#wi-fi-and-laptop-routing).
4. [Flash/debug through VS Code or GDB](#vs-code-and-command-line-debugging).
5. [Connect dashboard telemetry and CLI](#telemetry-cli-and-endpoints).
6. Read [ownership/recovery](#gdb-priority-and-recovery),
   [SCV2 provisioning](#scv2-option-bytes-and-flash-preservation) and
   [performance/limits](#performance-and-footprint).

The expanded [from-scratch guide](docs/getting-started.md) contains commands and
troubleshooting. [Architecture](docs/architecture.md) and the
[design record](docs/design-decisions.md) explain the current requirements,
compromises and unimplemented ideas. [Related repository checkpoints](docs/related-repositories.md)
identify the matching target/dashboard code.

## Hardware and wiring

| Item | Requirement / tested hardware |
| --- | --- |
| Probe | Classic ESP32-WROOM / esp32dev, at least **4 MB flash**, accessible GPIO13/GPIO14, USB serial; tested CP210x DevKit |
| Target | Powered **3.3 V logic** SWD board: F407 DevC at 168 MHz or SCV2 STM32G431xB |
| Host | Windows PC, VS Code/Cortex-Debug, STM32CubeCLT 1.22.0; appropriate external tool cache |
| Wireless | Dedicated 2.4 GHz-capable USB adapter: **Realtek 8811CU / Wi-Fi 5** on this PC |
| Wiring/tools | Short reliable SWD leads, common ground, soldering tools and continuity meter as needed |
| Power/programming | ESP32 USB **data** cable and suitable target power; three USB connections if both boards and the Wi-Fi adapter use laptop power |

| ESP32 silk label | GPIO | STM32 target signal |
| --- | ---: | --- |
| **D14** | **14** | **SWDIO / PA13** |
| **D13** | **13** | **SWCLK / PA14** |
| **GND** | — | **GND** |
| **3V3** | — | Optional verified regulated probe supply; see below |

**RX2/TX2 are UART pins and are not used.** ESP32 D13 does not mean target PA13.
Wire colours/connector orientation in photographs are not a pinout. Check
continuity with power off, insulate adjacent joints and keep leads short.
The user identified shorting SWD wires during the intermittent-fault investigation.

<p>
<a href="docs/images/esp32-swd-harness.jpg"><img src="docs/images/esp32-swd-harness.jpg" width="250" alt="ESP32 with soldered SWD and power harness"></a>
<a href="docs/images/f407-devc-wireless-bench.jpg"><img src="docs/images/f407-devc-wireless-bench.jpg" width="250" alt="ESP32 connected to an F407 DevC SWD header"></a>
</p>

*User-supplied assembled harness and F407 bench examples.*

![ESP32 connected to SCV2](docs/images/scv2-wireless-bench.jpg)

*User-supplied SCV2 installation. The photo illustrates a usage case, not a
connector pinout, power-rail qualification or safe energized debug procedure.*

Prefer suitable separate supplies for initial bring-up: common ground, separate
3.3 V supply outputs. If target-powered, feed a verified regulated source into
ESP32 **3V3**, not VIN/5V, and allow for Wi-Fi current peaks. An LDO nameplate
rating alone does not establish transient stability. Earlier tests also had two
ESP32s on one rail; that observation did not establish a measured power fault.
Do not tie independently powered outputs together.

There is **no VTref sensing, level translation or wired NRST**. USB is for ESP32
power/programming/logs; wireless target traffic goes through Wi-Fi. Keep robot
actuators and actuator CAN disconnected for bench tests. **Halting is not an
output-disable operation**: peripheral states can persist while protection tasks
are stopped and debugger hardware freezes watchdogs.

## Build and flash the probe

Read [source provenance/licenses](THIRD_PARTY.md), [source pins](upstream-lock.json)
and [tool versions](build-tools.lock.json). Sources are tracked; compiler/SDK
archives, generated output, raw captures and full MCU backup binaries are not.

```powershell
# After installing/transferring the pinned PlatformIO tool cache:
./scripts/build-offline.ps1

# Intentionally update the ESP32 after a successful build; substitute its port:
& "$env:USERPROFILE/.platformio/penv/Scripts/python.exe" -m platformio run `
  -d firmware/blackmagic -t nobuild -t upload --upload-port COM5
```

The project upload speed is **115200**. A previous 460800-baud update failed
before writing. Auto download/reset worked on the tested DevKit; otherwise hold
BOOT, tap EN and release BOOT as esptool connects. This workflow need not back
up the old ESP32 application. See [image offsets and release instructions](docs/getting-started.md#3-flash-the-esp32).
An ESP32 firmware image is never an STM32 target image.

The offline script checks cached versions and blocks Python outbound network
access. A fresh machine first needs those tools installed or transferred.
The existing release packager accepts **v0.1.0 only**; do not label its output
as recover1. No new release/publish operation is part of this checkpoint.

## Wi-Fi and laptop routing

SSID: **WirelessDebug-&lt;last three AP MAC bytes&gt;**, stable per board rather than
random on each boot. Tested: **WirelessDebug-95D759**. Password: **33013401**.
Probe IP: **192.168.4.1**.

```powershell
./scripts/configure-probe-wifi.ps1 -Ssid WirelessDebug-95D759 `
  -InterfaceAlias 'Wi-Fi 5' -Exclusive
Find-NetRoute -RemoteIPAddress 192.168.4.1
```

`-Exclusive` makes other saved profiles manual **on that adapter**, retains them,
and prioritizes the probe. The tested USB **Wi-Fi 5** uses **192.168.4.2**;
internal **Wi-Fi / Qualcomm** supplies normal Internet. Windows routes by
destination; VS Code needs no per-adapter setting. Use WPA2 AES/CCMP.

The USB adapter once saw no networks while internal Wi-Fi saw the ESP32. Moving
it to a laptop port restored operation without a driver change or reboot; this
does not isolate the electrical/driver root cause. Stale profiles/scans and
overlapping probe/serial-bridge/VPN subnets are separate possible problems.

These are **plain TCP services, not HTTP**. The documented password and sockets
are for a trusted bench: anyone joining can use GDB to control/program the MCU.

## VS Code and command-line debugging

| Project | Preset and matching ELF | Workflow |
| --- | --- | --- |
| robot_firmware / F407 | **Debug**, build/Debug/standard_bot_v5C.elf | Wireless flash/debug to main, or attach without programming/reset |
| scv2 / G431 | **MinSizeRel only**, build/MinSizeRel/test.elf | Guarded backup/flash/readback to Reset_Handler, or attach |

Install Cortex-Debug, CMake Tools, C/C++, Memory View, Peripheral Viewer and RTOS
Views. Tested Cortex-Debug: **1.12.1**. F407 templates are in
[integration/vscode](integration/vscode); SCV2 owns its target-specific guards
and configuration. Use the [matching repository checkpoints](docs/related-repositories.md).
Review existing files before copying templates; do not put the robot Debug
preset or F407 memory map into SCV2.

| Action | Result |
| --- | --- |
| Ctrl+Shift+B | Build only |
| F5 / selected wireless profile | Attach or build/flash/debug according to profile |
| Pause / F6 | Read Variables, Watch, registers and RTOS views while stopped |
| F9 / F10 / F11 / Shift+F11 | Breakpoint / step over / step into / step out |
| Continue / F5 during debug | Run target; telemetry can resume |
| Restart | Target-specific software reset; SCV2 uses a guarded synchronous reset script |
| Stop / Disconnect | Close GDB; Black Magic normally detaches/runs and dashboard CLI unlocks |

![F407 normal firmware paused with variables and referee watches](docs/images/f407-vscode-paused.png)

*F407 example: 168 MHz, 13 tasks, referee structs and ordinary paused watches.*

![SCV2 paused with typed variables and G431 SVD peripherals](docs/images/scv2-vscode-paused.png)

*SCV2 example: the old xFreeBytesRemaining watch is unavailable because this
firmware uses static FreeRTOS allocation. The final list replaces it with RTT
records_dropped. It is not a transport failure.*

Continue through scheduler initialization, Pause, then open **RTOS Views: Toggle
RTOS Panel** / xRTOS for task tables. The [earlier F407 layout](docs/images/vscode-final-debug-setup.png)
shows that panel populated. Unknown stack limits, optimized-out locals and
incomplete task-root backtraces remain possible. `-g` increases host ELF size,
not target flash. Ordinary Watch is not a continuous viewer.

```gdb
target extended-remote 192.168.4.1:2345
monitor frequency 4000000
monitor swd_scan
attach 1
monitor vector_catch disable reset
print SystemCoreClock
# continue / interrupt / break / step as needed
# orderly finish:
detach
quit
```

The ESP32 does not store the entire ELF. The 4 MHz request is a software timing
setting, not a measured SWCLK. Keep only one GDB client and disable the IDE's
own RTT decoder so it cannot consume the dashboard's rings.

## Telemetry, CLI and endpoints

| TCP port on 192.168.4.1 | Purpose |
| --- | --- |
| **2345** | One external GDB client |
| **19021** | Raw RTT telemetry, up-channel 1; one viewer |
| **19022** | Checked CLI, down-channel 0 / up-channel 0; one request per connection |
| **19023** | Receive-only WD-STATUS/1 ownership/CPU JSON; two status clients |
| **19024** | Explicit WD-RECOVERY/1 Reset & Run, GDB disconnected only |

With matching SCV2 firmware/dashboard, select **Wi-Fi RTT (SWD)**,
**192.168.4.1:19021**, Connect. Current SCV2 streaming needs no monitoring GDB.
RTT mirrors existing USART1 **T4/D2/L1** records. The serial bridge's **Wi-Fi TCP
(100 ms)** source instead expects **W1** envelopes; it is a different transport.
The historical host W1 adapter is unnecessary for direct RTT mode.

Use the **RTT CLI** tab for the existing text commands. RTT is bidirectional;
CLI and telemetry have separate channels/buffers. Lengths, request IDs and
CRC-32 protect framing/reply matching. There is **no automatic retry**: a lost
reply can mean an unknown execution outcome, and CRC does not prove a physical
command succeeded. USB-specific setup wizards remain USB-specific.

Raw RTT graphs use host receive timing. Acquisition, buffering and GUI redraw
are separate; the supplied image shows a 5 Hz redraw cap. Curves connect available
points; they do not synthesize missing measurements. A connected line is not
proof that a dropout was recovered, and no lossless replay is promised.

## GDB priority and recovery

| Ownership / target state | Telemetry | Dashboard CLI / Reset & Run |
| --- | --- | --- |
| No GDB, compatible SCV2 running | Autonomous | Available with fresh capable status |
| GDB connected, CPU observed running | Between debugger operations | **Blocked** |
| GDB busy, stopped or negotiating | Paused | **Blocked** |
| Target detached, GDB TCP still open | May resume after detach | **Still blocked** |
| Stale status / lost link | Finite buffering and reconnect | Locked; no automatic CPU control |

Automatic RTT and the dashboard do not halt/resume/reset the CPU or launch GDB.
The explicit **Reset & Run target** button is the exception: SWD mode only, no
GDB connection, identify/rescan/reset/detach/run, no flash/options. GDB wins over
queued recovery; an operation already resetting is not preempted halfway or
automatically retried.

Attach/flash/handover can lose samples. ESP staging cannot preserve data never
read from a full target ring. Probe reboot can restore streaming without
restarting the dashboard, but does not reconnect VS Code or guarantee continuity.
Probe power loss while halted may leave the MCU halted; live-probe cleanup
after a GDB crash was instead observed to resume it. Neither is a safety interlock.
Powered target swaps, brownouts and all physical hot-plug permutations remain
unqualified. See the [full event matrix](docs/rtt-coexistence-2026-12-30.md).

## SCV2 option bytes and flash preservation

**New SCV2 G431: nSWBOOT0=0, nBOOT0=1, nBOOT1=1.** PB8 is CAN RX and must not
select ROM boot from its reset level. Read OPTR and alter only these bits:

```text
new_OPTR = (old_OPTR & ~0x0C800000) | 0x08800000
```

This is **G431-specific**, not F407 syntax. Its monitor option command reads six
words; monitor option write takes OPTR and optional remaining words. Omitted
words retain their values. Verify all words after reload/reconnect; do not copy
another board's complete OPTR or erase protections blindly.

Normal SCV2 IDE flashing does **not** alter options. Guards check family, 128 KiB
capacity, image bounds and boot bits, record UID without pinning one board, and
back up full flash through a content-addressed store plus SQLite index.
Application data must stay below **0x0801D000 / 118,784 B**. Pages **58–59** are
crash journal and **60–63** calibration. Every ELF load section, reserved 12 KiB
and all six option words are verified while halted in one programming session.

## Performance and footprint

Measurements below belong to distinct firmware/workloads, not guaranteed
recover1 performance or a fully actuating robot. Record bytes include framing;
useful-value bytes exclude it. Full denominators and failures remain linked.

| Experiment | Result and boundary |
| --- | --- |
| Optimized F407, 1 KiB ring, saturation, 60 s | **195.34 KiB/s records / 146.51 KiB/s values**; 187,486 accepted/received; 772,514 overload offers rejected |
| Optimized paced 112,000 B/s, 60 s | 105,000 offered/accepted/received; zero rejection; producer elapsed 0.84%; later release did not reproduce zero rejection |
| F407 bulk, 32 KiB ring, 15 s | 268.42 KiB/s including generated padding, not useful-variable goodput |
| Release paced 112,000 B/s, 10 s | 16,249 accepted/received, 1,251 offers rejected; 101.52 KiB/s records |
| Earlier 8 MHz-request bulk attempt | TCP closed, 15 accepted frames missing, 640 trailing bytes; **failure** |
| SCV2 normal stream, requested 4 MHz | About **26 kB/s / 98 T4 per second**; connected steady 60 s windows had zero sequence gaps/decode errors; not a maximum test |
| SCV2 auto4 CLI + telemetry | **45/45** checked replies, 5,898 T4 / 60 s steady, zero gaps/decode errors; latency median/p95/max 95 / 1,278.3 / 1,329.9 ms |
| SCV2 auto4 GDB handover | 152 missing samples on attach, 103 on connection close; transitions are not lossless |
| recover1 manual recovery | Completion 0.511 / 0.533 s; first new-boot T4 1.533 / 1.539 s after clicks |

921600-baud UART / 8-N-1 has **92,160 B/s = 90 KiB/s** byte capacity before
framing; an actual wired-UART versus wireless-RTT A/B was not performed. A raw
SWD clock-bits calculation omits address/ACK/turnaround/retry/bit-banging costs.
Not all tests used 4 MHz: peak RTT trials usually requested a 120 MHz software
limit, which is not a measured wire frequency.

The ESP stages **64 KiB** with backpressure and a separate TCP_NODELAY sender.
SWD/RTT remains on the serialized GDB task, not an independent Core-1 SWD task.
Station WIFI_PS_NONE advice is not an applied SoftAP optimization. There is no
universal fixed 100 ms send interval. A 100 ms window at 112,000 B/s alone needs
11,200 B plus margin; finite buffering cannot cover sustained overload/outages.

SCV2 RTT + CLI measured **110,468 B flash / 32,280 B linker-reserved RAM**,
leaving **8,316 B application flash** and **488 B linker RAM headroom**. Runtime
stack margins are separate; no extra target task/stack was added. Relative to
the measured baseline, RTT plus CLI adds **1,296 B flash / 1,336 B reserved RAM**.
The tested recover1 ESP32 app was **977,056 B**.

## Documentation, validation and future work

- [From scratch: wiring → probe flash → Wi-Fi → IDE → dashboard](docs/getting-started.md)
- [Architecture](docs/architecture.md) and [requirements/design decisions](docs/design-decisions.md)
- [Related repository checkpoints](docs/related-repositories.md)
- [Latest integration validation](docs/validation-2026-12-30.md)
- [All experiment KPIs](docs/experiments.md) and [failure ledger](docs/experiment-failures.md)
- [Optimized throughput](docs/optimized-rtt-2026-12-28.md), [SCV2 CLI](docs/scv2-rtt-cli-2026-12-28.md), [coexistence/recovery](docs/rtt-coexistence-2026-12-30.md)
- [v0.1.0 notes](docs/releases/v0.1.0.md), [original GDB logs](docs/logs/v0.1.0-vscode-gdb.txt), [licenses](THIRD_PARTY.md)

Native live expressions, multi-debugger execution ownership, durable telemetry
replay, hardware NRST/VTref and trace qualification remain absent. The existing
memwatch patch, OpenOCD session behavior and a CMSIS-DAP/TCP alternative are
[research references](docs/design-decisions.md#live-watch-research-not-implemented),
not implemented features or an agreed migration. RTT transports published bytes;
it does not automatically evaluate arbitrary C expressions.

All six new usage pictures were supplied by the user and copied unchanged into
docs/images. Screenshots illustrate their sessions, not additional bandwidth,
power-stage safety or transport-reliability measurements.
