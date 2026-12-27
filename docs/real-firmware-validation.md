# Real firmware validation, 2026-12-27

## Sources and build

The repository tracks the complete Ebiroll ESP32 Black Magic tree at `dfa618d7b5d6643f934a917fb210e18aa730c745` and SEGGER RTT tag V8.58.0 at `4d8feab3150f86f37a9d323ddc88d6cdf5673072`. The actual ESP-IDF firmware builds with the upstream RTT engine, a new TCP backend, the real SEGGER library and the SCV2 RTT sink. The sink is compiled for the ESP32 bench, not for an SCV2 ARM application.

The built program uses 937155 bytes of flash and 43460 bytes of static RAM. Upload to the ESP32-D0WD-V3 revision 3.1 on COM5 succeeded with flash hash verification. File sizes and hashes are recorded in `evidence/blackmagic-firmware.json`.

## Physical radio and software path

The Realtek USB adapter, Windows Wi-Fi 5, joined WirelessDebug-BMD-RTT at 192.168.4.2, interface index 21. The test explicitly bound both source IPv4 and IP_UNICAST_IF. The built-in Qualcomm adapter, Wi-Fi, remained the normal internet route through 192.168.1.254.

The real GDB server answered qSupported and monitor version. RTT enable, status and disable commands completed. The local-memory self-test then sent twenty synthetic T4 records through SEGGER_RTT_Write, the actual SEGGER ring, the upstream BMD control-block search and poll_rtt reader, TCP 19021, the W1 adapter and the pinned production dashboard parser. All twenty records matched the fixture. The ring drained and the connected-viewer run reported zero transport drops.

With the viewer disconnected, twenty further records drained successfully and the transport reported twenty drops. GDB still answered version afterward. Repeated runs reconnected to both GDB and RTT sockets successfully. See `evidence/blackmagic-radio.json`.

This tests the actual SEGGER and Black Magic implementations with a bounded local-memory target callback. No external SWD target was used. It does not prove physical SWD, SCV2 attachment, breakpoints, target flashing, target firmware timing or real target RTT throughput.

## Offline build

The source-only offline build script passed using the separately installed tool cache recorded in build-tools.lock.json. Pip indexes and the IDF component manager were disabled, and a sitecustomize guard blocked Python connections outside loopback. All eleven standard-library host tests passed, including a test that verifies the network guard itself, vendored source hashes, production dashboard parsing, fragmentation, oversize recovery, filtering, bounded queues and TCP reconnects.

The first guarded compile completed, then caught PlatformIO's post-build update lookup. The script now postpones that lookup and exits successfully under the guard. A separate attempt using an expanded tool bundle in a longer cache path hit Windows' command-length limit at IDF linking. The supported default cache path completed the build. The tool bundle and mock firmware were subsequently removed at the user's request to keep the repository small.

Offline builds require matching tools to be installed or cached beforehand. The repository does not include compiler, SDK or Python binaries. The earlier Arduino mock project and its compatibility path have been removed. Current forwarding accepts T4, D2 and L1.

## Remaining gates and bench state

The ESP32 runs the real Black Magic + RTT bench firmware. Target wiring remains unsoldered. The local-memory bench command refuses to run while a real target is attached. RTT target reads normally require an active GDB session and attached target. Actual SCV2 emission through SEGGER RTT and its physical SWD transport remain unvalidated.

W1 timestamps represent host receipt and batching. They do not describe target sample age or SWD latency. The default AP password and GDB endpoint are intended for the local bench. No SCV2 or production dashboard files were changed.

## Local artifact retention

The final binaries and ELF are saved outside the source repository under %LOCALAPPDATA%/WirelessDebug/artifacts/blackmagic. The generated in-repository build cache was removed after the last flash and radio test. It is recreated by the documented build command.
