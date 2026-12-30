# SCV2 RTT and an independent GDB debugger

Current source/tested probe version: **dfa618d-wd-rtt-recover1**. The prior auto4
coexistence results below remain historical; the new explicit recovery path
is separate from autonomous memory-only RTT.

## Manual Reset & Run recovery

The dashboard's **Reset & Run target** button appears only in **Wi-Fi RTT (SWD)**
mode, alongside probe status. Fresh recovery-capable status is required;
telemetry does not have to be arriving. **Any existing GDB TCP connection blocks
recovery**, including detached-but-open sessions, at both the dashboard and probe.
The dashboard has no automatic CPU-recovery behavior and does not launch GDB.

TCP 19024 provides the narrow `WD-RECOVERY/1` endpoint. A single request is queued
to the existing SWD task, which reconnects the AP, checks G431 ID/128 KiB flash,
rescans, attaches, disables reset-vector catching, resets, clears stale debug
breakpoints via normal detach, and releases the MCU to run. RTT is rebound after
completion. It never issues flash/option-byte programming commands. The target
firmware is unchanged: this adds zero SCV2 code/RAM; only ESP32/desktop code changes.

GDB wins over a queued recovery request. Once recovery has begun, a newly arriving
GDB connection waits until that SWD operation completes; there is no mid-reset
preemption. Requests are never retried automatically. Lost replies/failures can
leave an unknown CPU outcome. A reset changes application state and is not an
output-disable operation. Missing SWD access still needs physical recovery;
NRST is not wired on this setup.

Recover1 app image: **977,056 B**, SHA-256
`719592a37d96352bb0c00d4bac7280012c998d51eccc080d13286174fdb5c74d`;
upload hash verified. ESP static RAM **123,268 B** (+720 B); linked flash
**976,655 B** (+2,128 B versus auto4).

Live tests used the real dashboard button against SCV2: reset while running
restored telemetry; recovery requests while GDB was connected and halted were
rejected with unchanged PC; ESP32 EN reset while GDB had halted SCV2 left
telemetry stopped, and the manual button recovered it after reconnection.
Both user-requested resets returned completion in **0.511 / 0.533 s**; first
new-boot T4 arrived **1.533 / 1.539 s** after the respective clicks. The complete
capture decoded **8,692** T4 measurements with **zero decode errors**, spanning
both deliberate target resets and the ESP32 reboot interval.
The USB Wi-Fi adapter reported connected but did not pass traffic in that reboot
trial until it was disconnected/rejoined. Recovery still requires network access
to the probe; no physical target power-cycle/brownout qualification is claimed.
Final runtime diagnostics: watchdog_boot=0, failed=0, journal 3 valid/0 invalid,
SWEN=0. **122 dashboard tests / 21 probe tests**, source self-test, offscreen UI
smoke, Windows package build and packaged self-test passed. Initial development
failures were a repeated BMD TRY-macro local declaration (fixed with separate
scopes) and MSVC shadow warnings in the native test stubs (renamed stubs).
The live helper also encountered a transient OneDrive file-replace lock; its
snapshot writer now skips that tick rather than raising repeatedly.

See [machine-readable recovery evidence](../evidence/swd-recovery-2026-12-30.json)
for images, snapshots, outcome timing and failures. The 19023 status endpoint
remains receive-only; the explicit manual control uses 19024.

## Automatic RTT / prior auto4 measurements

**GDB takes priority. CLI is allowed only when GDB's TCP connection is fully
closed.** A target-detached but connected debugger still locks CLI. Telemetry
continues while GDB observes the CPU running and pauses during stops, scanning,
flashing and active operations. Automatic RTT cannot start/stop/reset the CPU;
the explicit manual recovery action above is the sole dashboard exception.

| Ownership | Telemetry | CLI |
| --- | --- | --- |
| No GDB, RTT discovered | Automatic | Allowed |
| GDB negotiating / busy / CPU halted or unknown | Paused | Blocked |
| GDB attached, CPU observed running | Between GDB operations | Blocked |
| Target detached, GDB TCP open | Automatic after normal detach | Blocked |
| Status stale or unavailable | No automatic CPU action | Dashboard blocks |

The probe enforces CLI exclusion at accept, queue commit and SWD downlink; this
does not depend on the GUI noticing GDB promptly. Unsent pending bytes are
cancelled on takeover; already forwarded commands cannot be undone or retried.

