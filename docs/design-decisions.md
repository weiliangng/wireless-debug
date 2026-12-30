# Requirements and design decisions

Current chat checkpoint. Historical experiments remain in their ledgers;
discarded prototypes are not current requirements. No Live Watch or replacement
debug stack is implemented by this checkpoint.

## Requirements

- Wireless flash/debug, telemetry and CLI with inexpensive classic ESP32 / STM32 SWD.
- Keep normal Internet on internal Wi-Fi and dedicate USB Wi-Fi to the probe.
  Follow the serial bridge's per-device naming and password 33013401 convention
  without conflating its W1 transport with raw RTT.
- Integrate SCV2's T4/D2/L1 and full text handlers; investigate throughput on the
  standalone F407 with little target memory.
- Start compatible SCV2 streaming without GDB. Dashboard connection must not
  automatically halt/start/reset the MCU or replace an external debugger.
- Give GDB execution priority. Count accepted transition losses rather than
  introduce competing SWD owners or hidden automatic execution recovery.
- Explicit recovery only in SWD mode with GDB disconnected.
- Pin/track sources, retain failures and build offline from an external cache;
  omit binary toolchains, generated output and duplicate MCU backup binaries.
- Work directly: no OpenCode, worker or subagent is part of this workflow.

## Decisions retained

| Decision | Reason / consequence |
| --- | --- |
| GDB server on ESP32 | Preserve working TCP 2345 Black Magic drivers; laptop GDB owns ELF/types |
| SEGGER RAM rings | Efficient sequential transfer, bounded small memory; publisher code/RAM/CPU required; no durable delivery |
| Mirror SCV2 UART formats | One telemetry schema and existing dashboard parser |
| Separate telemetry and checked CLI channels | Avoid mixed records/replies; CRC/IDs detect bad framing and mismatched replies |
| One serialized SWD owner | GDB wins; no background race with partial RSP, flash or AP state |
| CLI only after GDB TCP closes | Avoid commands delayed behind debugger stops; detach alone is insufficient |
| Autonomous adapter is memory-only and SCV2 allowlisted | No silent CPU control or guessed RAM map for another target |
| Separate TCP sender / 64 KiB staging | Finite network-stall tolerance; cannot cover target-ring overflow |
| No automatic CPU recovery | Preserve debugger intent; probe power loss while halted can require user action |
| Explicit Reset & Run exception | User-requested identify/rescan/reset/run; UI + probe gating, no flash/options/retry |
| Normal reset catch off | Physical reset boots normally; deliberate IDE Reset catches temporarily |
| Guarded synchronous SCV2 IDE reset | vRun, register/frame/data-cache flush and vector PC check avoid starti event races; no MI-mode toggling |
| Deduplicated backups | Content hashes + SQLite index + per-run identity/verification; no fixed-board UID allowlist |
| Source-only offline repo | External tool cache; complete source and version metadata tracked |
| Pre-build overlay refresh | Preserve provenance and prevent stale generated-code reuse |

## Consequences and corrections

Three-signal SWD supplies no NRST, VTref/level translation, SWO or ETM. Software
reset and tested G431 options work; universal ST-Link feature parity does not
follow. Host debug information can grow without increasing the load image.
SCV2 symbol reconstruction was a one-time checked metadata match, not a
substitute for a matching build after source changes.

Requested SWD frequency controls software timing; 120 MHz requested is not a
scoped waveform. Bulk/record bytes, useful values, target rejections and missing
accepted records are separate KPIs. UART 921600/8-N-1 is 92,160 B/s theoretical
byte capacity, not a measured UART-to-Wi-Fi A/B result.

RTT is bidirectional, not intrinsically a 100 ms protocol. Producer, SWD poll,
TCP delivery and redraw have different timing. Multi-field reads are not a
coherent snapshot unless the target publishes one.

The user identified shorting SWD wires. Earlier two-ESP32/shared-rail observations
did not establish a measured power fault. Moving a non-scanning USB adapter to
a laptop port restored it without driver changes/reboot; the root cause is unproven.
Handover loss is accepted and measured. Live-probe GDB cleanup can resume a core;
a powerless probe cannot. Physical target hot-plug/brownout/swaps remain partly
unqualified. Lost CLI replies can mean unknown execution; no exactly-once/retry
guarantee exists. Debug/recovery is not a power-stage interlock. Plain sockets
and the documented AP password assume a trusted bench.

## Live Watch research (not implemented)

Paused Watch, Cortex-Debug Live Watch, CubeIDE Live Expressions and RTT telemetry
are distinct paths. IDE live features sample RAM while the host interprets ELF
types. RTT transports published bytes. Existing RTT RAM access is not native
arbitrary-expression support.

The server accepts one GDB client. Cortex-Debug starts a second laptop GDB for
live reads. Supporting it needs compatible session state, attach/detach effects,
events, ownership and serialized reads; another socket alone is insufficient.
No GDB executable needs to run on ESP32.

References found in this chat:

- [Koendv memwatch PR #1655](https://github.com/blackmagic-debug/blackmagic/pull/1655)
  and [experimental release](https://github.com/koendv/blackmagic-firmware/releases/tag/memwatch):
  up to eight address-based 32-bit integer/float watches and nonhalting serial
  output. The release repo is archived. It is not native Cortex-Debug integration
  or an ESP32 drop-in. Reported F411 rates/footprint are not our measurements.
- [Cortex-Debug implementation discussion](https://github.com/Marus/cortex-debug/issues/810):
  existing typed UI and second-GDB approach.
- [OpenOCD GDB server](https://github.com/openocd-org/openocd/blob/master/src/server/gdb_server.c)
  and [ST's fork](https://github.com/STMicroelectronics/OpenOCD): open-source
  references. ST's official [ST-LINK GDB server is proprietary](https://community.st.com/stm32cubeide-mcus-28/stlink-gdb-server-source-code-13753).
  The independent [stlink tools](https://github.com/stlink-org/stlink) are a
  different project; st-util alone is not proof of Live Watch compatibility.
- [CMSIS-DAP TCP in OpenOCD](https://openocd.sourceforge.io/doc/html/Debug-Adapter-Configuration.html):
  alternative with the server on PC and ESP32 as DAP adapter; it moves the
  server rather than adding a required layer to Black Magic.
- [Hybridlink](https://github.com/STM32World/hybridlink): open-source ST-Link-like
  USB firmware for STM32 probes, not ESP32-WROOM Wi-Fi firmware.

Unselected options: read-only endpoint/custom panel; background GDB sessions in
Black Magic/native Live Watch; or OpenOCD + Wi-Fi DAP. The last also needs a plan
to preserve autonomous dashboard RTT/CLI/ownership. Effort/rate estimates are
planning estimates, not measured features. Pointer lifetimes, stack locals,
RAM allowlists and consistency need explicit limits. This record authorizes no
migration by itself.
