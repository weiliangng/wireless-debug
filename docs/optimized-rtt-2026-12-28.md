# Optimized ESP32 SWD/RTT measurements, 2026-12-28

## Result

The best sustained small-target result was **195.34 KiB/s of complete records**, including **146.51 KiB/s of 32-bit variable values**, with a **1 KiB target RTT ring**. The 60-second run received all **187486 accepted records**, or **11999104 bytes**, intact. The producer deliberately offered much more than the reader could consume, and counted the skipped offers separately.

A fixed operating point of **112000 bytes/s**, or **109.375 KiB/s**, passed for 60 seconds with **105000 offered, 105000 accepted and 105000 received records**. There were zero target rejections, CRC errors, duplicates, unexplained accepted-record losses, socket errors or final target backlog. Measured producer elapsed time was **0.84%** of the test interval.

UART at 921600 baud with 8-N-1 has a byte capacity of **92160 bytes/s, exactly 90 KiB/s**, before application framing. The maximum small-target record rate was **2.17 times** that capacity. The zero-rejection fixed operating point was **21.5% higher**. The UART calculation uses ten wire bits per byte, as described in [SEGGER's UART throughput documentation](https://kb.segger.com/J-Link_Virtual_COM_Port). Actual UART-to-Wi-Fi bridge throughput was not measured here.

These are measurements on this standalone bench and software version, not a fundamental hardware ceiling or a guarantee for every RF environment.

## Target memory versus throughput

Each lean record is 64 bytes. It contains twelve 32-bit referee variables/counters, a 12-byte magic/run/sequence header, and a 4-byte hardware CRC. Value payload is therefore 48/64 of the total. Narrow referee fields are widened to 32 bits. Repeated snapshots do not imply new referee input at the snapshot rate.

The stream RAM column includes the target ring, 128 bytes of SEGGER state/console storage, and the 64-byte snapshot record. It excludes benchmark counters, its test task and alignment gaps.

| Target ring | Stream RAM | Test duration | Complete records KiB/s | Value payload KiB/s | Relative to UART byte capacity |
|---|---:|---:|---:|---:|---:|
| 256 bytes | 448 bytes | 15 s | 82.95 | 62.21 | 0.92x |
| 512 bytes | 704 bytes | 15 s | 139.38 | 104.54 | 1.55x |
| 1024 bytes | 1216 bytes | 60 s | 195.34 | 146.51 | 2.17x |

Every accepted record in these runs arrived intact. The saturation producer offers sixteen records each millisecond to keep the reader busy. Full target rings reject offers without blocking. In the 1 KiB run, 960000 offers produced 187486 accepted records and 772514 counted rejections. Capacity checks skip snapshot/CRC construction for offers already known not to fit.

The **512-byte ring is the smallest tested configuration that exceeded UART**. The 1 KiB ring gave higher throughput and more burst tolerance. Both remain small enough to merit a real SCV2 integration/build measurement; SCV2 fit and runtime behavior have not been validated by this F407 test.

For comparison, a separate large-buffer transport stress test reached **268.42 KiB/s**, with 505 accepted 8192-byte records received intact. That test uses a 32 KiB target ring and an 8 KiB record containing generated padding. It is a transport ceiling check, not the useful-variable bandwidth or the recommended small-footprint configuration.

## Fixed-rate and buffering tests

| Test | Duration | Offers | Accepted/received | Target rejections | End-to-end integrity |
|---|---:|---:|---:|---:|---|
| 1 KiB ring, 112000 B/s, constant 1 ms polling | 60 s | 105000 | 105000 | 0 | Passed |
| 1 KiB ring, 128000 B/s, constant 1 ms polling | 60 s | 120000 | 119957 | 43 | All accepted records intact |
| 512-byte ring, 96000 B/s, constant 1 ms polling | 60 s | 90000 | 87586 | 2414 | All accepted records intact |
| 1 KiB ring, 32000 B/s, PC reads paused for 2 s | 20 s | 10000 | 10000 | 0 | Passed |
| 1 KiB ring, 96000 B/s, PC reads paused for 2 s | 20 s | 30000 | 28199 | 1801 | All accepted records intact |

All rows had zero CRC errors, duplicates, unexplained accepted-record losses, socket errors, trailing partial data and final target backlog. A passed integrity check allows deliberate producer rejections under overload. The table keeps those rejections visible rather than labeling them loss-free producer operation.

At 32000 B/s, the two-second PC pause increased the ESP32 staging high-water level to **52544 bytes** and preserved every offer. At 96000 B/s, the pause exceeded the staging capacity, the ESP32 ring reached **65536 bytes**, and the reader applied backpressure. The target continued running and counted its skipped offers. There were **zero ESP32 staging write rejections**. All 28199 accepted records arrived after reads resumed.

The zero-rejection 112000 B/s run had a maximum host interarrival gap of **250 ms** despite complete delivery. Host arrival gaps measure Wi-Fi/TCP/host batching, not one-way sample latency. The MCU and PC clocks were not synchronized.

Constant 1 ms polling improves small-buffer behavior, but does not eliminate every burst overrun at higher offered rates. The 128000 B/s case still rejected 43/120000 offers. The validated zero-rejection point is the 112000 B/s row, not the maximum saturated-reader figure.

## Final implementation

The probe identifies as `dfa618d-wd-rtt4-perf`. The pinned vendor source files remain byte-for-byte unchanged. `scripts/prepare-blackmagic.py` generates reviewable compilation overlays from them.

- ADIv5 block reads use posted AP reads, followed by a final DP RDBUFF read. They flush and readdress at 1 KiB TAR boundaries. Unsupported transports, minimal DPs, and unsuitable alignments retain the original path.
- Consecutive bulk AP transactions omit unnecessary trailing idle clocks. Ordinary accesses and the final RDBUFF access retain the existing eight idle clocks. There is no persistent streaming-mode flag to leave set after an exception.
- Classic ESP32 SWD uses direct GPIO registers and output-enable changes for turnaround. Input remains enabled. GPIO edge timing still enforces the configured timing limit.
- Divider zero selects the TAP's existing fast bit loop. The ESP32 already supplies timing in the GPIO wrapper, so initializing volatile software-delay counters for every bit was unnecessary.
- The single selected up-channel reader fetches its live address, size, head and tail without unused channel descriptors/name/flags. It still validates the control-block header on each poll. Target addresses and sizes are not cached across polls.
- While streaming, GDB halt status is checked on a 10 ms schedule between read bursts. Scheduler/watchdog yields occur periodically rather than after every chunk. Burst duration and network traffic can add debugger response time.
- ESP32 CPU operation is 240 MHz with a 1 kHz FreeRTOS tick. Constant 1 ms RTT polling is configured by the benchmark.
- The ESP32 keeps a 64 KiB single-producer/single-consumer staging ring. A separate task sends contiguous chunks to TCP. Partial sends and EAGAIN retain pending bytes, and there is no 100 ms send-stall disconnect policy.
- The RTT reader checks local capacity before consuming target bytes. With one producer and a sender that only frees storage, that capacity cannot shrink while the SWD read runs. Full staging pauses extraction instead of silently dropping consumed target data.

Receive-only RTT remains on TCP 19021, channel 1. GDB remains on TCP 2345. Network RTT input is discarded. GDB and SWD access remain serialized in the probe task.

RTT polling still runs inside the optimized GDB/SWD owner loop. Only TCP sending is in a separate task, and neither task is explicitly pinned to a core. A dedicated Core 1 RTT poller/SWD broker has not been implemented. That change would need coordinated target lifetime and SWD ownership rather than concurrent unsynchronized GDB/RTT access. `TCP_NODELAY` is enabled on the raw RTT socket. Telemetry is not wrapped in GDB RSP hex packets.

There is no explicit `esp_wifi_set_ps(WIFI_PS_NONE)` call. This firmware runs in SoftAP mode; Espressif documents the modem-sleep behavior for station mode in its [Wi-Fi driver guide](https://documentation.espressif.com/projects/esp-idf/en/v5.5.6/esp32/api-guides/wifi.html). No 348 KB/s result has been demonstrated by this suite, and a dedicated task alone does not establish that rate.

## Target footprint and CPU measurement

From the MinSizeRel linker map, retained SEGGER code/constant sections occupy **553 flash bytes**, and its control block plus small unused console buffers occupy **128 RAM bytes**. The RAM accounting is 96 bytes of control block and two 16-byte console buffers.

Ring plus SEGGER state plus snapshot storage therefore totals 448, 704 or 1216 bytes for the three configurations. The benchmark additionally has 304 bytes of counters/configuration variables before alignment, a 256-word/1024-byte task stack allocated from the existing FreeRTOS heap, and its task control block. A production integration should reuse an existing telemetry task instead of adding this benchmark task.

The standalone producer/task function occupies 824 flash bytes, including snapshot, hardware-CRC, initialization, counters and drain/idle test machinery. Small strings and shared library dependencies are additional. This is not an exact incremental flash measurement for the production SCV2 application.

The 1 KiB saturated run measured **1.87% producer elapsed time**. The zero-rejection operating point measured **0.84%**. DWT windows include producer work, benchmark counter updates and interrupt/preemption delay. They exclude other task/RTOS costs and are not a measurement of whole-application CPU disturbance or all SWD bus contention. The smallest observed free stack in the final lean runs was 211/256 words, corresponding to 180 bytes of observed task-stack use. This is a measurement, not a recommendation to allocate only that amount.

The F407 CRC peripheral is exclusively used by the standalone integrity generator during the test. Production code must coordinate that resource or choose a suitable checksum policy. There is no target printf formatting or software CRC table in the lean producer.

## Setup and reproduction

- Standalone F407 DevC, with actuator CAN, motors and launcher disconnected as confirmed by the user. Normal actuator/control task startup is bypassed by the bench profile.
- F407 clock 168 MHz. SWD scan reports the STM32F40x M4 family.
- ESP32-D0WD-V3 rev 3.1, GPIO14 to SWDIO, GPIO13 to SWCLK, common ground. No NRST wire is required by this software-reset test.
- Realtek USB Wi-Fi adapter `Wi-Fi 5`, source 192.168.4.2, to ESP32 AP 192.168.4.1. Both GDB and RTT sockets were observed using that source. Internal Qualcomm Wi-Fi retains the preferred internet route, with metric 30 versus USB metric 50.
- Actual SEGGER RTT V8.58.0 and the pinned ESP32 Black Magic sources. ESP-IDF 5.5.3, PlatformIO platform espressif32@6.13.0, GNU Arm 14.3.1 from STM32CubeCLT 1.22.0.

The high `--frequency 120000000` request is a **software timing ceiling, not a measured 120 MHz SWCLK signal**. It removes inserted delay. GPIO execution, protocol work and scheduling determine the real clock and throughput. No wire-clock measurement was performed.

```powershell
# Uses the previously installed, pinned local tool cache. No toolchain is bundled.
pwsh -File scripts/build-offline.ps1

# In the matching robot_firmware checkout, after applying the exported bench patch if needed.
cmake --preset RTTLean1K
cmake --build --preset RTTLean1K --parallel 8
```

Run these from wireless-debug, only with the authorized standalone board connected. The first command flashes the selected bench image. Use `--skip-load` only when the exact selected ELF is already loaded.

```powershell
# Saturated-reader measurement, matching the 60-second maximum-rate result.
python scripts/robot-rtt-stress.py --profile RTTLean1K --frequency 120000000 --batch-ms 1 --frames-per-batch 16 --poll-max-ms 16 --only-size 64 --phase-ms 60000 --output evidence/repeat-max.json

# Validated zero-rejection producer operating point.
python scripts/robot-rtt-stress.py --profile RTTLean1K --skip-load --frequency 120000000 --batch-ms 4 --frames-per-batch 7 --poll-max-ms 1 --only-size 64 --phase-ms 60000 --output evidence/repeat-112000Bps.json

# Deliberately stop PC reads without closing the connection.
python scripts/robot-rtt-stress.py --profile RTTLean1K --skip-load --frequency 120000000 --batch-ms 2 --frames-per-batch 1 --pause-seconds 2 --only-size 64 --phase-ms 20000 --output evidence/repeat-pause.json
```

`integration/robot-firmware-rtt.patch` contains the target changes, and `integration/robot-firmware-bench.json` pins the required robot base commit and source hashes. Its application was dry-run checked against the clean index. The existing working checkout already has the patch changes.

The offline probe build passed with pip/component downloads disabled and non-loopback Python socket connections blocked. All **18 host/native tests passed**, including posted-read ordering, 1 KiB address boundaries, injected faults, fallback cases, ring rollover/full/partial-retry behavior, parser corruption and pinned-source integrity. The final radio self-test also verified twenty T4 records through the W1/production-parser path, and twenty retained records delivered after reconnecting a viewer.

## Evidence and limits

Each JSON has its matching `.gdb.txt` log, target ELF SHA256, actual polling settings, interface/source address, producer counters and integrity results.

- `evidence/optimized-v4-lean256-maxclock.json`
- `evidence/optimized-v4-lean512-maxclock.json`
- `evidence/optimized-v4-lean1k-60s.json`
- `evidence/optimized-v4-large-ring-maxclock.json`
- `evidence/optimized-v4-lean1k-112000Bps-poll1-60s.json`
- `evidence/optimized-v4-lean1k-128000Bps-poll1-60s.json`
- `evidence/optimized-v4-lean512-96000Bps-poll1-60s.json`
- `evidence/optimized-v4-lean1k-pause-buffered.json`
- `evidence/optimized-v4-lean1k-pause-backpressure.json`
- `evidence/optimized-v4-radio-selftest.json`
- `evidence/optimized-rtt-summary.json` contains the cross-checked results, source/ELF hashes and flashed firmware hash. The final offline rebuild produced the exact flashed binary.

This test uses real referee firmware variables and receive counters. The external UART sender's origin was not identified. The board was not running its normal actuator/control tasks. Full robot workload, range/interference testing, SCV2 firmware fit and SCV2 binary-to-dashboard schema integration remain untested. The existing CSV T4/W1 path was separately revalidated.

TCP retransmission applies while the connection remains established. There is no application acknowledgement/replay guarantee across a broken connection or ESP32 reset. Staging high-water and minimum-heap counters are since probe boot, rather than reset for each run. The suite reached a full 64 KiB staging ring, with zero staging-write rejections and more than 80 KiB minimum reported free heap.

The DevC is left detached from GDB in the **RTTLean1K standalone bench image**, with the referee receiver and bench idle loop running and actuator tasks disabled. Restore normal robot firmware explicitly before robot service. Source changes and evidence are local and uncommitted.
