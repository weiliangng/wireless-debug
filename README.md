# Wireless Debug

Actual ESP32 Black Magic Debug with an RTT TCP backend and SCV2 dashboard adapter.

| Tracked source | Pin | Location |
|---|---|---|
| ESP32 Black Magic | `dfa618d7b5d6643f934a917fb210e18aa730c745` | `vendor/esp32_blackmagic` |
| SEGGER RTT V8.58.0 | `4d8feab3150f86f37a9d323ddc88d6cdf5673072` | `vendor/segger-rtt` |

Both are ordinary tracked source trees, with original notices retained. No submodules, binary toolchains, SDK archives or Git LFS downloads are stored here. See [provenance](THIRD_PARTY.md) and [source pins](upstream-lock.json).

Performance changes live separately in `firmware/blackmagic/perf`, its build component and `scripts/prepare-blackmagic.py`. Configuration generates patched compilation units in the ignored build directory. The pinned vendor bytes remain unchanged and are hash-checked by the tests.

## Build

Install/cache the versions listed in [build-tools.lock.json](build-tools.lock.json). The firmware uses PlatformIO 6.1.19, platform `espressif32@6.13.0` and ESP-IDF 5.5.3.

```powershell
platformio run -d firmware/blackmagic
# Build from an already populated local tool cache with network access blocked in Python.
pwsh -File scripts/build-offline.ps1
```

The repository is source-only. An offline build requires those tools and their Python dependencies to be installed beforehand. The script checks cached package versions and prevents pip/component downloads. Keep Windows tool-cache paths short because ESP-IDF linker commands can exceed Windows command-length limits. The default PlatformIO cache path was validated on this PC.

The earlier Arduino mock firmware and its extra toolchain have been removed. Current telemetry forwarding accepts **T4, D2 and L1** only.

## ESP32 endpoints

The real firmware creates AP `WirelessDebug-BMD-RTT`, password `33013401`, at `192.168.4.1`.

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
