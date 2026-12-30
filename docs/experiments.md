# Complete experiment ledger

This ledger inventories **32 physical-SWD transfer JSON files**, **4 local-memory radio runs**, **1 archived mock-radio run**, and **1 incomplete GDB-only trial**. All **57 source JSON artifacts** are classified at the end; provenance/summary files are not counted again as independent transfers.

Both the first implementation and intermediate optimization variants are retained. Archived mock evidence was recovered from Git commit `8cd5305`; its firmware is no longer supported. Historical reports describe their bench state at that time. The v0.1.0 release subsequently flashed the normal robot Debug application. No board was flashed or benchmark rerun to produce this documentation.

Regenerate with `python scripts/document-experiments.py`; use `--check` to verify generated documentation. Machine-readable counterpart: [experiments-index.json](../evidence/experiments-index.json). Current SCV2/IDE integration results are in [validation](validation-2026-12-30.md).

## Units, scope and outcome rules

- **CLEAN**: all recorded offers accepted/received, recorded integrity checks clear, and no recorded final backlog. **OVERLOAD**: accepted data complete but offers skipped by the nonblocking target ring. **FAIL**: a recorded collector/transport/integrity error, accepted-data loss or backlog. For older files, these are derived labels; the original `integrity_passed` flag is shown separately. **N/R** means not recorded, never zero.
- Target rejections are offers that never entered RTT. Missing accepted records are a separate, more serious delivery loss. `integrity_passed=true` alone does not mean every offered snapshot survived.
- **KiB/s = B/s / 1024**. Record rate includes frame header/CRC. Lean RFL1 records carry 48 value bytes in each 64-byte record. RFS1 bulk frames include generated padding, so their value-only rate is N/R. Files named `128kbps`/`96kbps` use historical names: the recorded offer was bytes/s, not kilobits/s.
- Stored goodput uses first-to-last complete host frame arrival plus one batch interval, including drain. Mixed-size sweep rates include low-rate phases/gaps; they are not sustained-reader ceilings. Failed-run rates are retained in details but excluded from successful throughput comparisons. Total `elapsed_s` also includes setup/GDB work and is a different denominator.
- `batch_ms` schedules the target producer. It is not a forced Wi-Fi transmit interval: the ESP32 sender streams available buffered bytes. The baseline used 100-ms producer batches; optimized runs also use 1/2/4/20-ms schedules.
- Requested SWD frequency is a **software timing limit**. Actual SWCLK was not measured. A 120 MHz request removes inserted delay; it does not establish 120 MHz on the wires. Poll timing is separate from bit timing.
- The normal VS Code profile requests 4 MHz; maximum-rate RTT trials generally requested the 120 MHz software limit. GDB's separately reported flash-programming `KB/sec` figures are retained verbatim and are not RTT variable-read goodput.
- Producer elapsed percentage/cycles include preemption and are not total application CPU utilization. Maximum producer time is snapshot/CRC/enqueue test work, not isolated RTT-write cost. Host arrival gaps are not one-way latency.
- ESP32 staging `high` and `min_heap` are since boot, not reset per run. Queued/sent/rejected/stalls/connection **deltas** use first and final snapshots. Stalls count sender retry events, not lost packets. RTT `100 errors allowed` in GDB logs is a configured tolerance, not 100 observed errors.
- UART 921600 baud / 8-N-1 has a calculated 92,160 B/s = 90 KiB/s byte capacity. With the same 48/64 value framing it would carry at most 67.5 KiB/s of values. An actual UART bridge A/B test was not performed.
- The physical benchmark used standalone F407 profiles with control/actuator task startup bypassed. Normal robot debug/UI results are separate; the benchmark is not a loaded actuating-robot test. Referee input was real received state, but the external sender's origin was unidentified.

## Experiment families and changes exercised

| Stage | What was exercised | Evidence family |
|---|---|---|
| Isolated mock | Synthetic Wi-Fi/T4/W1/parser plumbing and viewer reconnects, before a target was soldered | Archived `8cd5305` mock JSON/reports; no physical RTT/SWD |
| Real SEGGER/BMD local memory | Actual SEGGER ring and BMD reader with an ESP32-local target callback; radio, parsing and no-viewer behavior | `blackmagic-radio`, `optimized-radio-selftest`, `optimized-v4-radio-selftest`, `release-v0.1.0-radio` |
| Baseline F407 | 128..8192-byte / 100-ms mixed sweeps at 100 kHz and 1 MHz requests; 1 KiB soak; 2/4/8/40 MHz-request bulk sweeps | `robot-rtt-*` |
| First optimized / rtt2 | Posted SWD AP-read pipeline, reduced transaction/idle overhead, larger bounded reads, 64 KiB ESP32 staging and retention/backpressure; 512-byte and 1 KiB target rings | `optimized-lean512-*`, `optimized-v2-*` |
| rtt3 | Reduced GPIO/SWD execution overhead; 256/512/1024-byte target-ring tradeoffs, 60-s load/operating-point trials and large-ring padding transfer | `optimized-v3-*` |
| rtt4 | Select the fast no-added-delay TAP loop when divider is zero, avoiding per-bit volatile delay-counter setup; repeat ring sizes, saturation, fixed producer rates and adaptive versus constant polling | `optimized-v4-*` |
| Intentional host stalls | Pause PC reads for 2 s at 32,000 and 96,000 B/s; measure finite-buffer survival, high water and backpressure | `optimized-v4-lean1k-pause-*` |
| Release regression / workflow | Unique AP and CCMP profile, two external RTT load levels, verified normal robot programming, debugger/UI and adapter reconnect | `release-v0.1.0*`, `vscode-panels-*` |

Variant names identify the recorded implementations, not a controlled single-variable causal study. No per-function profiler or wire-clock trace was captured, so observed speedups cannot be apportioned precisely between GPIO, protocol work, polling and RF/scheduling effects.

## All retained physical transfer results

Open a run's JSON for every raw counter. Full conditions, timing, error flags, per-phase results and both ESP32 transport snapshots follow below. Rows with the same rate or file-name variant are retained separately rather than silently deduplicated.

| Run / raw JSON | Experiment | Producer s (phases x each) | Offered | Accepted | Received | Target rejected | Record KiB/s | Value KiB/s | Outcome |
|---|---|---|---|---|---|---|---|---|---|
| [R01](../evidence/optimized-lean512-1mhz.json) | optimized-lean512-1mhz | 1 x 5 | 80,000 | 2,170 | 2,170 | 77,830 | 27.207 | 20.405 | OVERLOAD |
| [R02](../evidence/optimized-lean512-4mhz.json) | optimized-lean512-4mhz | 1 x 15 | 240,000 | 11,340 | 11,340 | 228,660 | 47.247 | 35.435 | OVERLOAD |
| [R03](../evidence/optimized-lean512-maxclock.json) | optimized-lean512-maxclock | 1 x 15 | 240,000 | 16,373 | 16,373 | 223,627 | 68.216 | 51.162 | OVERLOAD |
| [R04](../evidence/optimized-v2-lean1k-maxclock.json) | optimized-v2-lean1k-maxclock | 1 x 15 | 240,000 | 22,905 | 22,905 | 217,095 | 95.527 | 71.645 | OVERLOAD |
| [R05](../evidence/optimized-v3-large-ring-maxclock.json) | optimized-v3-large-ring-maxclock | 1 x 15 | 750 | 396 | 396 | 354 | 210.038 | N/R | OVERLOAD |
| [R06](../evidence/optimized-v3-lean1k-128kbps-60s.json) | optimized-v3-lean1k-128kbps-60s | 1 x 60 | 120,000 | 115,678 | 115,678 | 4,322 | 120.528 | 90.396 | OVERLOAD |
| [R07](../evidence/optimized-v3-lean1k-60s.json) | optimized-v3-lean1k-60s | 1 x 60 | 960,000 | 150,387 | 150,387 | 809,613 | 156.651 | 117.488 | OVERLOAD |
| [R08](../evidence/optimized-v3-lean256-maxclock.json) | optimized-v3-lean256-maxclock | 1 x 15 | 240,000 | 17,840 | 17,840 | 222,160 | 74.403 | 55.802 | OVERLOAD |
| [R09](../evidence/optimized-v3-lean512-96kbps-60s.json) | optimized-v3-lean512-96kbps-60s | 1 x 60 | 90,000 | 81,270 | 81,270 | 8,730 | 84.631 | 63.473 | OVERLOAD |
| [R10](../evidence/optimized-v3-lean512-maxclock.json) | optimized-v3-lean512-maxclock | 1 x 15 | 240,000 | 27,858 | 27,858 | 212,142 | 116.067 | 87.050 | OVERLOAD |
| [R11](../evidence/optimized-v4-large-ring-maxclock.json) | optimized-v4-large-ring-maxclock | 1 x 15 | 750 | 505 | 505 | 245 | 268.421 | N/R | OVERLOAD |
| [R12](../evidence/optimized-v4-lean1k-112000Bps-poll1-60s.json) | optimized-v4-lean1k-112000Bps-poll1-60s | 1 x 60 | 105,000 | 105,000 | 105,000 | 0 | 109.368 | 82.026 | CLEAN |
| [R13](../evidence/optimized-v4-lean1k-128000Bps-poll1-60s.json) | optimized-v4-lean1k-128000Bps-poll1-60s | 1 x 60 | 120,000 | 119,957 | 119,957 | 43 | 124.953 | 93.715 | OVERLOAD |
| [R14](../evidence/optimized-v4-lean1k-128kbps-60s.json) | optimized-v4-lean1k-128kbps-60s | 1 x 60 | 120,000 | 119,940 | 119,940 | 60 | 124.935 | 93.702 | OVERLOAD |
| [R15](../evidence/optimized-v4-lean1k-60s.json) | optimized-v4-lean1k-60s | 1 x 60 | 960,000 | 187,486 | 187,486 | 772,514 | 195.343 | 146.508 | OVERLOAD |
| [R16](../evidence/optimized-v4-lean1k-maxclock.json) | optimized-v4-lean1k-maxclock | 1 x 15 | 240,000 | 46,690 | 46,690 | 193,310 | 194.529 | 145.897 | OVERLOAD |
| [R17](../evidence/optimized-v4-lean1k-pause-backpressure.json) | optimized-v4-lean1k-pause-backpressure | 1 x 20 | 30,000 | 28,199 | 28,199 | 1,801 | 88.113 | 66.085 | OVERLOAD |
| [R18](../evidence/optimized-v4-lean1k-pause-buffered.json) | optimized-v4-lean1k-pause-buffered | 1 x 20 | 10,000 | 10,000 | 10,000 | 0 | 31.247 | 23.435 | CLEAN |
| [R19](../evidence/optimized-v4-lean256-maxclock.json) | optimized-v4-lean256-maxclock | 1 x 15 | 240,000 | 19,909 | 19,909 | 220,091 | 82.949 | 62.211 | OVERLOAD |
| [R20](../evidence/optimized-v4-lean512-96000Bps-60s.json) | optimized-v4-lean512-96000Bps-60s | 1 x 60 | 90,000 | 85,793 | 85,793 | 4,207 | 89.389 | 67.041 | OVERLOAD |
| [R21](../evidence/optimized-v4-lean512-96000Bps-poll1-60s.json) | optimized-v4-lean512-96000Bps-poll1-60s | 1 x 60 | 90,000 | 87,586 | 87,586 | 2,414 | 91.210 | 68.407 | OVERLOAD |
| [R22](../evidence/optimized-v4-lean512-maxclock.json) | optimized-v4-lean512-maxclock | 1 x 15 | 240,000 | 33,418 | 33,418 | 206,582 | 139.381 | 104.536 | OVERLOAD |
| [R23](../evidence/release-v0.1.0-f407-rtt-paced.json) | release-v0.1.0-f407-rtt-paced | 1 x 5 | 2,500 | 2,500 | 2,500 | 0 | 31.238 | 23.428 | CLEAN |
| [R24](../evidence/release-v0.1.0-f407-rtt.json) | release-v0.1.0-f407-rtt | 1 x 10 | 17,500 | 16,249 | 16,249 | 1,251 | 101.516 | 76.137 | OVERLOAD |
| [R25](../evidence/robot-rtt-100khz.json) | robot-rtt-100khz | 7 x 10 | 700 | 365 | 365 | 335 | 2.346 | N/R | OVERLOAD |
| [R26](../evidence/robot-rtt-1mhz.json) | robot-rtt-1mhz | 7 x 10 | 700 | 516 | 516 | 184 | 6.849 | N/R | OVERLOAD |
| [R27](../evidence/robot-rtt-max-2mhz.json) | robot-rtt-max-2mhz | 1 x 15 | 150 | 27 | 27 | 123 | 12.902 | N/R | OVERLOAD |
| [R28](../evidence/robot-rtt-max-40mhz.json) | robot-rtt-max-40mhz | 1 x 60 | 600 | 128 | 128 | 472 | 16.717 | N/R | OVERLOAD |
| [R29](../evidence/robot-rtt-max-4mhz.json) | robot-rtt-max-4mhz | 1 x 15 | 150 | 30 | 30 | 120 | 14.721 | N/R | OVERLOAD |
| [R30](../evidence/robot-rtt-max-8mhz.json) | robot-rtt-max-8mhz | 1 x 15 | 150 | 32 | 17 | 118 | excluded | N/R | FAIL |
| [R31](../evidence/robot-rtt-smoke.json) | robot-rtt-smoke | 7 x 1 | 70 | 52 | 52 | 18 | excluded | N/R | FAIL |
| [R32](../evidence/robot-rtt-soak-1kb.json) | robot-rtt-soak-1kb | 1 x 60 | 600 | 600 | 600 | 0 | 10.007 | N/R | CLEAN |

## Reliability, producer cost and scheduling

