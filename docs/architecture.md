# Architecture

The repository contains a complete pinned ESP32 Black Magic source tree and the complete SEGGER RTT V8.58.0 target source tree. See `upstream-lock.json` and `vendor/source-manifest.json` for revisions and file hashes.

## Real probe

The `firmware/blackmagic` project uses ESP-IDF 5.5.3 through the pinned PlatformIO platform 6.13.0. It compiles upstream target drivers including STM32G4 support in `main/target/stm32l4.c`. The local CMake patch enables the upstream RTT reader. The original `rtt_if.h` declares the platform API. Wireless Debug supplies that API's TCP implementation.

The actual GDB server listens on TCP 2345. GDB owns target memory access and calls the upstream RTT polling code while the target runs. RTT normally requires an attached target and an active GDB session. It is not currently an autonomous reader after GDB detaches.

Only RTT up-channel 1 enters an eight-chunk queue. Enqueue never waits on Wi-Fi. A separate FreeRTOS task sends raw bytes on TCP 19021, accepts one client, discards incoming bytes and yields at least one tick. A partially sent chunk is completed within a 100 ms send deadline or the client is closed. Full queues and absent viewers count transport drops. Upstream advances the target ring read pointer before transport delivery, so drops are possible and visible through the backend counter. The stream carries raw bytes and no target-side drop counters.

The host adapter filters complete printable allowlisted CSV records and adds W1 envelopes for the existing dashboard. Receipt and preparation timestamps are host monotonic times. They do not measure MCU generation time or SWD latency.

## Local-memory bench

`monitor rtt_selftest` is available only with no attached target. It initializes the real SEGGER control block and a 2048-byte channel-1 ring through `integration/scv2_rtt_sink.c`. It emits twenty synthetic T4 records through the real `SEGGER_RTT_Write`, invokes the actual Black Magic control-block search and `poll_rtt`, and checks that the ring is drained. The 4800-byte stream wraps the ring more than twice.

The target memory callbacks permit only the local control block and its up buffers. They copy memory on the ESP32 and perform no SWD transactions. GDB remains the only task executing the RTT engine, avoiding concurrent changes to its global state. The bench disables RTT and resets its search/channel selection afterward.

This validates the SEGGER/BMD memory-layout contract, control-block search, ring wrap, reader tail updates, RTT TCP backend, GDB commands and dashboard protocol path. It does not validate physical debug access, SCV2 firmware timing or flash operations.

## Physical target gate

The target connections remain unsoldered. Verify actual SWDIO, SWCLK, GND, logic reference and power ownership against both boards before wiring. The compiled classic ESP32 preset assigns SWDIO to GPIO14 and SWCLK to GPIO13. This is configuration information, not evidence of physical wiring.

The next physical test must verify target identity and matching ELF before interpreting named memory. Actual attach, breakpoints, target flash, RTT throughput and record identity against SCV2 USB telemetry still require bench validation. The real SEGGER source and sink have been compiled by the ESP32 bench, but are not yet integrated into an SCV2 ARM application.

## Source-only offline scope

The repository tracks sources and tool-version metadata. Per the user's size preference, it excludes binary toolchains, SDK archives and the earlier Arduino mock firmware. Offline compilation requires a prepopulated tool cache matching build-tools.lock.json. The offline script disables Python outbound connections, pip indexes and the IDF component manager. No sibling checkout or GUI dependency is needed for the host tests. Windows tool-cache paths must be kept short enough for the IDF link commands.