Final [machine-readable auto4 results](../evidence/rtt-priority-auto4-2026-12-30.json)
include binary/source hashes, ownership snapshots, deliberate interruption gaps
and the CLI benchmark. ESP32 app image: **974,928 B**, SHA-256
`a3e06f8814b6d0c7e36c74a2b7a1fc63bf4bea3a26e810da841300301382aa9c`;
upload hash verified. Static ESP RAM: 122,548 B; linked flash: 974,527 B.

| Final auto4 check | Result |
| --- | --- |
| Steady telemetry with independent GDB running | 3,714 T4 samples / 37.909 s, 999,643 transmitted bytes; zero missing samples, decode errors or RTT errors; CLI locked |
| Standalone dashboard CLI + telemetry | 45/45 CRC-verified replies; 5,898 T4 over steady 60 s, zero gaps/decode errors; 21,867 reply bytes; latency median/p95/max 95/1,278.3/1,329.9 ms |
| UI responsiveness during CLI | 226 checks saw telemetry advance while a command was busy |
| Quiet hardware breakpoint | Halt observation older than 33 s; an additional 20.117 s comparison had identical sequence and transmitted-byte count, same viewer connection, no stalled-peer eviction |
| CLI exclusion | Direct connections rejected before greeting while halted, running and detached-but-connected; target command count unchanged at 53 throughout those attempts |
| Status control attempt | Sending a JSON `continue` request closed the status socket; halted PC and command counter stayed unchanged |
| Debug operations | Attach reports halted immediately; actual instruction step, hardware breakpoint, Continue, detach and socket close exercised |
| Handover losses | 152 samples on final-image attach; 103 around final GDB connection close. Steady windows were lossless; transitions were not |
| Non-reading viewer | Old socket kept open 12 s; probe evicted it, replacement received T4, zero RTT errors; [evidence](../evidence/rtt-peer-recovery-auto4-2026-12-30.json) |
| IDE crash while halted | Terminated actual Arm GDB without detach; native probe cleanup resumed application, telemetry returned and CLI unlocked. This is a deliberate remaining behavior, not stop preservation |
| Final read-only runtime diagnostics | watchdog_boot=0, failed=0; crash journal 3 valid/0 invalid; SWEN=0. Prior retained fault reason 3 remains recorded and was not erased |
| Software verification | 20 probe tests and offline build; 117 dashboard tests, source self-test, headless UI smoke, Windows package build and packaged self-test |

## Ownership and hardware

The same ESP32 serves raw telemetry on TCP **19021**, checked bidirectional CLI
on **19022**, and one external GDB debugger on **2345**. Both CLI and telemetry
use SEGGER RTT RAM rings. Black Magic implements the SWD memory transport and
the separate GDB server. Read-only ownership/CPU JSON is on **19023** (two clients,
`WD-STATUS/1`); any incoming input closes that status connection. The dashboard opens only these sockets and does not
contain GDB, an Arm compiler, or an automatic target-resume path.

Hardware: classic ESP32-D0WD-V3 rev 3.1 / WROOM-style DevKit with CP210x USB,
SCV2 STM32G431xB (128 KiB flash, 32 KiB RAM), short SWD wires, common ground,
and Realtek 8811CU USB Wi-Fi. **D14/GPIO14 → SWDIO/PA13**, **D13/GPIO13 →
SWCLK/PA14**, **GND → GND**. Use each board's appropriate supply; independently
powered 3.3 V rails should stay separate. NRST drive and target-voltage sensing
are absent. USB COM5 was used to update the ESP32; telemetry/GDB sockets used
USB **Wi-Fi 5**, source **192.168.4.2**, to **192.168.4.1**. Internal Wi-Fi
remained on the normal Internet connection.

The current automatic discovery path accepts SCV2's ID `0x468`, 128 KiB flash,
DPv1 and SRAM `0x20000000..0x20008000`. It does not guess other targets' memory
maps. F407 and other Black Magic targets retain the existing manual RTT setup.

## How sharing works

`wd_rtt_service.c` supplies a thin nonhalting memory target, with SRAM writes
only and two read-only identity accesses outside SRAM. Standalone startup uses
`wd_rtt_memory_ap.inc`: SWD protocol setup and debug/system power requests,
without DP/AP power cycling, Cortex-M probing, CPU attach, halt, resume or reset.
The automatic service never writes flash, peripherals, DHCSR or DEMCR.

