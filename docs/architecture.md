# Current architecture

This describes **dfa618d-wd-rtt-recover1**. Historical reports retain earlier,
GDB-dependent implementations and their measurements.

## Debugger, server and ELF

```mermaid
flowchart LR
    IDE["VS Code / Cortex-Debug"] --> GDB["Laptop: Arm GDB + matching ELF"]
    GDB -->|"Wi-Fi TCP 2345 / GDB RSP"| BMP["ESP32: Black Magic GDB server"]
    BMP -->|"SWD: GPIO14 DIO / GPIO13 CLK"| MCU["STM32 F407 or G431"]
```

Host GDB resolves expressions, types and source locations. The ELF need not fit
in ESP32 RAM/flash: the server receives bounded memory/programming commands.
Black Magic's target drivers provide SWD memory, flash and run control. The
server exposes one core thread; host RTOS Views separately decodes task lists.

## Telemetry and commands

```mermaid
flowchart LR
    APP["SCV2 existing telemetry / CLI tasks"] <-->|"SEGGER RAM rings"| SWD["ESP32 serialized SWD owner"]
    SWD -->|"64 KiB staging / TCP 19021"| DASH["Dashboard raw RTT"]
    DASH -->|"checked command / 19022"| SWD
    SWD -->|"checked reply / 19022"| DASH
    SWD -->|"read-only ownership / 19023"| DASH
    DASH -->|"explicit Reset & Run / 19024"| REC["Recovery on same SWD owner"]
```

Up-channel 1 carries T4/D2/L1. Down-channel 0 carries CLI requests and up-channel
0 replies. SEGGER supplies RAM layout/ring operations, not Wi-Fi or expression
evaluation. Black Magic accesses rings through SWD; the backend bridges to TCP.
Publishers consume target code/RAM/CPU, and collection consumes SWD/bus time.

## One SWD owner

GDB, `wd_rtt_service.c` and explicit recovery execute through the serialized
GDB/SWD task. The TCP sender is separate. Independent Core-1 SWD polling was
discussed but not implemented: AP/cache/wire state must not race scans/flash.

Autonomous discovery permits G431 ID 0x468 / 128 KiB and SRAM
0x20000000..0x20008000. Its adapter allows ring RAM access plus narrow read-only
identity checks, not flash/peripheral/DHCSR/DEMCR writes. Debug/system power
requests do not attach/halt/resume/reset the CPU. It borrows a compatible
debugger AP and rebinds after scan/reset/error. F407 does not use this allowlist.

RTT runs between complete GDB operations, not inside partial RSP packets/ACK
exchanges or flash operations. GDB owns execution. Every open GDB TCP session,
including detached sessions, excludes CLI. Unsent CLI bytes are cancelled on
takeover; already delivered commands may execute. No automatic retry exists.

## Status and explicit recovery

19023 supplies receive-only WD-STATUS/1 newline JSON to two clients; incoming
input closes the connection. CPU state reuses GDB's existing observations.
Without GDB it deliberately says unobserved. No extra DHCSR/DFSR reads clear
sticky flags. Status and telemetry are asynchronous, not an atomic snapshot.

Explicit 19024 recovery requires no GDB connection, validates SCV2, rescans,
resets and detaches/runs on the same SWD owner. It has no flash/options command
and no automatic retry. GDB wins over queued recovery, but an executing reset
finishes before a new debugger takes over. See [protocol/tests](rtt-coexistence-2026-12-30.md).

## Buffering and failures

SCV2 has a 1,024-byte telemetry ring with whole-batch nonblocking drops. The
ESP stages 64 KiB; capacity checks precede consumption commits. Partial sends
and EAGAIN retain pending bytes. A viewer with queued data and no send progress
is evicted after five seconds; quiet debugger stops are not stalled sends.
Keepalives detect lost peers. Unread accepted TCP bytes may still be lost;
probe resets destroy volatile staging. There is no durable sequence/ACK replay.

More ESP RAM cannot retain snapshots never collected during SWD handover.
Raw RTT uses host receipt timestamps; buffered old data may return in bursts.
TCP retries cannot restore target-rejected offers or span broken connections.

## Source and test scope

Black Magic is pinned at dfa618d7b5d6643f934a917fb210e18aa730c745; SEGGER RTT
V8.58.0 at 4d8feab3150f86f37a9d323ddc88d6cdf5673072. Three historical vendor
integration edits are documented. Further changes are local source/overlays;
generation does not rewrite vendor files and manifests check their hashes.
ESP-IDF 5.5.3 / espressif32 6.13.0 and other external tools are pinned in
build-tools.lock.json. Offline builds need a prepopulated cache.

Local-memory tests compile real SEGGER/BMD with ESP-local buffers and no physical
SWD. Historical mock tests are another category. F407 physical bandwidth, SCV2
CLI/coexistence/recovery and actual IDE checks have separate evidence. The old
synthetic helper refuses incompatible autonomous builds rather than silently
testing the wrong ownership model.
