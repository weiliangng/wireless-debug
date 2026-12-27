# F407 wireless RTT bandwidth test, 2026-12-27

## Result

The real F407 SWD/SEGGER RTT path passed a 60-second soak at **1024 bytes every 100 ms**, or **10 KiB/s**. All **600/600 frames**, **614400 bytes**, arrived with zero CRC errors, padding errors, duplicates, unexplained accepted-frame losses or socket errors. The final target RTT backlog was zero.

The actual robot referee UART was receiving data. Snapshot counters advanced during the run. Example fields included robot_id=101, HP=350, power_limit=80 and buffer_energy=60. Each frame contains real referee snapshots plus generated deterministic padding for bandwidth load. The origin of the external referee UART sender was not identified.

## Setup

- User confirmed a standalone F407 DevC with actuator CAN, motors and launcher disconnected.
- ESP32 Black Magic connected through GPIO14/SWDIO, GPIO13/SWCLK and common ground.
- Realtek USB Wi-Fi adapter, Wi-Fi 5, source 192.168.4.2. Both GDB TCP 2345 and RTT TCP 19021 were observed using that source address.
- Internal Qualcomm Wi-Fi remained the normal internet adapter.
- Actual SEGGER RTT V8.58.0 and upstream BMD reader. The probe reported non-halting memory I/O on RTT channel 1, polling at 8–64 ms.
- A 32768-byte target ring, nonblocking SKIP policy and one frame offered per 100 ms.
- Normal robot task startup is bypassed by the opt-in RTTStress profile. The normal Debug profile was also rebuilt and retained the original 162008 text / 772 data / 118944 bss size totals.
- The latest bench build uses 98632 flash bytes and 108712 main-SRAM bytes, with the 64 KiB CCM region unused.

## Ten-second-per-size sweeps

Each entry is target-accepted / target-offered frames. **Every accepted frame arrived intact** in both sweeps. Nominal SWD limits are requested values, not oscilloscope measurements.

| Frame bytes per 100 ms | Offered KiB/s | Requested 100 kHz SWD | Requested 1 MHz SWD |
|---|---:|---:|---:|
| 128 | 1.25 | 100/100 | 100/100 |
| 256 | 2.5 | 100/100 | 100/100 |
| 512 | 5 | 100/100 | 100/100 |
| 1024 | 10 | 38/100 | 100/100 |
| 2048 | 20 | 16/100 | 68/100 |
| 4096 | 40 | 8/100 | 32/100 |
| 8192 | 80 | 3/100 | 16/100 |

At 100 kHz the mixed-rate, drain-inclusive goodput was 2.35 KiB/s. At 1 MHz it was 6.85 KiB/s. These values include low-rate phases and drain gaps and describe mixed-rate delivery.

Larger offers were rejected by the target ring when it filled. Those rejections are intentional nonblocking overload drops. All accepted frames were accounted for at the host. A ten-second loss-free phase can still use spare ring capacity, so the separate soak was used to validate the 1 KiB operating point.

## Sixty-second soak

- Requested SWD limit 1 MHz.
- 1024-byte frames at 100 ms target intervals, for 60000 target milliseconds.
- Offered 600, accepted 600, received 600.
- Target rejections 0, unexplained accepted-frame losses 0, final pending bytes 0.
- TCP bytes 614400, approximately 10.01 KiB/s measured between first and last host records.
- CRC errors 0, deterministic padding errors 0, duplicates 0, socket errors 0.
- Maximum observed frame generation + CRC + enqueue time was 1.999 ms at 168 MHz. This includes task preemption. RTT-write cost was not isolated.
- Host arrival gap median 94.0 ms and maximum 593.0 ms. Delivery was bursty despite 100 ms generation. MCU and PC clocks were not synchronized, so these values measure interarrival gaps only.

For initial deployment, 512 bytes per 100 ms at the tested 1 MHz request gives margin for other debug traffic. The 1024-byte operating point passed this bench soak. Offers of 2048 bytes per 100 ms exceeded the measured path's sustained capacity during the sweep. Range, interference and a fully loaded robot application were not tested.

## Retry semantics

TCP retries packets while the connection remains established. The target RTT producer does not retry a rejected frame and never waits for Wi-Fi. Sequence numbers, CRCs and final accepted counters expose the difference. A TCP disconnect has no application replay guarantee. The 100 ms interval alone cannot guarantee lossless delivery above link capacity.

## SCV2 memory check

The available SCV2 MinSizeRel ELF has about 4004 application-flash bytes free under its 116 KiB application region, and about 1600 RAM bytes beyond the current static layout and reserved heap/stack. This is tight for a useful RTT ring, rather than proof that no minimal RTT configuration could fit. SCV2 firmware was not changed or programmed in this task.

## Reproduction and evidence

- robot_firmware/docs/WIRELESS_RTT_BENCH.md describes the opt-in profile.
- scripts/robot-rtt-stress.py performs the real GDB flash/run and receive check.
- evidence/robot-rtt-100khz.json and its GDB log.
- evidence/robot-rtt-1mhz.json and its GDB log.
- evidence/robot-rtt-soak-1kb.json and its GDB log.
- Fifteen host tests passed, including fragmentation, CRC corruption, resynchronization, largest frame, vendored source checks and the earlier W1 pipeline tests.

The phase-mask selection option was added after the two sweeps for the soak. Each result records its exact ELF SHA256. The default seven-phase behavior and frame schema are unchanged.

The DevC is left in the standalone RTT bench image. It is detached from GDB, with the referee receiver and bench idle loop running and actuator task startup disabled. It must be explicitly restored to normal robot firmware before robot service. Source changes and results are local and uncommitted.

## Initial smoke diagnostic

The initial smoke collector recorded WinError 10038 when its own shutdown closed a socket while the receiver thread was waiting. The collector now suppresses this expected shutdown exception. Both full sweeps and the soak completed with empty socket-error lists. The original smoke evidence is retained.