When GDB discovers a compatible target, RTT borrows its AP. Both paths run on
the same serialized GDB/SWD task, avoiding competing SWD drivers and AP-cache
races. Collection runs while the target executes and between GDB operations
while the debugger is idle. It does not interleave a partial RSP packet, ACK
exchange or active flash operation. An already configured standalone AP is
preserved but not polled during GDB negotiation; an actual SWD scan invalidates it before
debugger discovery changes the wire state. It also works after `detach` while
the external GDB TCP session remains open.

Only one GDB client and one telemetry viewer are supported. Disable the IDE's
own RTT decoder, which would compete for ring contents. The dashboard must not
start another GDB process beside VS Code.

## Consequences and limits

- The target must execute its telemetry/CLI tasks to generate new records or
  replies. A pause or breakpoint remains stopped until the debugger resumes it.
  The dashboard keeps a quiet, healthy RTT socket open instead of reconnecting
  every three seconds. A pending CLI command can execute after a debugger resume,
  including after its PC timeout; commands are never automatically retried.
  New commands are blocked for the whole GDB connection, including while running.
- CPU status comes from GDB's existing halt polls, including the attach poll;
  standalone status deliberately says **unobserved**. No extra DHCSR/DFSR polls
  are introduced, preserving sticky flags and stop reasons. An external reset
  while GDB believes the core halted may need debugger resynchronization.
  A probe reboot with the core left stopped will not resume it; standalone CLI
  can time out even if the RTT control block is still found in RAM.
- Status delivery is asynchronous (50 ms checks, one-second heartbeat, three-second
  stale cutoff). CPU state is an observation, not an atomic pairing with a
  telemetry record. Already queued TCP bytes can arrive after Pause. The GUI
  suppresses them once it sees paused ownership, retaining raw recording bytes.
  Buffered records can reappear after Continue, with host receipt timestamps.
- RTT memory reads consume target bus bandwidth and do not make independently
  updated variables a coherent snapshot. Firmware must snapshot its own groups
  when atomicity matters. CRC verifies CLI framing, not physical success.
- Attach/scanning and long debug operations can delay collection. Intermediate
  hardware trials lost **150–153 samples** on attachment and **101–102** when
  closing an external debugger. These were counted, not treated as lossless
  handover. The final fresh-overlay run is recorded separately in the evidence.
- Target up 1 is **1,024 B**, ESP staging **64 KiB**. Full target buffers drop
  complete telemetry batches instead of blocking the controller. PC receipt
  timestamps cannot distinguish old buffered samples from fresh generation;
  network recovery can deliver a burst followed by a sequence gap.
- A non-reading/stale viewer is disconnected after **five seconds without TCP
  send progress while data is queued**. Unsent ESP staging remains; bytes already
  accepted by TCP but unread by that application may be lost. Quiet debugger
  stops do not trigger this timeout. TCP keepalives also detect lost idle peers.
- An ESP32 reboot loses the GDB connection. RTT can reconnect without GDB, but
  the IDE must reconnect its own session. RTT does not clear breakpoints, alter
  vector catching or resume a core left halted by the old session. Normal IDE
  detach itself follows Black Magic's usual application-resume behavior.
- Automatic RTT adds **zero target code/RAM** beyond the previously installed
  RTT/CLI support. The unchanged target image uses **110,468 B flash** and
  **32,280 B linker-reserved RAM**, leaving only **488 B** of linker headroom.
  This is not a claim that only 488 B of runtime task stack/heap remains.
- This is a trusted bench AP: no per-client authentication or TLS exists inside
  WPA2, and the fixed documented password is shared. Anyone who joins can use
  GDB to control or flash the MCU. Do not expose its ports to untrusted networks.
  The 3.3 V GPIO SWD link lacks VTref sensing/level shifting and hardware NRST;
  wrong voltage, poor wiring or firmware disabling SWD can require wired recovery.
- Halting a power controller is not an output-disable operation. The STM32
  debugger freezes watchdogs while halted; firmware protection tasks cannot run,
  and peripheral/output states are not guaranteed safe by this transport.
  These tests kept SWEN off. Do not treat debug attachment or a software stop
  as a hardware safety interlock for an energized power stage.

