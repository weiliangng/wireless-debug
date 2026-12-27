# Architecture and source audit

The audit pins Ebiroll/esp32_blackmagic to
`dfa618d7b5d6643f934a917fb210e18aa730c745`.
Its [README](https://github.com/Ebiroll/esp32_blackmagic/tree/dfa618d7b5d6643f934a917fb210e18aa730c745)
documents classic ESP32 WROVER-KIT support and GDB TCP 2345.
Its [CMake source](https://github.com/Ebiroll/esp32_blackmagic/blob/dfa618d7b5d6643f934a917fb210e18aa730c745/main/CMakeLists.txt)
explicitly excludes rtt.c because the platform has no rtt_if.h backend.
The [stm32l4.c target driver](https://github.com/Ebiroll/esp32_blackmagic/blob/dfa618d7b5d6643f934a917fb210e18aa730c745/main/target/stm32l4.c)
includes STM32G4 support. That source support is not proof of SCV2 attachment or
flash correctness. The real upstream ESP-IDF firmware has not been built here.
This repository's successful Arduino build applies only to the isolated test image.

## Work still required for real debugging

1. Build the pinned real Black Magic port for the verified classic ESP32 board.
   Review GPIOs against actual board labels and boot strapping before wiring.
2. Implement its RTT platform backend and bounded polling in the GDB server loop.
   Expose the selected up-channel on a dedicated raw TCP endpoint. Disconnects
   and a stalled viewer must not block SWD/GDB service. Merely enabling an RTT
   build definition does not implement this backend.
3. Add SEGGER RTT to SCV2 under its applicable license. Emit the existing complete
   LF-terminated telemetry records into a nonblocking RTT up-buffer without
   changing record order or control-loop timing. Keep command input separate.
4. Confirm target MCU, matching ELF and RTT control-block location. Validate real
   record identity against the existing USB capture and test reconnects.
5. Validate GDB attach, breakpoints and memory reads with SCV2 in a safe bench
   state. Target reset, halt, resume and flashing need a separately authorized
   hardware test. Software simulations cannot establish these results.

## Wiring gate

Connections are currently unsoldered. Before powering a wired prototype, record
the physical ESP32 header pins and SCV2 SWDIO, SWCLK, GND, VTref and optional NRST
connections from their actual schematics/labels. Use matching logic levels and a
common ground. Decide target power ownership explicitly to avoid backfeeding.
Do not use the WROVER-KIT preset's GPIO numbers as evidence of current wiring.

## Dependencies and licensing

No Black Magic or SEGGER source is vendored here. The inspected Black Magic
target source is GPL-3.0-or-later. A derived firmware must preserve its applicable
license and source obligations. SEGGER RTT is a separate target-side dependency
whose distribution terms must be reviewed for the actual version used. This
prototype does not require J-Link software or a J-Link probe. Host tests import
the user's existing dashboard checkout without copying it into this repository.
The local serial bridge provides W1 conventions, AP/password conventions and
the reproducible pinned `espressif32@7.0.1` build convention.