| Run | Requested MHz | Ring B | Reject % | Accepted delivery % | Producer elapsed % | Max producer ms | Max host gap ms | Stack free words | CRC / pattern / duplicate / partial B / discarded B / socket errors / pending B |
|---|---|---|---|---|---|---|---|---|---|
| [R01](#r01) | 1.000 | 512 | 97.288 | 100.000 | 3.517 | 0.114 | 47.000 | 215 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R02](#r02) | 4.000 | 512 | 95.275 | 100.000 | 3.588 | 0.115 | 203.000 | 213 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R03](#r03) | 120.000 | 512 | 93.178 | 100.000 | 3.661 | 0.103 | 328.000 | 215 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R04](#r04) | 120.000 | 1,024 | 90.456 | 100.000 | 3.759 | 0.227 | 141.000 | 215 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R05](#r05) | 120.000 | 32,768 | 47.200 | 100.000 | N/R | 13.171 | 109.000 | N/R | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R06](#r06) | 120.000 | 1,024 | 3.602 | 100.000 | 0.975 | 0.112 | 1,141.000 | 211 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R07](#r07) | 120.000 | 1,024 | 84.335 | 100.000 | 1.590 | 0.106 | 141.000 | 211 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R08](#r08) | 120.000 | 256 | 92.567 | 100.000 | 1.022 | 0.006 | 125.000 | 211 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R09](#r09) | 120.000 | 512 | 9.700 | 100.000 | 0.676 | 0.106 | 171.000 | 211 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R10](#r10) | 120.000 | 512 | 88.392 | 100.000 | 1.313 | 0.107 | 125.000 | 211 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R11](#r11) | 120.000 | 32,768 | 32.667 | 100.000 | N/R | 13.146 | 63.000 | N/R | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R12](#r12) | 120.000 | 1,024 | 0.000 | 100.000 | 0.841 | 0.206 | 250.000 | 213 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R13](#r13) | 120.000 | 1,024 | 0.036 | 100.000 | 1.008 | 0.120 | 140.000 | 211 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R14](#r14) | 120.000 | 1,024 | 0.050 | 100.000 | 1.007 | 0.107 | 156.000 | 211 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R15](#r15) | 120.000 | 1,024 | 80.470 | 100.000 | 1.868 | 0.117 | 140.000 | 211 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R16](#r16) | 120.000 | 1,024 | 80.546 | 100.000 | 1.862 | 0.106 | 63.000 | 213 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R17](#r17) | 120.000 | 1,024 | 6.003 | 100.000 | 0.698 | 0.107 | 2,016.000 | 213 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R18](#r18) | 120.000 | 1,024 | 0.000 | 100.000 | 0.268 | 0.089 | 2,016.000 | 213 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R19](#r19) | 120.000 | 256 | 91.705 | 100.000 | 1.088 | 0.006 | 47.000 | 211 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R20](#r20) | 120.000 | 512 | 4.674 | 100.000 | 0.709 | 0.117 | 125.000 | 211 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R21](#r21) | 120.000 | 512 | 2.682 | 100.000 | 0.723 | 0.111 | 297.000 | 211 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R22](#r22) | 120.000 | 512 | 86.076 | 100.000 | 1.481 | 0.113 | 140.000 | 213 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R23](#r23) | 120.000 | 1,024 | 0.000 | 100.000 | 0.268 | 0.006 | 141.000 | 216 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R24](#r24) | 120.000 | 1,024 | 7.149 | 100.000 | 0.784 | 0.006 | 1,328.000 | 216 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R25](#r25) | 0.100 | 32,768 | 47.857 | 100.000 | N/R | 13.113 | 3,062.000 | N/R | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R26](#r26) | 1.000 | 32,768 | 26.286 | 100.000 | N/R | 12.991 | 797.000 | N/R | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R27](#r27) | 2.000 | 32,768 | 82.000 | 100.000 | N/R | 13.096 | 672.000 | N/R | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R28](#r28) | 40.000 | 32,768 | 78.667 | 100.000 | N/R | 13.170 | 750.000 | N/R | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R29](#r29) | 4.000 | 32,768 | 80.000 | 100.000 | N/R | 13.001 | 594.000 | N/R | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| [R30](#r30) | 8.000 | 32,768 | 78.667 | 53.125 | N/R | 13.128 | 813.000 | N/R | 0 / 0 / 0 / 640 / 0 / 1 / 0 |
| [R31](#r31) | 0.100 | 32,768 | 25.714 | 100.000 | N/R | N/R | N/R | N/R | 0 / 0 / 0 / 0 / 0 / 1 / N/R |
| [R32](#r32) | 1.000 | 32,768 | 0.000 | 100.000 | N/R | 1.999 | 593.000 | N/R | 0 / 0 / 0 / 0 / 0 / 0 / 0 |

## Target footprint and stream architecture

These are the final measured lean configurations from [the pinned summary](../evidence/optimized-rtt-summary.json), not a claim that every earlier ELF had the same footprint.

| Target ring B | Retained SEGGER flash B | SEGGER state/console RAM B | Record B | Stream RAM B |
|---:|---:|---:|---:|---:|
| 256 | 553 | 128 | 64 | 448 |
| 512 | 553 | 128 | 64 | 704 |
| 1024 | 553 | 128 | 64 | 1216 |

Stream RAM excludes alignment, benchmark counters (304 B), its 256-word/1 KiB task stack and TCB, producer code and shared C-library code. Test producer/task code was 824 flash bytes including measurement machinery; this is not a measured production SCV2 integration delta. Observed stack high-water space is not a safe minimum stack allocation recommendation.

The optimized ESP32 uses a 65,536-byte staging ring, 240 MHz CPU and 1 kHz FreeRTOS tick. A separate unpinned task sends raw TCP on port 19021 with TCP_NODELAY; RTT polling remains in the serialized GDB/SWD task, also without explicit core affinity. Explicit `WIFI_PS_NONE` was not implemented. The baseline used eight chunks of up to 1024 bytes and a 100-ms send deadline; later byte-ring/backpressure work preserved unsent data instead of disconnecting at that deadline. See [optimization analysis](optimized-rtt-2026-12-28.md).

## Local-memory and archived mock radio checks

These exercise Wi-Fi and parsing. They do not measure physical SWD extraction. The old no-viewer drop policy and later retained-delivery policy are both shown.

### radio

[radio.json](../evidence/archive/8cd5305/evidence/radio.json)

| KPI | Recorded result |
|---|---|
| mode | MOCK_TRANSPORT_ONLY |
| interface | Wi-Fi 5 |
| interface_index | 21 |
| local_ip | 192.168.4.2 |
| remote | 192.168.4.1 |
| validated_frames | 40 |
| viewer_sessions | 2 |
| elapsed_s | 4.549 |

Adapter counters:

| Counter | Value |
|---|---|
| received_rtt_bytes | 10,800 |
| complete_lines | 45 |
| accepted_records | 45 |
| filtered_lines | 0 |
| oversize_drops | 0 |
| queue_drops | 0 |
| age_drops | 0 |
| pending_abandoned | 0 |
| queue_depth | 2 |
| queue_peak | 3 |
| records_wrapped | 40 |
| batches_prepared | 37 |
| batches_sent | 37 |
| client_attaches | 2 |
| client_disconnects | 2 |
| client_timeouts | 0 |
| rejected_clients | 0 |
| source_connects | 1 |
| source_disconnects | 0 |
| source_connect_failures | 0 |
| source_local_ip | 192.168.4.2 |
| client_peer | 127.0.0.1:50287 |
| bridge_drops | 0 |

Pre-test status snapshot:

| Field | Value |
|---|---|
| mode | MOCK_TRANSPORT_ONLY |
| target_attached | no |
| gdb_supported | no |
| rtt_capture_supported | no |
| raw_test_port | 19,021 |
| sent | 0 |
| dropped | 0 |
| uptime_ms | 19,077 |

### blackmagic-radio

[blackmagic-radio.json](../evidence/blackmagic-radio.json)

| KPI | Recorded result |
|---|---|
| interface | Wi-Fi 5 |
| interface_index | 21 |
| source_ip | 192.168.4.2 |
| path | SEGGER RTT -> BMD poll_rtt over local memory -> RTT TCP -> W1 -> production parser |
| external_swd_tested | no |
| validated_frames | 20 |

Adapter counters:

| Counter | Value |
|---|---|
| received_rtt_bytes | 4,800 |
| complete_lines | 20 |
| accepted_records | 20 |
| filtered_lines | 0 |
| oversize_drops | 0 |
| queue_drops | 0 |
| age_drops | 0 |
| pending_abandoned | 0 |
| queue_depth | 0 |
| queue_peak | 5 |
| records_wrapped | 20 |
| batches_prepared | 12 |
| batches_sent | 12 |
| client_attaches | 1 |
| client_disconnects | 0 |
| client_timeouts | 0 |
| rejected_clients | 0 |
| source_connects | 1 |
| source_disconnects | 0 |
| source_connect_failures | 0 |
| source_local_ip | 192.168.4.2 |
| client_peer | 127.0.0.1:55316 |
| bridge_drops | 0 |

GDB/self-test replies (including the no-viewer outcome):

| Command | Reply / console |
|---|---|
| supported | ["PacketSize=400;qXfer:memory-map:read+;qXfer:features:read+;vContSupported+",""] |
| version | ["OK","Black Magic Probe (ESP32) v2.1.0-51-g235d2c34+esp32c3 (esp32 dfa618d-wd-rtt1), Hardware Version 0\nCopyright (C) 2010-2025 Black Magic Debug Project\nLicense GPLv3+: GNU GPL version 3 or later <http://gnu.org/licenses/gpl.html>\n\n"] |
| rtt status | ["OK","Not attached to any target\n"] |
| rtt enable | ["OK",""] |
| rtt disable | ["OK",""] |
| rtt_selftest | ["OK","LOCAL_MEMORY_SELFTEST SEGGER/BMD found=1 written=20 drained=1 transport_drops=0 SWD=UNTESTED\n"] |
| after | ["OK","Not attached to any target\n"] |
| without_viewer | ["OK","LOCAL_MEMORY_SELFTEST SEGGER/BMD found=1 written=20 drained=1 transport_drops=20 SWD=UNTESTED\n"] |
| gdb_after_disconnect | ["OK","Black Magic Probe (ESP32) v2.1.0-51-g235d2c34+esp32c3 (esp32 dfa618d-wd-rtt1), Hardware Version 0\nCopyright (C) 2010-2025 Black Magic Debug Project\nLicense GPLv3+: GNU GPL version 3 or later <http://gnu.org/licenses/gpl.html>\n\n"] |

### optimized-radio-selftest

[optimized-radio-selftest.json](../evidence/optimized-radio-selftest.json)

| KPI | Recorded result |
|---|---|
| interface | Wi-Fi 5 |
| interface_index | 21 |
| source_ip | 192.168.4.2 |
| path | SEGGER RTT -> BMD poll_rtt over local memory -> RTT TCP -> W1 -> production parser |
| external_swd_tested | no |
| validated_frames | 20 |
| retained_frames | 20 |

Adapter counters:

| Counter | Value |
|---|---|
| received_rtt_bytes | 4,800 |
| complete_lines | 20 |
| accepted_records | 20 |
| filtered_lines | 0 |
| oversize_drops | 0 |
| queue_drops | 0 |
| age_drops | 0 |
| pending_abandoned | 0 |
| queue_depth | 0 |
| queue_peak | 2 |
| records_wrapped | 20 |
| batches_prepared | 17 |
| batches_sent | 17 |
| client_attaches | 1 |
| client_disconnects | 0 |
| client_timeouts | 0 |
| rejected_clients | 0 |
| source_connects | 1 |
| source_disconnects | 0 |
| source_connect_failures | 0 |
| source_local_ip | 192.168.4.2 |
| client_peer | 127.0.0.1:59671 |
| bridge_drops | 0 |

GDB/self-test replies (including the no-viewer outcome):

| Command | Reply / console |
|---|---|
| supported | ["PacketSize=400;qXfer:memory-map:read+;qXfer:features:read+;vContSupported+",""] |
| version | ["OK","Black Magic Probe (ESP32) v2.1.0-51-g235d2c34+esp32c3 (esp32 dfa618d-wd-rtt2-perf), Hardware Version 0\nCopyright (C) 2010-2025 Black Magic Debug Project\nLicense GPLv3+: GNU GPL version 3 or later <http://gnu.org/licenses/gpl.html>\n\n"] |
| rtt status | ["OK","Not attached to any target\n"] |
| rtt enable | ["OK",""] |
| rtt disable | ["OK",""] |
| rtt_selftest | ["OK","LOCAL_MEMORY_SELFTEST SEGGER/BMD found=1 written=20 drained=1 transport_drops=0 SWD=UNTESTED\n"] |
| after | ["OK","Not attached to any target\n"] |
| without_viewer | ["OK","LOCAL_MEMORY_SELFTEST SEGGER/BMD found=1 written=20 drained=1 transport_drops=0 SWD=UNTESTED\n"] |
| buffered | ["OK","RTT_TRANSPORT capacity=65536 used=4800 high=4800 rejected=0 queued=9600 sent=4800 connections=1 stalls=0 connected=0\n"] |
| gdb_after_disconnect | ["OK","Black Magic Probe (ESP32) v2.1.0-51-g235d2c34+esp32c3 (esp32 dfa618d-wd-rtt2-perf), Hardware Version 0\nCopyright (C) 2010-2025 Black Magic Debug Project\nLicense GPLv3+: GNU GPL version 3 or later <http://gnu.org/licenses/gpl.html>\n\n"] |

### optimized-v4-radio-selftest

[optimized-v4-radio-selftest.json](../evidence/optimized-v4-radio-selftest.json)

| KPI | Recorded result |
|---|---|
| interface | Wi-Fi 5 |
| interface_index | 21 |
| source_ip | 192.168.4.2 |
| path | SEGGER RTT -> BMD poll_rtt over local memory -> RTT TCP -> W1 -> production parser |
| external_swd_tested | no |
| validated_frames | 20 |
| retained_frames | 20 |

Adapter counters:

| Counter | Value |
|---|---|
| received_rtt_bytes | 4,800 |
| complete_lines | 20 |
| accepted_records | 20 |
| filtered_lines | 0 |
| oversize_drops | 0 |
| queue_drops | 0 |
| age_drops | 0 |
| pending_abandoned | 0 |
| queue_depth | 0 |
| queue_peak | 2 |
| records_wrapped | 20 |
| batches_prepared | 19 |
| batches_sent | 19 |
| client_attaches | 1 |
| client_disconnects | 0 |
| client_timeouts | 0 |
| rejected_clients | 0 |
| source_connects | 1 |
| source_disconnects | 0 |
| source_connect_failures | 0 |
| source_local_ip | 192.168.4.2 |
| client_peer | 127.0.0.1:54212 |
| bridge_drops | 0 |

GDB/self-test replies (including the no-viewer outcome):

| Command | Reply / console |
|---|---|
| supported | ["PacketSize=400;qXfer:memory-map:read+;qXfer:features:read+;vContSupported+",""] |
| version | ["OK","Black Magic Probe (ESP32) v2.1.0-51-g235d2c34+esp32c3 (esp32 dfa618d-wd-rtt4-perf), Hardware Version 0\nCopyright (C) 2010-2025 Black Magic Debug Project\nLicense GPLv3+: GNU GPL version 3 or later <http://gnu.org/licenses/gpl.html>\n\n"] |
| rtt status | ["OK","Not attached to any target\n"] |
| rtt enable | ["OK",""] |
| rtt disable | ["OK",""] |
| rtt_selftest | ["OK","LOCAL_MEMORY_SELFTEST SEGGER/BMD found=1 written=20 drained=1 transport_drops=0 SWD=UNTESTED\n"] |
| after | ["OK","Not attached to any target\n"] |
| without_viewer | ["OK","LOCAL_MEMORY_SELFTEST SEGGER/BMD found=1 written=20 drained=1 transport_drops=0 SWD=UNTESTED\n"] |
| buffered | ["OK","RTT_TRANSPORT capacity=65536 used=4800 high=65536 rejected=0 queued=58161152 sent=58156352 connections=13 stalls=16541 connected=0 free_heap=120124 min_heap=82340 cpu_mhz=240 tick_hz=1000\n"] |
| drained | ["OK","RTT_TRANSPORT capacity=65536 used=0 high=65536 rejected=0 queued=58161152 sent=58161152 connections=14 stalls=16541 connected=0 free_heap=120124 min_heap=82340 cpu_mhz=240 tick_hz=1000\n"] |
| gdb_after_disconnect | ["OK","Black Magic Probe (ESP32) v2.1.0-51-g235d2c34+esp32c3 (esp32 dfa618d-wd-rtt4-perf), Hardware Version 0\nCopyright (C) 2010-2025 Black Magic Debug Project\nLicense GPLv3+: GNU GPL version 3 or later <http://gnu.org/licenses/gpl.html>\n\n"] |

### release-v0.1.0-radio

[release-v0.1.0-radio.json](../evidence/release-v0.1.0-radio.json)

| KPI | Recorded result |
|---|---|
| interface | Wi-Fi 5 |
| interface_index | 21 |
| source_ip | 192.168.4.2 |
| path | SEGGER RTT -> BMD poll_rtt over local memory -> RTT TCP -> W1 -> production parser |
| external_swd_tested | no |
| validated_frames | 20 |
| retained_frames | 20 |

Adapter counters:

| Counter | Value |
|---|---|
| received_rtt_bytes | 4,800 |
| complete_lines | 20 |
| accepted_records | 20 |
| filtered_lines | 0 |
| oversize_drops | 0 |
| queue_drops | 0 |
| age_drops | 0 |
| pending_abandoned | 0 |
| queue_depth | 0 |
| queue_peak | 2 |
| records_wrapped | 20 |
| batches_prepared | 18 |
| batches_sent | 18 |
| client_attaches | 1 |
| client_disconnects | 0 |
| client_timeouts | 0 |
| rejected_clients | 0 |
| source_connects | 1 |
| source_disconnects | 0 |
| source_connect_failures | 0 |
| source_local_ip | 192.168.4.2 |
| client_peer | 127.0.0.1:60450 |
| bridge_drops | 0 |

GDB/self-test replies (including the no-viewer outcome):

| Command | Reply / console |
|---|---|
| supported | ["PacketSize=400;qXfer:memory-map:read+;qXfer:features:read+;vContSupported+",""] |
| version | ["OK","Black Magic Probe (ESP32) v2.1.0-51-g235d2c34+esp32c3 (esp32 dfa618d-wd-0.1.0), Hardware Version 0\nCopyright (C) 2010-2025 Black Magic Debug Project\nLicense GPLv3+: GNU GPL version 3 or later <http://gnu.org/licenses/gpl.html>\n\n"] |
| rtt status | ["OK","Not attached to any target\n"] |
| rtt enable | ["OK",""] |
| rtt disable | ["OK",""] |
| rtt_selftest | ["OK","LOCAL_MEMORY_SELFTEST SEGGER/BMD found=1 written=20 drained=1 transport_drops=0 SWD=UNTESTED\n"] |
| after | ["OK","Not attached to any target\n"] |
| without_viewer | ["OK","LOCAL_MEMORY_SELFTEST SEGGER/BMD found=1 written=20 drained=1 transport_drops=0 SWD=UNTESTED\n"] |
| buffered | ["OK","RTT_TRANSPORT capacity=65536 used=4800 high=4800 rejected=0 queued=9600 sent=4800 connections=1 stalls=0 connected=0 free_heap=120372 min_heap=115288 cpu_mhz=240 tick_hz=1000\n"] |
| drained | ["OK","RTT_TRANSPORT capacity=65536 used=0 high=4800 rejected=0 queued=9600 sent=9600 connections=2 stalls=0 connected=0 free_heap=120372 min_heap=110732 cpu_mhz=240 tick_hz=1000\n"] |
| gdb_after_disconnect | ["OK","Black Magic Probe (ESP32) v2.1.0-51-g235d2c34+esp32c3 (esp32 dfa618d-wd-0.1.0), Hardware Version 0\nCopyright (C) 2010-2025 Black Magic Debug Project\nLicense GPLv3+: GNU GPL version 3 or later <http://gnu.org/licenses/gpl.html>\n\n"] |

## Build, hardware, network and debugger gates

| Gate | Recorded result | Evidence |
|---|---|---|
| Initial USB adapter connectivity | 433.3 Mb/s reported home-Wi-Fi link; bound HTTPS operation 188 ms / 557 bytes; receive/transmit packet errors 0/0. Link rate is not measured RTT bandwidth. | [Preflight](../evidence/hardware-connectivity-2026-12-27.json) |
| Initial SWD identification | Requested 100 kHz; one STM32F40x M4 target found over USB Wi-Fi source 192.168.4.2 | [Scan](../evidence/f407-swd-scan-2026-12-27.json) |
| Archived Arduino mock image | 779,824-byte application; flash hash verified; eight host tests passed. No real target/GDB/RTT extraction support. | [Firmware](../evidence/archive/8cd5305/evidence/firmware.json), [host tests](../evidence/archive/8cd5305/evidence/host-tests.txt) |
| First actual Black Magic + RTT image | 937,155 program bytes, 43,460 static-RAM bytes; app image 937,552 bytes; flash verified | [Build/flash identity](../evidence/blackmagic-firmware.json) |
| First guarded source-only build | 11/11 tests passed in 0.771 s after a 15.10-s cached build; pip/component fetching disabled | [Offline log](../evidence/offline-build.txt) |
| Original physical RTT parser stage | 15 host checks reported passed; source report retains baseline source/bench scope | [Baseline report](robot-rtt-bandwidth-2026-12-27.md) |
| Optimized host/native checks | Earlier 1/17 failure retained; final 18/18 passed, including posted reads, 1 KiB boundaries, injected faults, fallbacks, 100,000 randomized ring operations and 32-bit counter wrap | [Failure](../evidence/diagnostics/native-regression-failure.txt), [passing log](../evidence/diagnostics/optimized-offline-build-and-tests.txt) |
| Release guarded build | 18/18 passed in 7.296 s; probe RAM 112,148 B; program 966,763 B; app image 967,168 B; full image 1,032,704 B | [Build log](../evidence/diagnostics/release-offline-build-and-tests.txt), [flash log](logs/v0.1.0-esp32-flash.txt) |
| Normal robot Debug footprint | Text 162,008 B, data 772 B, BSS 118,944 B; flash text+data 162,780 B (linker usage includes small gaps) | [Baseline build report](robot-rtt-bandwidth-2026-12-27.md) |
| Release GDB workflow | Seven loadable sections matched; source breakpoint, step, watch, CPUID 0x410fc241, 168 MHz clock, software reset to main, attach without flash/reset and disconnect passed; zero failed DAP responses | [Release summary](../evidence/release-v0.1.0.json), [complete GDB/DAP logs](logs/v0.1.0-vscode-gdb.txt) |
| USB Wi-Fi stickiness | Seven other profiles manual; 12-s probe reset caused no home fallback; automatic reconnect 13.204 s; GDB source 192.168.4.2, internet source 192.168.1.3 | [Network regression](../evidence/release-v0.1.0-wifi.json) |
| Basic debugging panels | 12/12 live watches valid; seven empty provider views hidden; 168 MHz, 13 tasks, 25,944 B free target RTOS heap | [Panel evidence](../evidence/vscode-panels-2026-12-28.json) |
| Host FreeRTOS view | User-supplied final screenshot shows 13 tasks and partial stack metadata. `???` fields are unmeasured; no separate timing trial was recorded. | [Screenshot](images/vscode-final-debug-setup.png) |

Final release full-image SHA256: `cc48dc86cdb4e302a266f786feefc5782541c59160ac9a5bdc691ba791d4fc33`; application SHA256: `4746a1733556837bc2cfba6a609fec58d377a5554bf45c004206668d607d46b9`. Final optimized pre-release rebuild matched the flashed image according to [its summary](../evidence/optimized-rtt-summary.json). Build durations have different cache states and must not be treated as an optimization speedup.

## Failures and incomplete trials

The [failure ledger](experiment-failures.md) retains hardware/download, Wi-Fi/profile, mock-send, build/offline, native-regression, collector, TCP-loss, missing-symbol, offer-rejection, buffering, GDB command/memory-policy, DAP harness, packaging, UI and publication failures. Not every failed attempt produced a complete performance JSON; those remain N/R rather than being assigned a successful rate.

- [optimized-lean512-smoke.gdb.txt](../evidence/optimized-lean512-smoke.gdb.txt): incomplete trial; no paired KPI JSON. The retained smoke log ends on an unknown-type GDB error before target parameters could be set.

## Per-run conditions and complete KPIs

### R01

<details>
<summary>optimized-lean512-1mhz — OVERLOAD</summary>

Source: [optimized-lean512-1mhz.json](../evidence/optimized-lean512-1mhz.json); [GDB transcript](../evidence/optimized-lean512-1mhz.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R01 |
| profile | RTTLean |
| ring_bytes | 512 |
| probe_version | dfa618d-wd-rtt2-perf |
| requested_swd_hz | 1,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 5,000 |
| offered_records | 80,000 |
| accepted_records | 2,170 |
| received_records | 2,170 |
| target_rejected_records | 77,830 |
| target_rejection_percent | 97.288 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 138,880 |
| received_complete_bytes | 138,880 |
| raw_tcp_bytes | 138,880 |
| total_KiB_s | 27.207 |
| value_KiB_s | 20.405 |
| producer_elapsed_percent | 3.517 |
| max_producer_ms | 0.114 |
| max_host_gap_ms | 47.000 |
| stack_free_words | 215 |
| recorded_integrity_flag | yes |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | N/R |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 1,000,000 |
| phase_ms | 5,000 |
| batch_ms | 1 |
| frames_per_batch | 16 |
| poll_min_ms | 1 |
| poll_max_ms | 16 |
| host_read_pauses | [] |
| elapsed_s | 11.672 |
| elf_sha256 | 056e903188d270405f54d524f0525e1fd13a8f6e6877ca33c40db297fd51d6f5 |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 138,880 |
| frames | 2,170 |
| drain_inclusive_goodput_bytes_s | 27,859.579 |
| variable_payload_bytes_s | 20,894.684 |
| producer_elapsed_cycles | 29,544,789 |
| producer_elapsed_percent | 3.517 |
| stack_free_words | 215 |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 64 | 1,501 | 6,501 | 80,000 | 2,170 | 77,830 | 5,120,000 | 138,880 | 2,170 | 138,880 | 0 | 1,024,000.000 | 19,163 | 0.114 | 0.000 | 47.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 2 | 240 | 119,744 | 448 | 107,916 | 138,432 | 0 | 138,432 | 0 | 1,000 | 0 |
| 1 | 65,536 | 1 | 2 | 240 | 118,784 | 448 | 107,916 | 277,312 | 0 | 277,312 | 0 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 138,880 |
| sent | 138,880 |
| rejected | 0 |
| stalls | 0 |
| connections | 0 |

</details>

### R02

<details>
<summary>optimized-lean512-4mhz — OVERLOAD</summary>

Source: [optimized-lean512-4mhz.json](../evidence/optimized-lean512-4mhz.json); [GDB transcript](../evidence/optimized-lean512-4mhz.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R02 |
| profile | RTTLean |
| ring_bytes | 512 |
| probe_version | dfa618d-wd-rtt2-perf |
| requested_swd_hz | 4,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 15,000 |
| offered_records | 240,000 |
| accepted_records | 11,340 |
| received_records | 11,340 |
| target_rejected_records | 228,660 |
| target_rejection_percent | 95.275 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 725,760 |
| received_complete_bytes | 725,760 |
| raw_tcp_bytes | 725,760 |
| total_KiB_s | 47.247 |
| value_KiB_s | 35.435 |
| producer_elapsed_percent | 3.588 |
| max_producer_ms | 0.115 |
| max_host_gap_ms | 203.000 |
| stack_free_words | 213 |
| recorded_integrity_flag | yes |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | N/R |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 4,000,000 |
| phase_ms | 15,000 |
| batch_ms | 1 |
| frames_per_batch | 16 |
| poll_min_ms | 1 |
| poll_max_ms | 16 |
| host_read_pauses | [] |
| elapsed_s | 21.438 |
| elf_sha256 | 056e903188d270405f54d524f0525e1fd13a8f6e6877ca33c40db297fd51d6f5 |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 725,760 |
| frames | 11,340 |
| drain_inclusive_goodput_bytes_s | 48,380.775 |
| variable_payload_bytes_s | 36,285.581 |
| producer_elapsed_cycles | 90,426,640 |
| producer_elapsed_percent | 3.588 |
| stack_free_words | 213 |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 64 | 1,501 | 16,501 | 240,000 | 11,340 | 228,660 | 15,360,000 | 725,760 | 11,340 | 725,760 | 0 | 1,024,000.000 | 19,314 | 0.115 | 0.000 | 203.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 3 | 240 | 119,548 | 448 | 107,916 | 277,312 | 0 | 277,312 | 0 | 1,000 | 0 |
| 1 | 65,536 | 1 | 3 | 240 | 118,992 | 5,888 | 89,016 | 1,003,072 | 0 | 1,003,072 | 130 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 725,760 |
| sent | 725,760 |
| rejected | 0 |
| stalls | 130 |
| connections | 0 |

</details>

### R03

<details>
<summary>optimized-lean512-maxclock — OVERLOAD</summary>

Source: [optimized-lean512-maxclock.json](../evidence/optimized-lean512-maxclock.json); [GDB transcript](../evidence/optimized-lean512-maxclock.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R03 |
| profile | RTTLean |
| ring_bytes | 512 |
| probe_version | dfa618d-wd-rtt2-perf |
| requested_swd_hz | 120,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 15,000 |
| offered_records | 240,000 |
| accepted_records | 16,373 |
| received_records | 16,373 |
| target_rejected_records | 223,627 |
| target_rejection_percent | 93.178 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 1,047,872 |
| received_complete_bytes | 1,047,872 |
| raw_tcp_bytes | 1,047,872 |
| total_KiB_s | 68.216 |
| value_KiB_s | 51.162 |
| producer_elapsed_percent | 3.661 |
| max_producer_ms | 0.103 |
| max_host_gap_ms | 328.000 |
| stack_free_words | 215 |
| recorded_integrity_flag | yes |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | N/R |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 120,000,000 |
| phase_ms | 15,000 |
| batch_ms | 1 |
| frames_per_batch | 16 |
| poll_min_ms | 1 |
| poll_max_ms | 16 |
| host_read_pauses | [] |
| elapsed_s | 22.250 |
| elf_sha256 | 056e903188d270405f54d524f0525e1fd13a8f6e6877ca33c40db297fd51d6f5 |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 1,047,872 |
| frames | 16,373 |
| drain_inclusive_goodput_bytes_s | 69,853.476 |
| variable_payload_bytes_s | 52,390.107 |
| producer_elapsed_cycles | 92,269,373 |
| producer_elapsed_percent | 3.661 |
| stack_free_words | 215 |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 64 | 1,501 | 16,501 | 240,000 | 16,373 | 223,627 | 15,360,000 | 1,047,872 | 16,373 | 1,047,872 | 0 | 1,024,000.000 | 17,291 | 0.103 | 0.000 | 328.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 4 | 240 | 119,556 | 5,888 | 89,016 | 1,003,072 | 0 | 1,003,072 | 130 | 1,000 | 0 |
| 1 | 65,536 | 1 | 4 | 240 | 118,992 | 26,944 | 89,016 | 2,050,944 | 0 | 2,050,944 | 799 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 1,047,872 |
| sent | 1,047,872 |
| rejected | 0 |
| stalls | 669 |
| connections | 0 |

</details>

### R04

<details>
<summary>optimized-v2-lean1k-maxclock — OVERLOAD</summary>

Source: [optimized-v2-lean1k-maxclock.json](../evidence/optimized-v2-lean1k-maxclock.json); [GDB transcript](../evidence/optimized-v2-lean1k-maxclock.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R04 |
| profile | RTTLean1K |
| ring_bytes | 1,024 |
| probe_version | dfa618d-wd-rtt2-perf |
| requested_swd_hz | 120,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 15,000 |
| offered_records | 240,000 |
| accepted_records | 22,905 |
| received_records | 22,905 |
| target_rejected_records | 217,095 |
| target_rejection_percent | 90.456 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 1,465,920 |
| received_complete_bytes | 1,465,920 |
| raw_tcp_bytes | 1,465,920 |
| total_KiB_s | 95.527 |
| value_KiB_s | 71.645 |
| producer_elapsed_percent | 3.759 |
| max_producer_ms | 0.227 |
| max_host_gap_ms | 141.000 |
| stack_free_words | 215 |
| recorded_integrity_flag | yes |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | 11 KB/sec, 901 bytes/write. |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 120,000,000 |
| phase_ms | 15,000 |
| batch_ms | 1 |
| frames_per_batch | 16 |
| poll_min_ms | 1 |
| poll_max_ms | 16 |
| host_read_pauses | [] |
| elapsed_s | 27.625 |
| elf_sha256 | e89107fb69bfe25f94bf775692ae193625913bb4ef597e376b9dc256577ad498 |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 1,465,920 |
| frames | 22,905 |
| drain_inclusive_goodput_bytes_s | 97,819.298 |
| variable_payload_bytes_s | 73,364.474 |
| producer_elapsed_cycles | 94,731,313 |
| producer_elapsed_percent | 3.759 |
| stack_free_words | 215 |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 64 | 1,501 | 16,501 | 240,000 | 22,905 | 217,095 | 15,360,000 | 1,465,920 | 22,905 | 1,465,920 | 0 | 1,024,000.000 | 38,182 | 0.227 | 0.000 | 141.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 5 | 240 | 119,536 | 26,944 | 89,016 | 2,050,944 | 0 | 2,050,944 | 799 | 1,000 | 0 |
| 1 | 65,536 | 1 | 5 | 240 | 118,992 | 26,944 | 89,016 | 3,516,864 | 0 | 3,516,864 | 1,601 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 1,465,920 |
| sent | 1,465,920 |
| rejected | 0 |
| stalls | 802 |
| connections | 0 |

</details>

### R05

<details>
<summary>optimized-v3-large-ring-maxclock — OVERLOAD</summary>

Source: [optimized-v3-large-ring-maxclock.json](../evidence/optimized-v3-large-ring-maxclock.json); [GDB transcript](../evidence/optimized-v3-large-ring-maxclock.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R05 |
| profile | RTTStress |
| ring_bytes | 32,768 |
| probe_version | dfa618d-wd-rtt3-perf |
| requested_swd_hz | 120,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 15,000 |
| offered_records | 750 |
| accepted_records | 396 |
| received_records | 396 |
| target_rejected_records | 354 |
| target_rejection_percent | 47.200 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 3,244,032 |
| received_complete_bytes | 3,244,032 |
| raw_tcp_bytes | 3,244,032 |
| total_KiB_s | 210.038 |
| value_KiB_s | N/R |
| producer_elapsed_percent | N/R |
| max_producer_ms | 13.171 |
| max_host_gap_ms | 109.000 |
| stack_free_words | N/R |
| recorded_integrity_flag | yes |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | 12 KB/sec, 922 bytes/write. |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 120,000,000 |
| phase_ms | 15,000 |
| batch_ms | 20 |
| frames_per_batch | 1 |
| poll_min_ms | 1 |
| poll_max_ms | 16 |
| host_read_pauses | [] |
| elapsed_s | 33.156 |
| elf_sha256 | 5c174c27cd2a6976d6d823ef7e1f362cff222adc44aeeb5d4b5c12e4c13e4613 |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 3,244,032 |
| frames | 396 |
| drain_inclusive_goodput_bytes_s | 215,078.698 |
| variable_payload_bytes_s | N/R |
| producer_elapsed_cycles | N/R |
| producer_elapsed_percent | N/R |
| stack_free_words | N/R |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 6 | 8,192 | 1,500 | 16,500 | 750 | 396 | 354 | 6,144,000 | 3,244,032 | 396 | 3,244,032 | 0 | 409,600.000 | 2,212,800 | 13.171 | 32.000 | 109.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 4 | 240 | 119,424 | 63,712 | 85,932 | 12,549,440 | 0 | 12,549,440 | 4,032 | 1,000 | 0 |
| 1 | 65,536 | 1 | 4 | 240 | 118,672 | 63,712 | 85,932 | 15,793,472 | 0 | 15,793,472 | 7,114 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 3,244,032 |
| sent | 3,244,032 |
| rejected | 0 |
| stalls | 3,082 |
| connections | 0 |

</details>

### R06

<details>
<summary>optimized-v3-lean1k-128kbps-60s — OVERLOAD</summary>

Source: [optimized-v3-lean1k-128kbps-60s.json](../evidence/optimized-v3-lean1k-128kbps-60s.json); [GDB transcript](../evidence/optimized-v3-lean1k-128kbps-60s.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R06 |
| profile | RTTLean1K |
| ring_bytes | 1,024 |
| probe_version | dfa618d-wd-rtt3-perf |
| requested_swd_hz | 120,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 60,000 |
| offered_records | 120,000 |
| accepted_records | 115,678 |
| received_records | 115,678 |
| target_rejected_records | 4,322 |
| target_rejection_percent | 3.602 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 7,403,392 |
| received_complete_bytes | 7,403,392 |
| raw_tcp_bytes | 7,403,392 |
| total_KiB_s | 120.528 |
| value_KiB_s | 90.396 |
| producer_elapsed_percent | 0.975 |
| max_producer_ms | 0.112 |
| max_host_gap_ms | 1,141.000 |
| stack_free_words | 211 |
| recorded_integrity_flag | yes |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | 11 KB/sec, 903 bytes/write. |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 120,000,000 |
| phase_ms | 60,000 |
| batch_ms | 1 |
| frames_per_batch | 2 |
| poll_min_ms | 1 |
| poll_max_ms | 16 |
| host_read_pauses | [] |
| elapsed_s | 72.219 |
| elf_sha256 | d7aa5da6d327517ef34a2133045b92728f0e711d5fd463060cdca3254268e3fc |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 7,403,392 |
| frames | 115,678 |
| drain_inclusive_goodput_bytes_s | 123,420.722 |
| variable_payload_bytes_s | 92,565.541 |
| producer_elapsed_cycles | 98,294,416 |
| producer_elapsed_percent | 0.975 |
| stack_free_words | 211 |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 64 | 1,501 | 61,501 | 120,000 | 115,678 | 4,322 | 7,680,000 | 7,403,392 | 115,678 | 7,403,392 | 0 | 128,000.000 | 18,745 | 0.112 | 0.000 | 1,141.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 6 | 240 | 119,408 | 63,712 | 83,420 | 20,994,752 | 0 | 20,994,752 | 10,035 | 1,000 | 0 |
| 1 | 65,536 | 1 | 6 | 240 | 118,848 | 65,536 | 83,420 | 28,398,144 | 0 | 28,398,144 | 13,173 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 7,403,392 |
| sent | 7,403,392 |
| rejected | 0 |
| stalls | 3,138 |
| connections | 0 |

</details>

### R07

<details>
<summary>optimized-v3-lean1k-60s — OVERLOAD</summary>

Source: [optimized-v3-lean1k-60s.json](../evidence/optimized-v3-lean1k-60s.json); [GDB transcript](../evidence/optimized-v3-lean1k-60s.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R07 |
| profile | RTTLean1K |
| ring_bytes | 1,024 |
| probe_version | dfa618d-wd-rtt3-perf |
| requested_swd_hz | 120,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 60,000 |
| offered_records | 960,000 |
| accepted_records | 150,387 |
| received_records | 150,387 |
| target_rejected_records | 809,613 |
| target_rejection_percent | 84.335 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 9,624,768 |
| received_complete_bytes | 9,624,768 |
| raw_tcp_bytes | 9,624,768 |
| total_KiB_s | 156.651 |
| value_KiB_s | 117.488 |
| producer_elapsed_percent | 1.590 |
| max_producer_ms | 0.106 |
| max_host_gap_ms | 141.000 |
| stack_free_words | 211 |
| recorded_integrity_flag | yes |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | 12 KB/sec, 903 bytes/write. |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 120,000,000 |
| phase_ms | 60,000 |
| batch_ms | 1 |
| frames_per_batch | 16 |
| poll_min_ms | 1 |
| poll_max_ms | 16 |
| host_read_pauses | [] |
| elapsed_s | 71.672 |
| elf_sha256 | d7aa5da6d327517ef34a2133045b92728f0e711d5fd463060cdca3254268e3fc |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 9,624,768 |
| frames | 150,387 |
| drain_inclusive_goodput_bytes_s | 160,410.126 |
| variable_payload_bytes_s | 120,307.595 |
| producer_elapsed_cycles | 160,308,771 |
| producer_elapsed_percent | 1.590 |
| stack_free_words | 211 |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 64 | 1,501 | 61,501 | 960,000 | 150,387 | 809,613 | 61,440,000 | 9,624,768 | 150,387 | 9,624,768 | 0 | 1,024,000.000 | 17,863 | 0.106 | 0.000 | 141.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 2 | 240 | 119,620 | 12,160 | 89,016 | 1,782,912 | 0 | 1,782,912 | 284 | 1,000 | 0 |
| 1 | 65,536 | 1 | 2 | 240 | 118,852 | 63,712 | 89,016 | 11,407,680 | 0 | 11,407,680 | 3,485 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 9,624,768 |
| sent | 9,624,768 |
| rejected | 0 |
| stalls | 3,201 |
| connections | 0 |

</details>

### R08

<details>
<summary>optimized-v3-lean256-maxclock — OVERLOAD</summary>

Source: [optimized-v3-lean256-maxclock.json](../evidence/optimized-v3-lean256-maxclock.json); [GDB transcript](../evidence/optimized-v3-lean256-maxclock.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R08 |
| profile | RTTLean256 |
| ring_bytes | 256 |
| probe_version | dfa618d-wd-rtt3-perf |
| requested_swd_hz | 120,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 15,000 |
| offered_records | 240,000 |
| accepted_records | 17,840 |
| received_records | 17,840 |
| target_rejected_records | 222,160 |
| target_rejection_percent | 92.567 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 1,141,760 |
| received_complete_bytes | 1,141,760 |
| raw_tcp_bytes | 1,141,760 |
| total_KiB_s | 74.403 |
| value_KiB_s | 55.802 |
| producer_elapsed_percent | 1.022 |
| max_producer_ms | 0.006 |
| max_host_gap_ms | 125.000 |
| stack_free_words | 211 |
| recorded_integrity_flag | yes |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | 12 KB/sec, 903 bytes/write. |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 120,000,000 |
| phase_ms | 15,000 |
| batch_ms | 1 |
| frames_per_batch | 16 |
| poll_min_ms | 1 |
| poll_max_ms | 16 |
| host_read_pauses | [] |
| elapsed_s | 26.438 |
| elf_sha256 | 73863c1a5e66e216316017f179fdd144960c8cdb67ff87227dbf4a33ad063c3d |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 1,141,760 |
| frames | 17,840 |
| drain_inclusive_goodput_bytes_s | 76,188.443 |
| variable_payload_bytes_s | 57,141.332 |
| producer_elapsed_cycles | 25,760,177 |
| producer_elapsed_percent | 1.022 |
| stack_free_words | 211 |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 64 | 1,501 | 16,501 | 240,000 | 17,840 | 222,160 | 15,360,000 | 1,141,760 | 17,840 | 1,141,760 | 0 | 1,024,000.000 | 1,078 | 0.006 | 0.000 | 125.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 3 | 240 | 119,408 | 63,712 | 89,016 | 11,407,680 | 0 | 11,407,680 | 3,485 | 1,000 | 0 |
| 1 | 65,536 | 1 | 3 | 240 | 118,848 | 63,712 | 85,932 | 12,549,440 | 0 | 12,549,440 | 4,032 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 1,141,760 |
| sent | 1,141,760 |
| rejected | 0 |
| stalls | 547 |
| connections | 0 |

</details>

### R09

<details>
<summary>optimized-v3-lean512-96kbps-60s — OVERLOAD</summary>

Source: [optimized-v3-lean512-96kbps-60s.json](../evidence/optimized-v3-lean512-96kbps-60s.json); [GDB transcript](../evidence/optimized-v3-lean512-96kbps-60s.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R09 |
| profile | RTTLean |
| ring_bytes | 512 |
| probe_version | dfa618d-wd-rtt3-perf |
| requested_swd_hz | 120,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 60,000 |
| offered_records | 90,000 |
| accepted_records | 81,270 |
| received_records | 81,270 |
| target_rejected_records | 8,730 |
| target_rejection_percent | 9.700 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 5,201,280 |
| received_complete_bytes | 5,201,280 |
| raw_tcp_bytes | 5,201,280 |
| total_KiB_s | 84.631 |
| value_KiB_s | 63.473 |
| producer_elapsed_percent | 0.676 |
| max_producer_ms | 0.106 |
| max_host_gap_ms | 171.000 |
| stack_free_words | 211 |
| recorded_integrity_flag | yes |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | 11 KB/sec, 903 bytes/write. |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 120,000,000 |
| phase_ms | 60,000 |
| batch_ms | 2 |
| frames_per_batch | 3 |
| poll_min_ms | 1 |
| poll_max_ms | 16 |
| host_read_pauses | [] |
| elapsed_s | 72.125 |
| elf_sha256 | 77272027afbd287f7887f9a382f8d8776672d465c8b8b98ba1dc8003b01eb4ff |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 5,201,280 |
| frames | 81,270 |
| drain_inclusive_goodput_bytes_s | 86,662.001 |
| variable_payload_bytes_s | 64,996.501 |
| producer_elapsed_cycles | 68,110,993 |
| producer_elapsed_percent | 0.676 |
| stack_free_words | 211 |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 64 | 1,501 | 61,501 | 90,000 | 81,270 | 8,730 | 5,760,000 | 5,201,280 | 81,270 | 5,201,280 | 0 | 96,000.000 | 17,876 | 0.106 | 0.000 | 171.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 5 | 240 | 119,620 | 63,712 | 85,932 | 15,793,472 | 0 | 15,793,472 | 7,114 | 1,000 | 0 |
| 1 | 65,536 | 1 | 5 | 240 | 118,672 | 63,712 | 83,420 | 20,994,752 | 0 | 20,994,752 | 10,035 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 5,201,280 |
| sent | 5,201,280 |
| rejected | 0 |
| stalls | 2,921 |
| connections | 0 |

</details>

### R10

<details>
<summary>optimized-v3-lean512-maxclock — OVERLOAD</summary>

Source: [optimized-v3-lean512-maxclock.json](../evidence/optimized-v3-lean512-maxclock.json); [GDB transcript](../evidence/optimized-v3-lean512-maxclock.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R10 |
| profile | RTTLean |
| ring_bytes | 512 |
| probe_version | dfa618d-wd-rtt3-perf |
| requested_swd_hz | 120,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 15,000 |
| offered_records | 240,000 |
| accepted_records | 27,858 |
| received_records | 27,858 |
| target_rejected_records | 212,142 |
| target_rejection_percent | 88.392 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 1,782,912 |
| received_complete_bytes | 1,782,912 |
| raw_tcp_bytes | 1,782,912 |
| total_KiB_s | 116.067 |
| value_KiB_s | 87.050 |
| producer_elapsed_percent | 1.313 |
| max_producer_ms | 0.107 |
| max_host_gap_ms | 125.000 |
| stack_free_words | 211 |
| recorded_integrity_flag | yes |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | 12 KB/sec, 903 bytes/write. |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 120,000,000 |
| phase_ms | 15,000 |
| batch_ms | 1 |
| frames_per_batch | 16 |
| poll_min_ms | 1 |
| poll_max_ms | 16 |
| host_read_pauses | [] |
| elapsed_s | 26.375 |
| elf_sha256 | 77272027afbd287f7887f9a382f8d8776672d465c8b8b98ba1dc8003b01eb4ff |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 1,782,912 |
| frames | 27,858 |
| drain_inclusive_goodput_bytes_s | 118,852.876 |
| variable_payload_bytes_s | 89,139.657 |
| producer_elapsed_cycles | 33,088,136 |
| producer_elapsed_percent | 1.313 |
| stack_free_words | 211 |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 64 | 1,501 | 16,501 | 240,000 | 27,858 | 212,142 | 15,360,000 | 1,782,912 | 27,858 | 1,782,912 | 0 | 1,024,000.000 | 17,962 | 0.107 | 0.000 | 125.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 1 | 240 | 119,412 | 0 | 114,620 | 0 | 0 | 0 | 0 | 1,000 | 0 |
| 1 | 65,536 | 1 | 1 | 240 | 118,864 | 12,160 | 89,016 | 1,782,912 | 0 | 1,782,912 | 284 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 1,782,912 |
| sent | 1,782,912 |
| rejected | 0 |
| stalls | 284 |
| connections | 0 |

</details>

### R11

<details>
<summary>optimized-v4-large-ring-maxclock — OVERLOAD</summary>

Source: [optimized-v4-large-ring-maxclock.json](../evidence/optimized-v4-large-ring-maxclock.json); [GDB transcript](../evidence/optimized-v4-large-ring-maxclock.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R11 |
| profile | RTTStress |
| ring_bytes | 32,768 |
| probe_version | dfa618d-wd-rtt4-perf |
| requested_swd_hz | 120,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 15,000 |
| offered_records | 750 |
| accepted_records | 505 |
| received_records | 505 |
| target_rejected_records | 245 |
| target_rejection_percent | 32.667 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 4,136,960 |
| received_complete_bytes | 4,136,960 |
| raw_tcp_bytes | 4,136,960 |
| total_KiB_s | 268.421 |
| value_KiB_s | N/R |
| producer_elapsed_percent | N/R |
| max_producer_ms | 13.146 |
| max_host_gap_ms | 63.000 |
| stack_free_words | N/R |
| recorded_integrity_flag | yes |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | 12 KB/sec, 922 bytes/write. |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 120,000,000 |
| phase_ms | 15,000 |
| batch_ms | 20 |
| frames_per_batch | 1 |
| poll_min_ms | 1 |
| poll_max_ms | 16 |
| host_read_pauses | [] |
| elapsed_s | 31.765 |
| elf_sha256 | 5c174c27cd2a6976d6d823ef7e1f362cff222adc44aeeb5d4b5c12e4c13e4613 |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 4,136,960 |
| frames | 505 |
| drain_inclusive_goodput_bytes_s | 274,862.800 |
| variable_payload_bytes_s | N/R |
| producer_elapsed_cycles | N/R |
| producer_elapsed_percent | N/R |
| stack_free_words | N/R |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 6 | 8,192 | 1,500 | 16,500 | 750 | 505 | 245 | 6,144,000 | 4,136,960 | 505 | 4,136,960 | 0 | 409,600.000 | 2,208,508 | 13.146 | 31.000 | 63.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 4 | 240 | 119,924 | 28,224 | 85,608 | 6,401,088 | 0 | 6,401,088 | 1,029 | 1,000 | 0 |
| 1 | 65,536 | 1 | 4 | 240 | 118,984 | 28,224 | 85,608 | 10,538,048 | 0 | 10,538,048 | 2,336 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 4,136,960 |
| sent | 4,136,960 |
| rejected | 0 |
| stalls | 1,307 |
| connections | 0 |

</details>

### R12

<details>
<summary>optimized-v4-lean1k-112000Bps-poll1-60s — CLEAN</summary>

Source: [optimized-v4-lean1k-112000Bps-poll1-60s.json](../evidence/optimized-v4-lean1k-112000Bps-poll1-60s.json); [GDB transcript](../evidence/optimized-v4-lean1k-112000Bps-poll1-60s.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R12 |
| profile | RTTLean1K |
| ring_bytes | 1,024 |
| probe_version | dfa618d-wd-rtt4-perf |
| requested_swd_hz | 120,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 60,000 |
| offered_records | 105,000 |
| accepted_records | 105,000 |
| received_records | 105,000 |
| target_rejected_records | 0 |
| target_rejection_percent | 0.000 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 6,720,000 |
| received_complete_bytes | 6,720,000 |
| raw_tcp_bytes | 6,720,000 |
| total_KiB_s | 109.368 |
| value_KiB_s | 82.026 |
| producer_elapsed_percent | 0.841 |
| max_producer_ms | 0.206 |
| max_host_gap_ms | 250.000 |
| stack_free_words | 213 |
| recorded_integrity_flag | yes |
| verdict | CLEAN |
| performance_comparison_eligible | yes |
| gdb_flash_report | 12 KB/sec, 903 bytes/write. |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 120,000,000 |
| phase_ms | 60,000 |
| batch_ms | 4 |
| frames_per_batch | 7 |
| poll_min_ms | 1 |
| poll_max_ms | 1 |
| host_read_pauses | [] |
| elapsed_s | 72.406 |
| elf_sha256 | d7aa5da6d327517ef34a2133045b92728f0e711d5fd463060cdca3254268e3fc |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 6,720,000 |
| frames | 105,000 |
| drain_inclusive_goodput_bytes_s | 111,992.534 |
| variable_payload_bytes_s | 83,994.400 |
| producer_elapsed_cycles | 84,819,649 |
| producer_elapsed_percent | 0.841 |
| stack_free_words | 213 |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 64 | 1,501 | 61,501 | 105,000 | 105,000 | 0 | 6,720,000 | 6,720,000 | 105,000 | 6,720,000 | 0 | 112,000.000 | 34,567 | 0.206 | 0.000 | 250.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 12 | 240 | 119,532 | 65,536 | 82,340 | 51,431,552 | 0 | 51,431,552 | 15,061 | 1,000 | 0 |
| 1 | 65,536 | 1 | 12 | 240 | 118,792 | 65,536 | 82,340 | 58,151,552 | 0 | 58,151,552 | 16,541 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 6,720,000 |
| sent | 6,720,000 |
| rejected | 0 |
| stalls | 1,480 |
| connections | 0 |

</details>

### R13

<details>
<summary>optimized-v4-lean1k-128000Bps-poll1-60s — OVERLOAD</summary>

Source: [optimized-v4-lean1k-128000Bps-poll1-60s.json](../evidence/optimized-v4-lean1k-128000Bps-poll1-60s.json); [GDB transcript](../evidence/optimized-v4-lean1k-128000Bps-poll1-60s.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R13 |
| profile | RTTLean1K |
| ring_bytes | 1,024 |
| probe_version | dfa618d-wd-rtt4-perf |
| requested_swd_hz | 120,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 60,000 |
| offered_records | 120,000 |
| accepted_records | 119,957 |
| received_records | 119,957 |
| target_rejected_records | 43 |
| target_rejection_percent | 0.036 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 7,677,248 |
| received_complete_bytes | 7,677,248 |
| raw_tcp_bytes | 7,677,248 |
| total_KiB_s | 124.953 |
| value_KiB_s | 93.715 |
| producer_elapsed_percent | 1.008 |
| max_producer_ms | 0.120 |
| max_host_gap_ms | 140.000 |
| stack_free_words | 211 |
| recorded_integrity_flag | yes |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | N/R |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 120,000,000 |
| phase_ms | 60,000 |
| batch_ms | 1 |
| frames_per_batch | 2 |
| poll_min_ms | 1 |
| poll_max_ms | 1 |
| host_read_pauses | [] |
| elapsed_s | 67.844 |
| elf_sha256 | d7aa5da6d327517ef34a2133045b92728f0e711d5fd463060cdca3254268e3fc |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 7,677,248 |
| frames | 119,957 |
| drain_inclusive_goodput_bytes_s | 127,952.001 |
| variable_payload_bytes_s | 95,964.001 |
| producer_elapsed_cycles | 101,557,861 |
| producer_elapsed_percent | 1.008 |
| stack_free_words | 211 |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 64 | 1,501 | 61,501 | 120,000 | 119,957 | 43 | 7,680,000 | 7,677,248 | 119,957 | 7,677,248 | 0 | 128,000.000 | 20,211 | 0.120 | 0.000 | 140.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 10 | 240 | 119,532 | 65,536 | 83,696 | 38,148,800 | 0 | 38,148,800 | 11,578 | 1,000 | 0 |
| 1 | 65,536 | 1 | 10 | 240 | 118,988 | 65,536 | 82,340 | 45,826,048 | 0 | 45,826,048 | 12,979 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 7,677,248 |
| sent | 7,677,248 |
| rejected | 0 |
| stalls | 1,401 |
| connections | 0 |

</details>

### R14

<details>
<summary>optimized-v4-lean1k-128kbps-60s — OVERLOAD</summary>

Source: [optimized-v4-lean1k-128kbps-60s.json](../evidence/optimized-v4-lean1k-128kbps-60s.json); [GDB transcript](../evidence/optimized-v4-lean1k-128kbps-60s.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R14 |
| profile | RTTLean1K |
| ring_bytes | 1,024 |
| probe_version | dfa618d-wd-rtt4-perf |
| requested_swd_hz | 120,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 60,000 |
| offered_records | 120,000 |
| accepted_records | 119,940 |
| received_records | 119,940 |
| target_rejected_records | 60 |
| target_rejection_percent | 0.050 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 7,676,160 |
| received_complete_bytes | 7,676,160 |
| raw_tcp_bytes | 7,676,160 |
| total_KiB_s | 124.935 |
| value_KiB_s | 93.702 |
| producer_elapsed_percent | 1.007 |
| max_producer_ms | 0.107 |
| max_host_gap_ms | 156.000 |
| stack_free_words | 211 |
| recorded_integrity_flag | yes |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | N/R |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 120,000,000 |
| phase_ms | 60,000 |
| batch_ms | 1 |
| frames_per_batch | 2 |
| poll_min_ms | 1 |
| poll_max_ms | 16 |
| host_read_pauses | [] |
| elapsed_s | 66.828 |
| elf_sha256 | d7aa5da6d327517ef34a2133045b92728f0e711d5fd463060cdca3254268e3fc |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 7,676,160 |
| frames | 119,940 |
| drain_inclusive_goodput_bytes_s | 127,933.868 |
| variable_payload_bytes_s | 95,950.401 |
| producer_elapsed_cycles | 101,475,637 |
| producer_elapsed_percent | 1.007 |
| stack_free_words | 211 |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 64 | 1,501 | 61,501 | 120,000 | 119,940 | 60 | 7,680,000 | 7,676,160 | 119,940 | 7,676,160 | 0 | 128,000.000 | 17,973 | 0.107 | 0.000 | 156.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 6 | 240 | 119,552 | 46,592 | 85,608 | 22,537,152 | 0 | 22,537,152 | 4,829 | 1,000 | 0 |
| 1 | 65,536 | 1 | 6 | 240 | 118,988 | 46,592 | 83,696 | 30,213,312 | 0 | 30,213,312 | 6,059 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 7,676,160 |
| sent | 7,676,160 |
| rejected | 0 |
| stalls | 1,230 |
| connections | 0 |

</details>

### R15

<details>
<summary>optimized-v4-lean1k-60s — OVERLOAD</summary>

Source: [optimized-v4-lean1k-60s.json](../evidence/optimized-v4-lean1k-60s.json); [GDB transcript](../evidence/optimized-v4-lean1k-60s.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R15 |
| profile | RTTLean1K |
| ring_bytes | 1,024 |
| probe_version | dfa618d-wd-rtt4-perf |
| requested_swd_hz | 120,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 60,000 |
| offered_records | 960,000 |
| accepted_records | 187,486 |
| received_records | 187,486 |
| target_rejected_records | 772,514 |
| target_rejection_percent | 80.470 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 11,999,104 |
| received_complete_bytes | 11,999,104 |
| raw_tcp_bytes | 11,999,104 |
| total_KiB_s | 195.343 |
| value_KiB_s | 146.508 |
| producer_elapsed_percent | 1.868 |
| max_producer_ms | 0.117 |
| max_host_gap_ms | 140.000 |
| stack_free_words | 211 |
| recorded_integrity_flag | yes |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | 13 KB/sec, 903 bytes/write. |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 120,000,000 |
| phase_ms | 60,000 |
| batch_ms | 1 |
| frames_per_batch | 16 |
| poll_min_ms | 1 |
| poll_max_ms | 16 |
| host_read_pauses | [] |
| elapsed_s | 72.734 |
| elf_sha256 | d7aa5da6d327517ef34a2133045b92728f0e711d5fd463060cdca3254268e3fc |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 11,999,104 |
| frames | 187,486 |
| drain_inclusive_goodput_bytes_s | 200,031.741 |
| variable_payload_bytes_s | 150,023.806 |
| producer_elapsed_cycles | 188,313,856 |
| producer_elapsed_percent | 1.868 |
| stack_free_words | 211 |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 64 | 1,501 | 61,501 | 960,000 | 187,486 | 772,514 | 61,440,000 | 11,999,104 | 187,486 | 11,999,104 | 0 | 1,024,000.000 | 19,591 | 0.117 | 0.000 | 140.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 5 | 240 | 119,728 | 28,224 | 85,608 | 10,538,048 | 0 | 10,538,048 | 2,336 | 1,000 | 0 |
| 1 | 65,536 | 1 | 5 | 240 | 118,988 | 46,592 | 85,608 | 22,537,152 | 0 | 22,537,152 | 4,829 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 11,999,104 |
| sent | 11,999,104 |
| rejected | 0 |
| stalls | 2,493 |
| connections | 0 |

</details>

### R16

<details>
<summary>optimized-v4-lean1k-maxclock — OVERLOAD</summary>

Source: [optimized-v4-lean1k-maxclock.json](../evidence/optimized-v4-lean1k-maxclock.json); [GDB transcript](../evidence/optimized-v4-lean1k-maxclock.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R16 |
| profile | RTTLean1K |
| ring_bytes | 1,024 |
| probe_version | dfa618d-wd-rtt4-perf |
| requested_swd_hz | 120,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 15,000 |
| offered_records | 240,000 |
| accepted_records | 46,690 |
| received_records | 46,690 |
| target_rejected_records | 193,310 |
| target_rejection_percent | 80.546 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 2,988,160 |
| received_complete_bytes | 2,988,160 |
| raw_tcp_bytes | 2,988,160 |
| total_KiB_s | 194.529 |
| value_KiB_s | 145.897 |
| producer_elapsed_percent | 1.862 |
| max_producer_ms | 0.106 |
| max_host_gap_ms | 63.000 |
| stack_free_words | 213 |
| recorded_integrity_flag | yes |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | N/R |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 120,000,000 |
| phase_ms | 15,000 |
| batch_ms | 1 |
| frames_per_batch | 16 |
| poll_min_ms | 1 |
| poll_max_ms | 16 |
| host_read_pauses | [] |
| elapsed_s | 21.625 |
| elf_sha256 | d7aa5da6d327517ef34a2133045b92728f0e711d5fd463060cdca3254268e3fc |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 2,988,160 |
| frames | 46,690 |
| drain_inclusive_goodput_bytes_s | 199,197.387 |
| variable_payload_bytes_s | 149,398.040 |
| producer_elapsed_cycles | 46,922,004 |
| producer_elapsed_percent | 1.862 |
| stack_free_words | 213 |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 64 | 1,501 | 16,501 | 240,000 | 46,690 | 193,310 | 15,360,000 | 2,988,160 | 46,690 | 2,988,160 | 0 | 1,024,000.000 | 17,829 | 0.106 | 0.000 | 63.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 1 | 240 | 119,552 | 0 | 112,924 | 0 | 0 | 0 | 0 | 1,000 | 0 |
| 1 | 65,536 | 1 | 1 | 240 | 118,788 | 12,224 | 96,616 | 2,988,160 | 0 | 2,988,160 | 397 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 2,988,160 |
| sent | 2,988,160 |
| rejected | 0 |
| stalls | 397 |
| connections | 0 |

</details>

### R17

<details>
<summary>optimized-v4-lean1k-pause-backpressure — OVERLOAD</summary>

Source: [optimized-v4-lean1k-pause-backpressure.json](../evidence/optimized-v4-lean1k-pause-backpressure.json); [GDB transcript](../evidence/optimized-v4-lean1k-pause-backpressure.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R17 |
| profile | RTTLean1K |
| ring_bytes | 1,024 |
| probe_version | dfa618d-wd-rtt4-perf |
| requested_swd_hz | 120,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 20,000 |
| offered_records | 30,000 |
| accepted_records | 28,199 |
| received_records | 28,199 |
| target_rejected_records | 1,801 |
| target_rejection_percent | 6.003 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 1,804,736 |
| received_complete_bytes | 1,804,736 |
| raw_tcp_bytes | 1,804,736 |
| total_KiB_s | 88.113 |
| value_KiB_s | 66.085 |
| producer_elapsed_percent | 0.698 |
| max_producer_ms | 0.107 |
| max_host_gap_ms | 2,016.000 |
| stack_free_words | 213 |
| recorded_integrity_flag | yes |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | N/R |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 120,000,000 |
| phase_ms | 20,000 |
| batch_ms | 2 |
| frames_per_batch | 3 |
| poll_min_ms | 1 |
| poll_max_ms | 16 |
| host_read_pauses | [{"start_s":9.234000000000378,"duration_s":2.0}] |
| elapsed_s | 26.984 |
| elf_sha256 | d7aa5da6d327517ef34a2133045b92728f0e711d5fd463060cdca3254268e3fc |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 1,804,736 |
| frames | 28,199 |
| drain_inclusive_goodput_bytes_s | 90,227.777 |
| variable_payload_bytes_s | 67,670.833 |
| producer_elapsed_cycles | 23,462,051 |
| producer_elapsed_percent | 0.698 |
| stack_free_words | 213 |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 64 | 1,501 | 21,501 | 30,000 | 28,199 | 1,801 | 1,920,000 | 1,804,736 | 28,199 | 1,804,736 | 0 | 96,000.000 | 18,022 | 0.107 | 0.000 | 2,016.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 9 | 240 | 119,516 | 52,544 | 83,696 | 36,344,064 | 0 | 36,344,064 | 9,398 | 1,000 | 0 |
| 1 | 65,536 | 1 | 9 | 240 | 118,776 | 65,536 | 83,696 | 38,148,800 | 0 | 38,148,800 | 11,578 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 1,804,736 |
| sent | 1,804,736 |
| rejected | 0 |
| stalls | 2,180 |
| connections | 0 |

</details>

### R18

<details>
<summary>optimized-v4-lean1k-pause-buffered — CLEAN</summary>

Source: [optimized-v4-lean1k-pause-buffered.json](../evidence/optimized-v4-lean1k-pause-buffered.json); [GDB transcript](../evidence/optimized-v4-lean1k-pause-buffered.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R18 |
| profile | RTTLean1K |
| ring_bytes | 1,024 |
| probe_version | dfa618d-wd-rtt4-perf |
| requested_swd_hz | 120,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 20,000 |
| offered_records | 10,000 |
| accepted_records | 10,000 |
| received_records | 10,000 |
| target_rejected_records | 0 |
| target_rejection_percent | 0.000 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 640,000 |
| received_complete_bytes | 640,000 |
| raw_tcp_bytes | 640,000 |
| total_KiB_s | 31.247 |
| value_KiB_s | 23.435 |
| producer_elapsed_percent | 0.268 |
| max_producer_ms | 0.089 |
| max_host_gap_ms | 2,016.000 |
| stack_free_words | 213 |
| recorded_integrity_flag | yes |
| verdict | CLEAN |
| performance_comparison_eligible | yes |
| gdb_flash_report | 12 KB/sec, 903 bytes/write. |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 120,000,000 |
| phase_ms | 20,000 |
| batch_ms | 2 |
| frames_per_batch | 1 |
| poll_min_ms | 1 |
| poll_max_ms | 16 |
| host_read_pauses | [{"start_s":13.89100000000326,"duration_s":2.0}] |
| elapsed_s | 31.547 |
| elf_sha256 | d7aa5da6d327517ef34a2133045b92728f0e711d5fd463060cdca3254268e3fc |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 640,000 |
| frames | 10,000 |
| drain_inclusive_goodput_bytes_s | 31,996.800 |
| variable_payload_bytes_s | 23,997.600 |
| producer_elapsed_cycles | 9,017,885 |
| producer_elapsed_percent | 0.268 |
| stack_free_words | 213 |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 64 | 1,501 | 21,501 | 10,000 | 10,000 | 0 | 640,000 | 640,000 | 10,000 | 640,000 | 0 | 32,000.000 | 14,901 | 0.089 | 0.000 | 2,016.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 8 | 240 | 119,528 | 46,592 | 83,696 | 35,704,064 | 0 | 35,704,064 | 6,988 | 1,000 | 0 |
| 1 | 65,536 | 1 | 8 | 240 | 118,984 | 52,544 | 83,696 | 36,344,064 | 0 | 36,344,064 | 9,398 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 640,000 |
| sent | 640,000 |
| rejected | 0 |
| stalls | 2,410 |
| connections | 0 |

</details>

### R19

<details>
<summary>optimized-v4-lean256-maxclock — OVERLOAD</summary>

Source: [optimized-v4-lean256-maxclock.json](../evidence/optimized-v4-lean256-maxclock.json); [GDB transcript](../evidence/optimized-v4-lean256-maxclock.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R19 |
| profile | RTTLean256 |
| ring_bytes | 256 |
| probe_version | dfa618d-wd-rtt4-perf |
| requested_swd_hz | 120,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 15,000 |
| offered_records | 240,000 |
| accepted_records | 19,909 |
| received_records | 19,909 |
| target_rejected_records | 220,091 |
| target_rejection_percent | 91.705 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 1,274,176 |
| received_complete_bytes | 1,274,176 |
| raw_tcp_bytes | 1,274,176 |
| total_KiB_s | 82.949 |
| value_KiB_s | 62.211 |
| producer_elapsed_percent | 1.088 |
| max_producer_ms | 0.006 |
| max_host_gap_ms | 47.000 |
| stack_free_words | 211 |
| recorded_integrity_flag | yes |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | 12 KB/sec, 903 bytes/write. |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 120,000,000 |
| phase_ms | 15,000 |
| batch_ms | 1 |
| frames_per_batch | 16 |
| poll_min_ms | 1 |
| poll_max_ms | 16 |
| host_read_pauses | [] |
| elapsed_s | 26.688 |
| elf_sha256 | 73863c1a5e66e216316017f179fdd144960c8cdb67ff87227dbf4a33ad063c3d |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 1,274,176 |
| frames | 19,909 |
| drain_inclusive_goodput_bytes_s | 84,939.404 |
| variable_payload_bytes_s | 63,704.553 |
| producer_elapsed_cycles | 27,405,558 |
| producer_elapsed_percent | 1.088 |
| stack_free_words | 211 |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 64 | 1,501 | 16,501 | 240,000 | 19,909 | 220,091 | 15,360,000 | 1,274,176 | 19,909 | 1,274,176 | 0 | 1,024,000.000 | 1,079 | 0.006 | 0.000 | 47.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 2 | 240 | 119,740 | 12,224 | 96,616 | 2,988,160 | 0 | 2,988,160 | 397 | 1,000 | 0 |
| 1 | 65,536 | 1 | 2 | 240 | 118,988 | 12,224 | 85,608 | 4,262,336 | 0 | 4,262,336 | 491 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 1,274,176 |
| sent | 1,274,176 |
| rejected | 0 |
| stalls | 94 |
| connections | 0 |

</details>

### R20

<details>
<summary>optimized-v4-lean512-96000Bps-60s — OVERLOAD</summary>

Source: [optimized-v4-lean512-96000Bps-60s.json](../evidence/optimized-v4-lean512-96000Bps-60s.json); [GDB transcript](../evidence/optimized-v4-lean512-96000Bps-60s.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R20 |
| profile | RTTLean |
| ring_bytes | 512 |
| probe_version | dfa618d-wd-rtt4-perf |
| requested_swd_hz | 120,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 60,000 |
| offered_records | 90,000 |
| accepted_records | 85,793 |
| received_records | 85,793 |
| target_rejected_records | 4,207 |
| target_rejection_percent | 4.674 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 5,490,752 |
| received_complete_bytes | 5,490,752 |
| raw_tcp_bytes | 5,490,752 |
| total_KiB_s | 89.389 |
| value_KiB_s | 67.041 |
| producer_elapsed_percent | 0.709 |
| max_producer_ms | 0.117 |
| max_host_gap_ms | 125.000 |
| stack_free_words | 211 |
| recorded_integrity_flag | yes |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | 12 KB/sec, 903 bytes/write. |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 120,000,000 |
| phase_ms | 60,000 |
| batch_ms | 2 |
| frames_per_batch | 3 |
| poll_min_ms | 1 |
| poll_max_ms | 16 |
| host_read_pauses | [] |
| elapsed_s | 72.516 |
| elf_sha256 | 77272027afbd287f7887f9a382f8d8776672d465c8b8b98ba1dc8003b01eb4ff |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 5,490,752 |
| frames | 85,793 |
| drain_inclusive_goodput_bytes_s | 91,533.891 |
| variable_payload_bytes_s | 68,650.418 |
| producer_elapsed_cycles | 71,446,790 |
| producer_elapsed_percent | 0.709 |
| stack_free_words | 211 |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 64 | 1,501 | 61,501 | 90,000 | 85,793 | 4,207 | 5,760,000 | 5,490,752 | 85,793 | 5,490,752 | 0 | 96,000.000 | 19,593 | 0.117 | 0.000 | 125.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 7 | 240 | 119,532 | 46,592 | 83,696 | 30,213,312 | 0 | 30,213,312 | 6,059 | 1,000 | 0 |
| 1 | 65,536 | 1 | 7 | 240 | 118,792 | 46,592 | 83,696 | 35,704,064 | 0 | 35,704,064 | 6,988 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 5,490,752 |
| sent | 5,490,752 |
| rejected | 0 |
| stalls | 929 |
| connections | 0 |

</details>

### R21

<details>
<summary>optimized-v4-lean512-96000Bps-poll1-60s — OVERLOAD</summary>

Source: [optimized-v4-lean512-96000Bps-poll1-60s.json](../evidence/optimized-v4-lean512-96000Bps-poll1-60s.json); [GDB transcript](../evidence/optimized-v4-lean512-96000Bps-poll1-60s.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R21 |
| profile | RTTLean |
| ring_bytes | 512 |
| probe_version | dfa618d-wd-rtt4-perf |
| requested_swd_hz | 120,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 60,000 |
| offered_records | 90,000 |
| accepted_records | 87,586 |
| received_records | 87,586 |
| target_rejected_records | 2,414 |
| target_rejection_percent | 2.682 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 5,605,504 |
| received_complete_bytes | 5,605,504 |
| raw_tcp_bytes | 5,605,504 |
| total_KiB_s | 91.210 |
| value_KiB_s | 68.407 |
| producer_elapsed_percent | 0.723 |
| max_producer_ms | 0.111 |
| max_host_gap_ms | 297.000 |
| stack_free_words | 211 |
| recorded_integrity_flag | yes |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | 12 KB/sec, 903 bytes/write. |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 120,000,000 |
| phase_ms | 60,000 |
| batch_ms | 2 |
| frames_per_batch | 3 |
| poll_min_ms | 1 |
| poll_max_ms | 1 |
| host_read_pauses | [] |
| elapsed_s | 72.235 |
| elf_sha256 | 77272027afbd287f7887f9a382f8d8776672d465c8b8b98ba1dc8003b01eb4ff |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 5,605,504 |
| frames | 87,586 |
| drain_inclusive_goodput_bytes_s | 93,398.604 |
| variable_payload_bytes_s | 70,048.953 |
| producer_elapsed_cycles | 72,860,197 |
| producer_elapsed_percent | 0.723 |
| stack_free_words | 211 |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 64 | 1,501 | 61,501 | 90,000 | 87,586 | 2,414 | 5,760,000 | 5,605,504 | 87,586 | 5,605,504 | 0 | 96,000.000 | 18,710 | 0.111 | 0.000 | 297.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 11 | 240 | 119,728 | 65,536 | 82,340 | 45,826,048 | 0 | 45,826,048 | 12,979 | 1,000 | 0 |
| 1 | 65,536 | 1 | 11 | 240 | 118,988 | 65,536 | 82,340 | 51,431,552 | 0 | 51,431,552 | 15,061 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 5,605,504 |
| sent | 5,605,504 |
| rejected | 0 |
| stalls | 2,082 |
| connections | 0 |

</details>

### R22

<details>
<summary>optimized-v4-lean512-maxclock — OVERLOAD</summary>

Source: [optimized-v4-lean512-maxclock.json](../evidence/optimized-v4-lean512-maxclock.json); [GDB transcript](../evidence/optimized-v4-lean512-maxclock.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R22 |
| profile | RTTLean |
| ring_bytes | 512 |
| probe_version | dfa618d-wd-rtt4-perf |
| requested_swd_hz | 120,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 15,000 |
| offered_records | 240,000 |
| accepted_records | 33,418 |
| received_records | 33,418 |
| target_rejected_records | 206,582 |
| target_rejection_percent | 86.076 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 2,138,752 |
| received_complete_bytes | 2,138,752 |
| raw_tcp_bytes | 2,138,752 |
| total_KiB_s | 139.381 |
| value_KiB_s | 104.536 |
| producer_elapsed_percent | 1.481 |
| max_producer_ms | 0.113 |
| max_host_gap_ms | 140.000 |
| stack_free_words | 213 |
| recorded_integrity_flag | yes |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | 12 KB/sec, 903 bytes/write. |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 120,000,000 |
| phase_ms | 15,000 |
| batch_ms | 1 |
| frames_per_batch | 16 |
| poll_min_ms | 1 |
| poll_max_ms | 16 |
| host_read_pauses | [] |
| elapsed_s | 26.234 |
| elf_sha256 | 77272027afbd287f7887f9a382f8d8776672d465c8b8b98ba1dc8003b01eb4ff |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 2,138,752 |
| frames | 33,418 |
| drain_inclusive_goodput_bytes_s | 142,726.193 |
| variable_payload_bytes_s | 107,044.645 |
| producer_elapsed_cycles | 37,322,269 |
| producer_elapsed_percent | 1.481 |
| stack_free_words | 213 |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 64 | 1,501 | 16,501 | 240,000 | 33,418 | 206,582 | 15,360,000 | 2,138,752 | 33,418 | 2,138,752 | 0 | 1,024,000.000 | 18,953 | 0.113 | 0.000 | 140.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 3 | 240 | 119,748 | 12,224 | 85,608 | 4,262,336 | 0 | 4,262,336 | 491 | 1,000 | 0 |
| 1 | 65,536 | 1 | 3 | 240 | 118,800 | 28,224 | 85,608 | 6,401,088 | 0 | 6,401,088 | 1,029 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 2,138,752 |
| sent | 2,138,752 |
| rejected | 0 |
| stalls | 538 |
| connections | 0 |

</details>

### R23

<details>
<summary>release-v0.1.0-f407-rtt-paced — CLEAN</summary>

Source: [release-v0.1.0-f407-rtt-paced.json](../evidence/release-v0.1.0-f407-rtt-paced.json); [GDB transcript](../evidence/release-v0.1.0-f407-rtt-paced.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R23 |
| profile | RTTLean1K |
| ring_bytes | 1,024 |
| probe_version | dfa618d-wd-0.1.0 |
| requested_swd_hz | 120,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 5,000 |
| offered_records | 2,500 |
| accepted_records | 2,500 |
| received_records | 2,500 |
| target_rejected_records | 0 |
| target_rejection_percent | 0.000 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 160,000 |
| received_complete_bytes | 160,000 |
| raw_tcp_bytes | 160,000 |
| total_KiB_s | 31.238 |
| value_KiB_s | 23.428 |
| producer_elapsed_percent | 0.268 |
| max_producer_ms | 0.006 |
| max_host_gap_ms | 141.000 |
| stack_free_words | 216 |
| recorded_integrity_flag | yes |
| verdict | CLEAN |
| performance_comparison_eligible | yes |
| gdb_flash_report | 12 KB/sec, 903 bytes/write. |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 120,000,000 |
| phase_ms | 5,000 |
| batch_ms | 2 |
| frames_per_batch | 1 |
| poll_min_ms | 1 |
| poll_max_ms | 1 |
| host_read_pauses | [] |
| elapsed_s | 14.969 |
| elf_sha256 | d7aa5da6d327517ef34a2133045b92728f0e711d5fd463060cdca3254268e3fc |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 160,000 |
| frames | 2,500 |
| drain_inclusive_goodput_bytes_s | 31,987.205 |
| variable_payload_bytes_s | 23,990.404 |
| producer_elapsed_cycles | 2,250,798 |
| producer_elapsed_percent | 0.268 |
| stack_free_words | 216 |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 64 | 1,501 | 6,501 | 2,500 | 2,500 | 0 | 160,000 | 160,000 | 2,500 | 160,000 | 0 | 32,000.000 | 1,077 | 0.006 | 0.000 | 141.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 2 | 240 | 119,744 | 65,536 | 87,096 | 1,039,936 | 0 | 1,039,936 | 1,541 | 1,000 | 0 |
| 1 | 65,536 | 1 | 2 | 240 | 119,196 | 65,536 | 86,960 | 1,199,936 | 0 | 1,199,936 | 1,838 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 160,000 |
| sent | 160,000 |
| rejected | 0 |
| stalls | 297 |
| connections | 0 |

</details>

### R24

<details>
<summary>release-v0.1.0-f407-rtt — OVERLOAD</summary>

Source: [release-v0.1.0-f407-rtt.json](../evidence/release-v0.1.0-f407-rtt.json); [GDB transcript](../evidence/release-v0.1.0-f407-rtt.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R24 |
| profile | RTTLean1K |
| ring_bytes | 1,024 |
| probe_version | dfa618d-wd-0.1.0 |
| requested_swd_hz | 120,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 10,000 |
| offered_records | 17,500 |
| accepted_records | 16,249 |
| received_records | 16,249 |
| target_rejected_records | 1,251 |
| target_rejection_percent | 7.149 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 1,039,936 |
| received_complete_bytes | 1,039,936 |
| raw_tcp_bytes | 1,039,936 |
| total_KiB_s | 101.516 |
| value_KiB_s | 76.137 |
| producer_elapsed_percent | 0.784 |
| max_producer_ms | 0.006 |
| max_host_gap_ms | 1,328.000 |
| stack_free_words | 216 |
| recorded_integrity_flag | yes |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | 12 KB/sec, 903 bytes/write. |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 120,000,000 |
| phase_ms | 10,000 |
| batch_ms | 4 |
| frames_per_batch | 7 |
| poll_min_ms | 1 |
| poll_max_ms | 1 |
| host_read_pauses | [] |
| elapsed_s | 21.016 |
| elf_sha256 | d7aa5da6d327517ef34a2133045b92728f0e711d5fd463060cdca3254268e3fc |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 1,039,936 |
| frames | 16,249 |
| drain_inclusive_goodput_bytes_s | 103,952.019 |
| variable_payload_bytes_s | 77,964.014 |
| producer_elapsed_cycles | 13,166,820 |
| producer_elapsed_percent | 0.784 |
| stack_free_words | 216 |
| referee_input_observed | yes |
| integrity_passed | yes |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 64 | 1,501 | 11,501 | 17,500 | 16,249 | 1,251 | 1,120,000 | 1,039,936 | 16,249 | 1,039,936 | 0 | 112,000.000 | 1,077 | 0.006 | 0.000 | 1,328.000 |

ESP32 transport snapshots (counters/high water/minimum heap are since boot):

| Snapshot | capacity | connected | connections | cpu_mhz | free_heap | high | min_heap | queued | rejected | sent | stalls | tick_hz | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 65,536 | 1 | 1 | 240 | 119,760 | 0 | 115,016 | 0 | 0 | 0 | 0 | 1,000 | 0 |
| 1 | 65,536 | 1 | 1 | 240 | 119,216 | 65,536 | 87,096 | 1,039,936 | 0 | 1,039,936 | 1,541 | 1,000 | 0 |

Run deltas:

| Counter | Delta |
|---|---|
| queued | 1,039,936 |
| sent | 1,039,936 |
| rejected | 0 |
| stalls | 1,541 |
| connections | 0 |

</details>

### R25

<details>
<summary>robot-rtt-100khz — OVERLOAD</summary>

Source: [robot-rtt-100khz.json](../evidence/robot-rtt-100khz.json); [GDB transcript](../evidence/robot-rtt-100khz.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R25 |
| profile | RTTStress |
| ring_bytes | 32,768 |
| probe_version | N/R |
| requested_swd_hz | 100,000 |
| measured_swd_hz | N/R |
| active_phases | 7 |
| producer_ms_per_phase | 10,000 |
| offered_records | 700 |
| accepted_records | 365 |
| received_records | 365 |
| target_rejected_records | 335 |
| target_rejection_percent | 47.857 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 218,624 |
| received_complete_bytes | 218,624 |
| raw_tcp_bytes | 218,624 |
| total_KiB_s | 2.346 |
| value_KiB_s | N/R |
| producer_elapsed_percent | N/R |
| max_producer_ms | 13.113 |
| max_host_gap_ms | 3,062.000 |
| stack_free_words | N/R |
| recorded_integrity_flag | N/R |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | N/R |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 100,000 |
| phase_ms | 10,000 |
| batch_ms | 100 |
| frames_per_batch | N/R |
| poll_min_ms | N/R |
| poll_max_ms | N/R |
| host_read_pauses | N/R |
| elapsed_s | 99.937 |
| elf_sha256 | 852d8a1960f039efa9666085c76271739384a762ce4770514f1ab797f66565b8 |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 218,624 |
| frames | 365 |
| drain_inclusive_goodput_bytes_s | 2,402.303 |
| variable_payload_bytes_s | N/R |
| producer_elapsed_cycles | N/R |
| producer_elapsed_percent | N/R |
| stack_free_words | N/R |
| referee_input_observed | yes |
| integrity_passed | N/R |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 128 | 1,500 | 11,500 | 100 | 100 | 0 | 12,800 | 12,800 | 100 | 12,800 | 0 | 1,280.000 | 30,598 | 0.182 | 94.000 | 219.000 |
| 1 | 256 | 13,500 | 23,500 | 100 | 100 | 0 | 25,600 | 25,600 | 100 | 25,600 | 0 | 2,560.000 | 64,125 | 0.382 | 0.000 | 422.000 |
| 2 | 512 | 25,500 | 35,500 | 100 | 100 | 0 | 51,200 | 51,200 | 100 | 51,200 | 0 | 5,120.000 | 169,591 | 1.009 | 313.000 | 422.000 |
| 3 | 1,024 | 37,500 | 47,500 | 100 | 38 | 62 | 102,400 | 38,912 | 38 | 38,912 | 0 | 10,240.000 | 291,597 | 1.736 | 375.000 | 485.000 |
| 4 | 2,048 | 49,500 | 59,500 | 100 | 16 | 84 | 204,800 | 32,768 | 16 | 32,768 | 0 | 20,480.000 | 561,865 | 3.344 | 766.000 | 813.000 |
| 5 | 4,096 | 61,500 | 71,500 | 100 | 8 | 92 | 409,600 | 32,768 | 8 | 32,768 | 0 | 40,960.000 | 1,102,901 | 6.565 | 1,515.000 | 1,532.000 |
| 6 | 8,192 | 73,500 | 83,500 | 100 | 3 | 97 | 819,200 | 24,576 | 3 | 24,576 | 0 | 81,920.000 | 2,202,942 | 13.113 | 2,968.500 | 3,062.000 |

ESP32 occupancy/heap/stall snapshots: N/R.

</details>

### R26

<details>
<summary>robot-rtt-1mhz — OVERLOAD</summary>

Source: [robot-rtt-1mhz.json](../evidence/robot-rtt-1mhz.json); [GDB transcript](../evidence/robot-rtt-1mhz.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R26 |
| profile | RTTStress |
| ring_bytes | 32,768 |
| probe_version | N/R |
| requested_swd_hz | 1,000,000 |
| measured_swd_hz | N/R |
| active_phases | 7 |
| producer_ms_per_phase | 10,000 |
| offered_records | 700 |
| accepted_records | 516 |
| received_records | 516 |
| target_rejected_records | 184 |
| target_rejection_percent | 26.286 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 593,408 |
| received_complete_bytes | 593,408 |
| raw_tcp_bytes | 593,408 |
| total_KiB_s | 6.849 |
| value_KiB_s | N/R |
| producer_elapsed_percent | N/R |
| max_producer_ms | 12.991 |
| max_host_gap_ms | 797.000 |
| stack_free_words | N/R |
| recorded_integrity_flag | N/R |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | N/R |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 1,000,000 |
| phase_ms | 10,000 |
| batch_ms | 100 |
| frames_per_batch | N/R |
| poll_min_ms | N/R |
| poll_max_ms | N/R |
| host_read_pauses | N/R |
| elapsed_s | 91.829 |
| elf_sha256 | 852d8a1960f039efa9666085c76271739384a762ce4770514f1ab797f66565b8 |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 593,408 |
| frames | 516 |
| drain_inclusive_goodput_bytes_s | 7,012.953 |
| variable_payload_bytes_s | N/R |
| producer_elapsed_cycles | N/R |
| producer_elapsed_percent | N/R |
| stack_free_words | N/R |
| referee_input_observed | yes |
| integrity_passed | N/R |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 128 | 1,500 | 11,500 | 100 | 100 | 0 | 12,800 | 12,800 | 100 | 12,800 | 0 | 1,280.000 | 30,715 | 0.183 | 109.000 | 157.000 |
| 1 | 256 | 13,500 | 23,500 | 100 | 100 | 0 | 25,600 | 25,600 | 100 | 25,600 | 0 | 2,560.000 | 64,126 | 0.382 | 109.000 | 172.000 |
| 2 | 512 | 25,500 | 35,500 | 100 | 100 | 0 | 51,200 | 51,200 | 100 | 51,200 | 0 | 5,120.000 | 131,279 | 0.781 | 94.000 | 156.000 |
| 3 | 1,024 | 37,500 | 47,500 | 100 | 100 | 0 | 102,400 | 102,400 | 100 | 102,400 | 0 | 10,240.000 | 297,984 | 1.774 | 109.000 | 125.000 |
| 4 | 2,048 | 49,500 | 59,500 | 100 | 68 | 32 | 204,800 | 139,264 | 68 | 139,264 | 0 | 20,480.000 | 569,865 | 3.392 | 187.000 | 406.000 |
| 5 | 4,096 | 61,500 | 71,500 | 100 | 32 | 68 | 409,600 | 131,072 | 32 | 131,072 | 0 | 40,960.000 | 1,111,012 | 6.613 | 360.000 | 406.000 |
| 6 | 8,192 | 73,500 | 83,500 | 100 | 16 | 84 | 819,200 | 131,072 | 16 | 131,072 | 0 | 81,920.000 | 2,182,521 | 12.991 | 734.000 | 797.000 |

ESP32 occupancy/heap/stall snapshots: N/R.

</details>

### R27

<details>
<summary>robot-rtt-max-2mhz — OVERLOAD</summary>

Source: [robot-rtt-max-2mhz.json](../evidence/robot-rtt-max-2mhz.json); [GDB transcript](../evidence/robot-rtt-max-2mhz.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R27 |
| profile | RTTStress |
| ring_bytes | 32,768 |
| probe_version | N/R |
| requested_swd_hz | 2,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 15,000 |
| offered_records | 150 |
| accepted_records | 27 |
| received_records | 27 |
| target_rejected_records | 123 |
| target_rejection_percent | 82.000 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 221,184 |
| received_complete_bytes | 221,184 |
| raw_tcp_bytes | 221,184 |
| total_KiB_s | 12.902 |
| value_KiB_s | N/R |
| producer_elapsed_percent | N/R |
| max_producer_ms | 13.096 |
| max_host_gap_ms | 672.000 |
| stack_free_words | N/R |
| recorded_integrity_flag | N/R |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | N/R |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 2,000,000 |
| phase_ms | 15,000 |
| batch_ms | 100 |
| frames_per_batch | N/R |
| poll_min_ms | N/R |
| poll_max_ms | N/R |
| host_read_pauses | N/R |
| elapsed_s | 30.688 |
| elf_sha256 | 76b23d6d275bcd86bca0b7d18d8ad5f394145e8ed632ebfe41f087b5cf4d57c8 |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 221,184 |
| frames | 27 |
| drain_inclusive_goodput_bytes_s | 13,212.114 |
| variable_payload_bytes_s | N/R |
| producer_elapsed_cycles | N/R |
| producer_elapsed_percent | N/R |
| stack_free_words | N/R |
| referee_input_observed | yes |
| integrity_passed | N/R |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 6 | 8,192 | 1,500 | 16,500 | 150 | 27 | 123 | 1,228,800 | 221,184 | 27 | 221,184 | 0 | 81,920.000 | 2,200,106 | 13.096 | 641.000 | 672.000 |

ESP32 occupancy/heap/stall snapshots: N/R.

</details>

### R28

<details>
<summary>robot-rtt-max-40mhz — OVERLOAD</summary>

Source: [robot-rtt-max-40mhz.json](../evidence/robot-rtt-max-40mhz.json); [GDB transcript](../evidence/robot-rtt-max-40mhz.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R28 |
| profile | RTTStress |
| ring_bytes | 32,768 |
| probe_version | N/R |
| requested_swd_hz | 40,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 60,000 |
| offered_records | 600 |
| accepted_records | 128 |
| received_records | 128 |
| target_rejected_records | 472 |
| target_rejection_percent | 78.667 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 1,048,576 |
| received_complete_bytes | 1,048,576 |
| raw_tcp_bytes | 1,048,576 |
| total_KiB_s | 16.717 |
| value_KiB_s | N/R |
| producer_elapsed_percent | N/R |
| max_producer_ms | 13.170 |
| max_host_gap_ms | 750.000 |
| stack_free_words | N/R |
| recorded_integrity_flag | N/R |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | N/R |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 40,000,000 |
| phase_ms | 60,000 |
| batch_ms | 100 |
| frames_per_batch | N/R |
| poll_min_ms | N/R |
| poll_max_ms | N/R |
| host_read_pauses | N/R |
| elapsed_s | 71.188 |
| elf_sha256 | 76b23d6d275bcd86bca0b7d18d8ad5f394145e8ed632ebfe41f087b5cf4d57c8 |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 1,048,576 |
| frames | 128 |
| drain_inclusive_goodput_bytes_s | 17,117.931 |
| variable_payload_bytes_s | N/R |
| producer_elapsed_cycles | N/R |
| producer_elapsed_percent | N/R |
| stack_free_words | N/R |
| referee_input_observed | yes |
| integrity_passed | N/R |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 6 | 8,192 | 1,500 | 61,500 | 600 | 128 | 472 | 4,915,200 | 1,048,576 | 128 | 1,048,576 | 0 | 81,920.000 | 2,212,592 | 13.170 | 484.000 | 750.000 |

ESP32 occupancy/heap/stall snapshots: N/R.

</details>

### R29

<details>
<summary>robot-rtt-max-4mhz — OVERLOAD</summary>

Source: [robot-rtt-max-4mhz.json](../evidence/robot-rtt-max-4mhz.json); [GDB transcript](../evidence/robot-rtt-max-4mhz.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R29 |
| profile | RTTStress |
| ring_bytes | 32,768 |
| probe_version | N/R |
| requested_swd_hz | 4,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 15,000 |
| offered_records | 150 |
| accepted_records | 30 |
| received_records | 30 |
| target_rejected_records | 120 |
| target_rejection_percent | 80.000 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 245,760 |
| received_complete_bytes | 245,760 |
| raw_tcp_bytes | 245,760 |
| total_KiB_s | 14.721 |
| value_KiB_s | N/R |
| producer_elapsed_percent | N/R |
| max_producer_ms | 13.001 |
| max_host_gap_ms | 594.000 |
| stack_free_words | N/R |
| recorded_integrity_flag | N/R |
| verdict | OVERLOAD |
| performance_comparison_eligible | yes |
| gdb_flash_report | N/R |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 4,000,000 |
| phase_ms | 15,000 |
| batch_ms | 100 |
| frames_per_batch | N/R |
| poll_min_ms | N/R |
| poll_max_ms | N/R |
| host_read_pauses | N/R |
| elapsed_s | 24.468 |
| elf_sha256 | 76b23d6d275bcd86bca0b7d18d8ad5f394145e8ed632ebfe41f087b5cf4d57c8 |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 245,760 |
| frames | 30 |
| drain_inclusive_goodput_bytes_s | 15,074.526 |
| variable_payload_bytes_s | N/R |
| producer_elapsed_cycles | N/R |
| producer_elapsed_percent | N/R |
| stack_free_words | N/R |
| referee_input_observed | yes |
| integrity_passed | N/R |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 6 | 8,192 | 1,500 | 16,500 | 150 | 30 | 120 | 1,228,800 | 245,760 | 30 | 245,760 | 0 | 81,920.000 | 2,184,099 | 13.001 | 562.000 | 594.000 |

ESP32 occupancy/heap/stall snapshots: N/R.

</details>

### R30

<details>
<summary>robot-rtt-max-8mhz — FAIL</summary>

Source: [robot-rtt-max-8mhz.json](../evidence/robot-rtt-max-8mhz.json); [GDB transcript](../evidence/robot-rtt-max-8mhz.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R30 |
| profile | RTTStress |
| ring_bytes | 32,768 |
| probe_version | N/R |
| requested_swd_hz | 8,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 15,000 |
| offered_records | 150 |
| accepted_records | 32 |
| received_records | 17 |
| target_rejected_records | 118 |
| target_rejection_percent | 78.667 |
| accepted_missing_records | 15 |
| accepted_delivery_percent | 53.125 |
| accepted_bytes | 262,144 |
| received_complete_bytes | 139,264 |
| raw_tcp_bytes | 139,904 |
| total_KiB_s | 14.735 |
| value_KiB_s | N/R |
| producer_elapsed_percent | N/R |
| max_producer_ms | 13.128 |
| max_host_gap_ms | 813.000 |
| stack_free_words | N/R |
| recorded_integrity_flag | N/R |
| verdict | FAIL |
| performance_comparison_eligible | no |
| gdb_flash_report | N/R |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 8,000,000 |
| phase_ms | 15,000 |
| batch_ms | 100 |
| frames_per_batch | N/R |
| poll_min_ms | N/R |
| poll_max_ms | N/R |
| host_read_pauses | N/R |
| elapsed_s | 30.422 |
| elf_sha256 | 76b23d6d275bcd86bca0b7d18d8ad5f394145e8ed632ebfe41f087b5cf4d57c8 |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 139,904 |
| frames | 17 |
| drain_inclusive_goodput_bytes_s | 15,088.870 |
| variable_payload_bytes_s | N/R |
| producer_elapsed_cycles | N/R |
| producer_elapsed_percent | N/R |
| stack_free_words | N/R |
| referee_input_observed | yes |
| integrity_passed | N/R |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 640 |
| discarded_bytes | 0 |
| socket_errors | ["RTT TCP closed"] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 6 | 8,192 | 1,500 | 16,500 | 150 | 32 | 118 | 1,228,800 | 262,144 | 17 | 139,264 | 15 | 81,920.000 | 2,205,444 | 13.128 | 562.000 | 813.000 |

ESP32 occupancy/heap/stall snapshots: N/R.

</details>

### R31

<details>
<summary>robot-rtt-smoke — FAIL</summary>

Source: [robot-rtt-smoke.json](../evidence/robot-rtt-smoke.json); [GDB transcript](../evidence/robot-rtt-smoke.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R31 |
| profile | RTTStress |
| ring_bytes | 32,768 |
| probe_version | N/R |
| requested_swd_hz | 100,000 |
| measured_swd_hz | N/R |
| active_phases | 7 |
| producer_ms_per_phase | 1,000 |
| offered_records | 70 |
| accepted_records | 52 |
| received_records | 52 |
| target_rejected_records | 18 |
| target_rejection_percent | 25.714 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 47,872 |
| received_complete_bytes | 47,872 |
| raw_tcp_bytes | 47,872 |
| total_KiB_s | N/R |
| value_KiB_s | N/R |
| producer_elapsed_percent | N/R |
| max_producer_ms | N/R |
| max_host_gap_ms | N/R |
| stack_free_words | N/R |
| recorded_integrity_flag | N/R |
| verdict | FAIL |
| performance_comparison_eligible | no |
| gdb_flash_report | 3 KB/sec, 921 bytes/write. |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 100,000 |
| phase_ms | 1,000 |
| batch_ms | 100 |
| frames_per_batch | N/R |
| poll_min_ms | N/R |
| poll_max_ms | N/R |
| host_read_pauses | N/R |
| elapsed_s | 54.844 |
| elf_sha256 | N/R |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 47,872 |
| frames | 52 |
| drain_inclusive_goodput_bytes_s | N/R |
| variable_payload_bytes_s | N/R |
| producer_elapsed_cycles | N/R |
| producer_elapsed_percent | N/R |
| stack_free_words | N/R |
| referee_input_observed | yes |
| integrity_passed | N/R |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | ["[WinError 10038] An operation was attempted on something that is not a socket"] |
| pending_target_bytes | N/R |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 128 | 1,500 | 2,500 | 10 | 10 | 0 | 1,280 | 1,280 | 10 | 1,280 | 0 | 1,280.000 | 30,602 | N/R | N/R | N/R |
| 1 | 256 | 3,000 | 4,000 | 10 | 10 | 0 | 2,560 | 2,560 | 10 | 2,560 | 0 | 2,560.000 | 64,006 | N/R | N/R | N/R |
| 2 | 512 | 4,500 | 5,500 | 10 | 10 | 0 | 5,120 | 5,120 | 10 | 5,120 | 0 | 5,120.000 | 131,154 | N/R | N/R | N/R |
| 3 | 1,024 | 6,000 | 7,000 | 10 | 10 | 0 | 10,240 | 10,240 | 10 | 10,240 | 0 | 10,240.000 | 265,606 | N/R | N/R | N/R |
| 4 | 2,048 | 7,500 | 8,500 | 10 | 10 | 0 | 20,480 | 20,480 | 10 | 20,480 | 0 | 20,480.000 | 533,869 | N/R | N/R | N/R |
| 5 | 4,096 | 9,000 | 10,000 | 10 | 2 | 8 | 40,960 | 8,192 | 2 | 8,192 | 0 | 40,960.000 | 1,106,768 | N/R | N/R | N/R |
| 6 | 8,192 | 10,500 | 11,500 | 10 | 0 | 10 | 81,920 | 0 | 0 | 0 | 0 | 81,920.000 | 2,102,611 | N/R | N/R | N/R |

ESP32 occupancy/heap/stall snapshots: N/R.

</details>

### R32

<details>
<summary>robot-rtt-soak-1kb — CLEAN</summary>

Source: [robot-rtt-soak-1kb.json](../evidence/robot-rtt-soak-1kb.json); [GDB transcript](../evidence/robot-rtt-soak-1kb.gdb.txt)

Derived counters/outcome (raw partial rates retained even for FAIL):

| KPI | Value |
|---|---|
| id | R32 |
| profile | RTTStress |
| ring_bytes | 32,768 |
| probe_version | N/R |
| requested_swd_hz | 1,000,000 |
| measured_swd_hz | N/R |
| active_phases | 1 |
| producer_ms_per_phase | 60,000 |
| offered_records | 600 |
| accepted_records | 600 |
| received_records | 600 |
| target_rejected_records | 0 |
| target_rejection_percent | 0.000 |
| accepted_missing_records | 0 |
| accepted_delivery_percent | 100.000 |
| accepted_bytes | 614,400 |
| received_complete_bytes | 614,400 |
| raw_tcp_bytes | 614,400 |
| total_KiB_s | 10.007 |
| value_KiB_s | N/R |
| producer_elapsed_percent | N/R |
| max_producer_ms | 1.999 |
| max_host_gap_ms | 593.000 |
| stack_free_words | N/R |
| recorded_integrity_flag | N/R |
| verdict | CLEAN |
| performance_comparison_eligible | yes |
| gdb_flash_report | 6 KB/sec, 921 bytes/write. |

Recorded run fields (N/R fields are absent in the original file):

| Field | Recorded value |
|---|---|
| requested_swd_hz | 1,000,000 |
| phase_ms | 60,000 |
| batch_ms | 100 |
| frames_per_batch | N/R |
| poll_min_ms | N/R |
| poll_max_ms | N/R |
| host_read_pauses | N/R |
| elapsed_s | 84.109 |
| elf_sha256 | 76b23d6d275bcd86bca0b7d18d8ad5f394145e8ed632ebfe41f087b5cf4d57c8 |
| interface | Wi-Fi 5 |
| source_ip | 192.168.4.2 |
| received_tcp_bytes | 614,400 |
| frames | 600 |
| drain_inclusive_goodput_bytes_s | 10,247.002 |
| variable_payload_bytes_s | N/R |
| producer_elapsed_cycles | N/R |
| producer_elapsed_percent | N/R |
| stack_free_words | N/R |
| referee_input_observed | yes |
| integrity_passed | N/R |
| crc_errors | 0 |
| pattern_errors | 0 |
| duplicate_frames | 0 |
| trailing_partial_bytes | 0 |
| discarded_bytes | 0 |
| socket_errors | [] |
| pending_target_bytes | 0 |

Active phases; unused zero-counter phases remain in the source JSON:

| phase | frame_bytes | start_ms | end_ms | attempts | accepted | rejected | offered_bytes | accepted_bytes | received | received_bytes | missing_accepted | offered_bytes_s | max_cycles | max_producer_ms | median_arrival_gap_ms | max_arrival_gap_ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 1,024 | 1,500 | 61,500 | 600 | 600 | 0 | 614,400 | 614,400 | 600 | 614,400 | 0 | 10,240.000 | 335,912 | 1.999 | 94.000 | 593.000 |

ESP32 occupancy/heap/stall snapshots: N/R.

</details>

## Source-artifact coverage

| Source JSON | Classification |
|---|---|
| [evidence/archive/8cd5305/evidence/firmware.json](../evidence/archive/8cd5305/evidence/firmware.json) | supporting / summary |
| [evidence/archive/8cd5305/evidence/radio.json](../evidence/archive/8cd5305/evidence/radio.json) | mock radio |
| [evidence/blackmagic-firmware.json](../evidence/blackmagic-firmware.json) | supporting / summary |
| [evidence/blackmagic-radio.json](../evidence/blackmagic-radio.json) | local-memory SEGGER/BMD radio |
| [evidence/checkpoint-validation.json](../evidence/checkpoint-validation.json) | supporting / summary |
| [evidence/f407-swd-scan-2026-12-27.json](../evidence/f407-swd-scan-2026-12-27.json) | supporting / summary |
| [evidence/hardware-connectivity-2026-12-27.json](../evidence/hardware-connectivity-2026-12-27.json) | supporting / summary |
| [evidence/optimized-lean512-1mhz.json](../evidence/optimized-lean512-1mhz.json) | physical SWD transfer |
| [evidence/optimized-lean512-4mhz.json](../evidence/optimized-lean512-4mhz.json) | physical SWD transfer |
| [evidence/optimized-lean512-maxclock.json](../evidence/optimized-lean512-maxclock.json) | physical SWD transfer |
| [evidence/optimized-radio-selftest.json](../evidence/optimized-radio-selftest.json) | local-memory SEGGER/BMD radio |
| [evidence/optimized-rtt-summary.json](../evidence/optimized-rtt-summary.json) | supporting / summary |
| [evidence/optimized-v2-lean1k-maxclock.json](../evidence/optimized-v2-lean1k-maxclock.json) | physical SWD transfer |
| [evidence/optimized-v3-large-ring-maxclock.json](../evidence/optimized-v3-large-ring-maxclock.json) | physical SWD transfer |
| [evidence/optimized-v3-lean1k-128kbps-60s.json](../evidence/optimized-v3-lean1k-128kbps-60s.json) | physical SWD transfer |
| [evidence/optimized-v3-lean1k-60s.json](../evidence/optimized-v3-lean1k-60s.json) | physical SWD transfer |
| [evidence/optimized-v3-lean256-maxclock.json](../evidence/optimized-v3-lean256-maxclock.json) | physical SWD transfer |
| [evidence/optimized-v3-lean512-96kbps-60s.json](../evidence/optimized-v3-lean512-96kbps-60s.json) | physical SWD transfer |
| [evidence/optimized-v3-lean512-maxclock.json](../evidence/optimized-v3-lean512-maxclock.json) | physical SWD transfer |
| [evidence/optimized-v4-large-ring-maxclock.json](../evidence/optimized-v4-large-ring-maxclock.json) | physical SWD transfer |
| [evidence/optimized-v4-lean1k-112000Bps-poll1-60s.json](../evidence/optimized-v4-lean1k-112000Bps-poll1-60s.json) | physical SWD transfer |
| [evidence/optimized-v4-lean1k-128000Bps-poll1-60s.json](../evidence/optimized-v4-lean1k-128000Bps-poll1-60s.json) | physical SWD transfer |
| [evidence/optimized-v4-lean1k-128kbps-60s.json](../evidence/optimized-v4-lean1k-128kbps-60s.json) | physical SWD transfer |
| [evidence/optimized-v4-lean1k-60s.json](../evidence/optimized-v4-lean1k-60s.json) | physical SWD transfer |
| [evidence/optimized-v4-lean1k-maxclock.json](../evidence/optimized-v4-lean1k-maxclock.json) | physical SWD transfer |
| [evidence/optimized-v4-lean1k-pause-backpressure.json](../evidence/optimized-v4-lean1k-pause-backpressure.json) | physical SWD transfer |
| [evidence/optimized-v4-lean1k-pause-buffered.json](../evidence/optimized-v4-lean1k-pause-buffered.json) | physical SWD transfer |
| [evidence/optimized-v4-lean256-maxclock.json](../evidence/optimized-v4-lean256-maxclock.json) | physical SWD transfer |
| [evidence/optimized-v4-lean512-96000Bps-60s.json](../evidence/optimized-v4-lean512-96000Bps-60s.json) | physical SWD transfer |
| [evidence/optimized-v4-lean512-96000Bps-poll1-60s.json](../evidence/optimized-v4-lean512-96000Bps-poll1-60s.json) | physical SWD transfer |
| [evidence/optimized-v4-lean512-maxclock.json](../evidence/optimized-v4-lean512-maxclock.json) | physical SWD transfer |
| [evidence/optimized-v4-radio-selftest.json](../evidence/optimized-v4-radio-selftest.json) | local-memory SEGGER/BMD radio |
| [evidence/release-v0.1.0-f407-rtt-paced.json](../evidence/release-v0.1.0-f407-rtt-paced.json) | physical SWD transfer |
| [evidence/release-v0.1.0-f407-rtt.json](../evidence/release-v0.1.0-f407-rtt.json) | physical SWD transfer |
| [evidence/release-v0.1.0-radio.json](../evidence/release-v0.1.0-radio.json) | local-memory SEGGER/BMD radio |
| [evidence/release-v0.1.0-wifi.json](../evidence/release-v0.1.0-wifi.json) | supporting / summary |
| [evidence/release-v0.1.0.json](../evidence/release-v0.1.0.json) | supporting / summary |
| [evidence/robot-rtt-100khz.json](../evidence/robot-rtt-100khz.json) | physical SWD transfer |
| [evidence/robot-rtt-1mhz.json](../evidence/robot-rtt-1mhz.json) | physical SWD transfer |
| [evidence/robot-rtt-build.json](../evidence/robot-rtt-build.json) | supporting / summary |
| [evidence/robot-rtt-max-2mhz.json](../evidence/robot-rtt-max-2mhz.json) | physical SWD transfer |
| [evidence/robot-rtt-max-40mhz.json](../evidence/robot-rtt-max-40mhz.json) | physical SWD transfer |
| [evidence/robot-rtt-max-4mhz.json](../evidence/robot-rtt-max-4mhz.json) | physical SWD transfer |
| [evidence/robot-rtt-max-8mhz.json](../evidence/robot-rtt-max-8mhz.json) | physical SWD transfer |
| [evidence/robot-rtt-smoke.json](../evidence/robot-rtt-smoke.json) | physical SWD transfer |
| [evidence/robot-rtt-soak-1kb.json](../evidence/robot-rtt-soak-1kb.json) | physical SWD transfer |
| [evidence/rtt-peer-recovery-2026-12-30.json](../evidence/rtt-peer-recovery-2026-12-30.json) | supporting / summary |
| [evidence/rtt-peer-recovery-auto1-2026-12-30.json](../evidence/rtt-peer-recovery-auto1-2026-12-30.json) | supporting / summary |
| [evidence/rtt-peer-recovery-auto4-2026-12-30.json](../evidence/rtt-peer-recovery-auto4-2026-12-30.json) | supporting / summary |
| [evidence/rtt-peer-recovery-initial-failure-2026-12-30.json](../evidence/rtt-peer-recovery-initial-failure-2026-12-30.json) | supporting / summary |
| [evidence/rtt-priority-auto4-2026-12-30.json](../evidence/rtt-priority-auto4-2026-12-30.json) | supporting / summary |
| [evidence/scv2-old-firmware-compat-2026-12-30.json](../evidence/scv2-old-firmware-compat-2026-12-30.json) | supporting / summary |
| [evidence/scv2-rtt-cli-summary.json](../evidence/scv2-rtt-cli-summary.json) | supporting / summary |
| [evidence/scv2-vscode-2026-12-30.json](../evidence/scv2-vscode-2026-12-30.json) | supporting / summary |
| [evidence/scv2-wireless-reflash-2026-12-30.json](../evidence/scv2-wireless-reflash-2026-12-30.json) | supporting / summary |
| [evidence/swd-recovery-2026-12-30.json](../evidence/swd-recovery-2026-12-30.json) | supporting / summary |
| [evidence/vscode-panels-2026-12-28.json](../evidence/vscode-panels-2026-12-28.json) | supporting / summary |

Additional negative/build logs are under [evidence/diagnostics](../evidence/diagnostics); archived mock reports/tests under [evidence/archive/8cd5305](../evidence/archive/8cd5305). Original higher-level narratives remain linked from the README.