SCV2 has a VS Code attach profile in `.vscode/launch.json`. It requests 4 MHz
before scanning and disables reset-vector catching while retaining HardFault
catching. Reset/Restart deliberately reset and halt; Attach does not request
a reset. The debugger controls those choices, not RTT. Requested 4 MHz is a
software timing setting; actual SWCLK was not measured with an instrument.

The SCV2 MinSizeRel preset now retains host `-g` information while keeping `-Oz`
and LTO. Its local debug ELF was reconstructed with the running image's build
metadata only after checking every mapped section and all **848** existing
function/object symbol addresses and sizes. The complete load-image SHA-256
remains `354f9ae89245d9b8e2eee8bdb66dd3a96bcbd56381a7669095b7656c15ef394b`;
the MCU was not reflashed. The host ELF grew from 173,696 B to 1,125,104 B.
Fresh future builds regenerate normal metadata and need matching firmware.
Optimized-out variables remain possible. One idle-task backtrace ended in a
repeated-frame/"corrupt stack?" warning; full task-root unwinding was not
validated. CFSR/HFSR were zero and watchdog/guard diagnostics stayed clean.

## Observations and failures retained

### Hot-plug and interruption matrix

| Event | Expected behavior / verification boundary |
| --- | --- |
| Normal GDB attach / Continue / breakpoint / detach | Tested with a real independent GDB and dashboard; telemetry follows run/stop, CLI stays blocked until the TCP connection closes |
| Dashboard closes or stops reading | Replacement-viewer recovery tested; five-second stalled-send eviction, finite buffers and possible loss |
| ESP32 firmware update/reboot while MCU runs | Dashboard reconnected and autonomous RTT returned; USB Wi-Fi sometimes needed a scan/rejoin. MCU sequence stayed monotonic. This is not a physical brownout qualification |
| ESP32 power lost while MCU halted | No cleanup can execute; CPU/breakpoints may remain stopped. After probe/network recovery, reconnect the IDE or explicitly use recover1 Reset & Run with GDB disconnected. No automatic resume; physical power-cut matrix not tested. The EN-reset/halted-MCU/manual-recovery case passed |
| IDE crash / TCP failure while ESP32 stays alive | Terminating actual GDB while halted was tested: native Black Magic cleanup resumed the core and RTT/CLI returned. This differs from losing probe power. Silent link loss detection is delayed (keepalive configured 5 s idle, 10 s interval, 4 probes); not an instantaneous ownership release or a stop-preservation guarantee |
| Target reset / target power loss with probe powered | RTT validates the control-block header and rereads live descriptors, and retries memory-access failures. Physical unplug/replug while GDB is running versus halted has not been qualified; GDB may need rescan/reattach. No NRST-driven connect-under-reset recovery |
| Target swapped for another same-family board | Automatic discovery checks chip ID/capacity, not UID or application identity. A compatible RTT block may be accepted. End sessions before swapping; all-board hot-swap isolation is not implemented |
| SWD/GND connection intermittently opens | Memory errors can trigger rebinding, but shorting/glitches/phantom power through GPIO are electrical faults outside the software recovery contract. Power down before changing wires |
| GDB arrives during an existing CLI command | Unsent ESP bytes are cancelled; a complete command already delivered may still execute. No undo, exactly-once delivery or automatic retry is promised |
| Debugger disconnects mid-flash / option-byte operation | Target application or configuration may be incomplete. Reconnect, inspect and reprogram as appropriate; telemetry recovery cannot repair flash. Not deliberately fault-injected on SCV2 |
| MCU fault / watchdog / low-power mode / SWD disabled | Stream can stop and SWD may be unavailable. Normal controller diagnostics/protection still apply; external reset, boot-mode or wired programmer recovery may be required. Not all modes were tested |
| Two APs or another network use 192.168.4.0/24 | Windows may route the same probe IP through an unintended adapter. The verified setup has only USB Wi-Fi 5 on this subnet; internal Wi-Fi uses 192.168.1.0/24. Simultaneous same-subnet serial-bridge/probe networks need distinct subnets or explicit routing; not automatically resolved |

Probe-side streaming recovery does not mean samples were preserved or that target
execution state is safe to infer. CPU state outside a live GDB observation remains
unknown. Normal detach and abnormal live-probe cleanup belong to Black Magic's
debugger behavior; the dashboard and autonomous RTT service do not request them.

