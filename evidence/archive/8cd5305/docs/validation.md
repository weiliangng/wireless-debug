> Historical snapshot from commit 8cd5305. Superseded by the current README; the mock firmware is no longer a supported build.

# Isolated validation results

Completed 2026-12-27 on Windows with an ESP32-D0WD-V3 revision 3.1, 4 MB flash,
and a Realtek 8811CU USB Wi-Fi adapter. The replacement ESP32 entered its ROM
loader automatically. The old application was replaced at the user's request.
The test image is intentionally synthetic and has no target I/O.

## Passed

- Eight host tests cover CRLF and fragmented frames, oversized line recovery,
  prefix filtering, invalid metadata, queue bounds, stale data and send timeout,
  partial source reset, real TCP source/viewer reconnects, and production
  dashboard W1 parsing. T1/T2/T3/T4 also pass the production field parsers.
  D1/D2/L1 tests cover envelope acceptance, not complete diagnostic schemas.
- `platformio run` with `espressif32@7.0.1` built the classic `esp32dev` image.
  Final upload rebuilt the corrected nonblocking TCP send path and verified its
  flash hash. Final application binary is 779824 bytes including image overhead.
- The USB adapter joined `WirelessDebug-TEST-95D759` at source `192.168.4.2`.
  The radio script explicitly pinned Windows interface index 21 with
  `IP_UNICAST_IF` and source binding. It checked the ESP32's mock status first.
- Forty synthetic T4 records reached the production dashboard parser in 4.549
  seconds through two viewer sessions. Adapter totals were 45 accepted source
  records, 40 wrapped records, zero bridge drops, zero source failures and zero
  viewer timeouts. Attach/disconnect backlog clearing explains records not
  delivered to a viewer. Full counters are in [radio evidence](../evidence/radio.json).

## Issues found and fixed

The initial AP connection request occurred before the scan had registered the
new AP and failed. A refreshed scan and reconnect succeeded. The radio script
initially lost a space in the Windows interface alias, selecting the built-in
interface. Passing the alias through an environment variable corrected this,
and the successful test records the verified USB interface/source address.

The installed Arduino core inherits a default `availableForWrite()` that does
not report socket capacity. The initial firmware consequently sent no records.
It now uses a nonblocking socket send, closing the viewer after a failed or
partial write so partial records cannot continue on the same connection. The
physical result above was measured after rebuilding and reflashing this fix.

## Remaining gates

No real target was connected. GDB attach, target reset/halt/resume, target flash,
SEGGER RTT ring-buffer extraction and SWD throughput are untested. The current
test firmware provides none of these features. The pinned Black Magic source
still needs its missing ESP32 RTT backend. The target RTT sink file is an
unbuilt integration template. No sustained RF throughput or range claim is made.
W1 timestamps currently represent host receipt/batching, not MCU sample age.

## Final bench state

The ESP32 runs the mock transport image. The USB Wi-Fi adapter remains connected
to its test AP. The built-in Qualcomm adapter remains connected to the user's
usual network. No SCV2, dashboard or ESP-Serial-Bridge source files were modified.