To reduce handover gaps, shorten/avoid redundant scans or reduce target output.
A larger ESP ring alone cannot cover a period when SWD reads are suspended.
Larger target retention with sequence/ACK replay would need scarce SCV2 RAM.
For more continuous capture, the existing 921600-baud UART telemetry could feed
an ESP32 UART task separately from SWD, at the cost of another signal wire and a
second acquisition path. That hybrid design has not been implemented here.

| Check | Observed result / action |
| --- | --- |
| Initial autonomous stream | 5,050 T4 measurements in about 51.4 s; zero decode errors; initial old ring contained sequences 0..3, followed by current sequence 237619, accounting for a 237,615-sample pre-collection gap |
| First connection failure | Stale viewer retained indefinitely: `used=65536`, `connections=1`, `stalls=171499`; replacement connections rejected. Added keepalives and bounded stalled-peer eviction |
| First post-fix recovery test | Failed: read-only GDB counter connection stopped autonomous collection (`bound=0`), so no send backlog formed and the replacement viewer was rejected. Preserved in `rtt-peer-recovery-initial-failure-2026-12-30.json` |
| Incremental build investigation | PlatformIO had reused an old generated `gdb_if.c`, including an obsolete AP invalidation on accept. Added a PlatformIO pre-build overlay refresh and a regression test that overwrites a deliberately stale generated file |
| Wi-Fi AP initially missing | ESP serial log showed the AP running; Windows had a stale scan cache. A Native WLAN scan refresh exposed the AP. Later firmware-update recovery rejoined automatically |
| Probe update during the same dashboard recording | About 84.3 s data gap, including roughly 57.5 s programming; dashboard and RTT recovered without a monitoring GDB process or restarting the recording |
| Debug controls | Actual Arm GDB attach, read memory/registers, single instruction step, hardware breakpoint, Continue, detach, and post-detach streaming exercised |
| Preserved stop | Same RTT socket remained open through debugger stops exceeding 20 s and a later roughly 145 s stop; no automatic Continue and no stalled-peer eviction on a quiet stream |
| Symbols | Original MinSizeRel ELF had no debug information. Added `-g`, validated layout, retained original image metadata in the local symbol ELF, and read typed RTT counters and source locations successfully |
| Target evidence | Every compared loadable section matched; CFSR/HFSR both 0; runtime `watchdog_boot=0`, `failed=0`; three valid crash-journal records retained |
| Build failures before flashing | Native MSVC rejected `strcpy` under warnings-as-errors; replaced with a bounded constant copy. ESP build rejected an unexported `last_target`; used the existing target list instead |
| auto3 initial attach status | Ownership and CLI gating were correct, but CPU stayed `unknown` until the first Continue/poll. auto4 publishes the existing Cortex-M attach halt-poll result before `cur_target` assignment; no extra CPU read |
| Legacy isolated radio helper | The old synthetic test assumes streaming through an unattached GDB session. That conflicts with the new priority gate; it now refuses automatic builds before injecting data. Historical v0.1.0 results remain historical |

The Wi-Fi block-acknowledgment `ssn` logs alone were not used to diagnose a bad
adapter. Espressif describes these as auxiliary BA logs. No AMPDU compatibility
setting was changed just to suppress them. [Espressif Wi-Fi FAQ](https://github.com/espressif/esp-faq/blob/master/docs/en/software-framework/wifi.rst).

## Reproduce

Close other telemetry viewers before the deliberate slow-reader test:

```powershell
./scripts/build-offline.ps1
python scripts/check-rtt-peer-recovery.py
```

The pre-build hook regenerates overlays even when PlatformIO reuses CMake's
code model. Vendored source manifests are still checked; no pinned vendor file
is modified. Raw build/flash logs stay in ignored `evidence/*.log`.

From the sibling dashboard checkout, `scripts/check-rtt-coexist-live.py` opens
the actual GUI with only RTT sockets; its action file presses the real CLI
button. Use the separate VS Code profile or Arm GDB to exercise debug controls.
`scripts/check-rtt-cli-live.py --seconds 60 --rounds 5` tests checked CLI alongside
streaming with GDB fully disconnected. See that repository's
`docs/RTT_COEXISTENCE.md` for the full workflow.
