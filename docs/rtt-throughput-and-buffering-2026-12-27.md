# RTT throughput and ESP32 buffering

## Measured result

The highest completed end-to-end measurement on the current firmware was **17117.9 bytes/s, or 16.72 KiB/s**, during a 60-second saturated producer test. The F407 offered one 8192-byte frame every 100 ms. Of 600 offers, the nonblocking target RTT ring accepted 128 and rejected 472. All 128 accepted frames, exactly 1048576 bytes, arrived intact. There were no CRC, padding, duplicate, socket, partial-frame or unexplained accepted-frame errors, and no final target backlog.

This is the best observed result for this implementation and setup. It is not a fundamental RTT or ESP32 hardware limit. The rate includes protocol header and CRC bytes and is measured over first-to-last complete host frame arrival plus one 100 ms batch interval, including final drain. Startup is excluded. It is not a loss-free 80 KiB/s producer operating point.

The earlier loss-free producer soak remains **1024 bytes every 100 ms for 60 seconds**, with all 600 offers accepted and received.

| Requested SWD limit | Producer duration | Accepted / offered | Host received | Goodput KiB/s | Outcome |
|---|---:|---:|---:|---:|---|
| 2 MHz | 15 s | 27 / 150 | 27 | 12.90 | All accepted data delivered |
| 4 MHz | 15 s | 30 / 150 | 30 | 14.72 | All accepted data delivered |
| 8 MHz | 15 s | 32 / 150 | 17 | Excluded | TCP closed, 15 accepted frames missing and 640 trailing bytes |
| 40 MHz | 60 s | 128 / 600 | 128 | 16.72 | All accepted data delivered |

The requested frequency is a software timing ceiling, **not a measured SWCLK frequency**. The firmware still bit-bangs SWD using GPIO API calls and a cycle-count wait. Raising the request toward 40 MHz mainly removes inserted delay and does not establish that the wires run at 40 MHz. The failed 8 MHz run is retained as a transport reliability failure. Its cause was not isolated, and its partial receive rate must not be reported as a successful benchmark.

All tests used the Realtek USB adapter, interface Wi-Fi 5, source 192.168.4.2, to the ESP32 AP. Both target and ESP32 retained their existing firmware images during this sweep. GDB reset and configured the standalone benchmark, then detached. Actuator task startup remains disabled in that image.

## Comparison with UART and other RTT probes

At 921600 baud with 8-N-1 framing, UART carries at most **92160 bytes/s, or 90 KiB/s**, before application framing. This follows from ten wire bits per data byte. See [SEGGER's UART throughput calculation](https://kb.segger.com/J-Link_Virtual_COM_Port).

Our best observed rate is about **18.6%** of that capacity. It would require approximately **5.4 times** the current rate to match the UART line capacity. Actual UART-to-Wi-Fi end-to-end performance was not measured in this sweep.

RTT itself can exceed that UART rate. [SEGGER documents approximately 3.5 MB/s](https://kb.segger.com/RTT) with suitable current J-Link/J-Trace hardware and probe-side background handling. That figure does not apply to this ESP32 port. [Black Magic's published tests](https://black-magic.org/docs_v1/usage/rtt/) report approximately 50,000 characters/s on several wired probe platforms with their stated default buffers, polling and printf overhead. Those are examples, rather than a universal ceiling.

## What buffering would improve

### Source-level explanation of the extraction bottleneck

Further inspection found that `adiv5_mem_read_bytes()` in `main/target/adiv5.c` calls `adiv5_dp_read(AP_DRW)` for each aligned four-byte word. In `main/target/adiv5_swd.c`, `adiv5_swd_read()` performs an AP read followed immediately by a separate DP RDBUFF read. It does this for each word, rather than using consecutive posted AP reads to pipeline a block and a final RDBUFF read. The raw-access routine also appends eight idle clocks after every transaction. These are concrete opportunities to reduce transaction count and idle clocks while preserving SWD protocol requirements and error handling.

Every clock is generated in software. `swdptap.c` calls GPIO reads/writes for individual bits, and the platform GPIO wrapper calls `platform_clock_wait()` after each SWCLK edge. That function reads the CPU cycle counter and waits even when the requested half-period is only a few cycles. A high frequency request therefore does not remove function-call, GPIO, loop, direction-change, parity and protocol overhead.

There is additional fixed work per chunk. `rtt.c` reads the 24-byte control-block header and channel descriptors, copies up to 1024 payload bytes, and writes back the tail. `main.c` also checks target halt status and yields one FreeRTOS tick each loop. UART hardware handles the bit timing and framing itself, avoiding this software work for each transferred bit. [Espressif's UART documentation](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/uart.html) describes the hardware controller, FIFO and driver buffering.

The saturation results and source identify the SWD reader and its scheduling as the principal optimization targets. No per-function timing profile or actual SWCLK waveform was recorded, so the measurements do not assign an exact percentage to GPIO, redundant transactions, polling or network stalls. Pipelining may nearly halve the payload transaction count for long blocks, but it does not imply a twofold end-to-end speed increase.

For continuous extraction followed by one Wi-Fi flush every 100 ms, the ESP32 must hold at least `incoming_bytes_per_second * 0.1`, plus the backlog from network stalls and scheduling jitter. At the 921600-baud UART capacity, one interval is **9216 bytes**. A proposed 32-64 KiB ESP32 staging buffer would provide roughly 0.36-0.71 seconds of total storage at that rate, subject to the actual available heap and other firmware allocations. This sizing is a design recommendation, not a tested allocation.

Current buffering is a **32 KiB ring on the F407** and an ESP32 queue with **eight chunks of up to 1024 payload bytes**. The target generates a frame every 100 ms. The ESP32 forwards each extracted chunk as soon as possible, rather than deliberately flushing only every 100 ms. The TCP sender already runs in a separate task from the SWD/GDB reader.

The intact saturated runs show that the existing network stage could deliver all data accepted by the target at the observed extraction rate. Increasing ESP32 storage alone cannot establish a fivefold increase in sustained SWD extraction. It can reduce losses during transient network stalls. A larger target ring similarly extends burst tolerance without fixing a sustained producer/consumer rate mismatch.

There are concrete reliability and efficiency improvements worth implementing and measuring next.

- Use a bounded ESP32 byte ring with capacity/high-water/drop counters and a separate TCP sender. Size it against both the desired data rate and the allowed stall duration.
- Keep draining SWD independently of the Wi-Fi flush timer. Flush by time or size, such as 100 ms or a sufficiently large block. Batching adds latency and does not require idling SWD between sends.
- Preserve data under backpressure. The current upstream RTT reader advances the target tail before calling the backend, and ignores the backend's acceptance result. A full ESP32 queue can therefore lose data already removed from the target ring. A transport-aware reader should reserve local capacity before consuming target bytes and advance the target tail only after local retention succeeds. SWD access must remain serialized with GDB.
- Revisit the current 100 ms TCP send deadline and connection-close behavior. Increasing a queue without changing this policy will not guarantee survival of longer stalls. The failed 8 MHz run demonstrates a disconnect but does not establish which condition triggered it.
- Measure SWD read time, polling time, queue occupancy and TCP stall time separately. The current reader retrieves at most 1024 payload bytes per RTT poll, reads control metadata repeatedly and yields one FreeRTOS tick per GDB loop. Larger bounded read bursts, less repeated metadata traffic and faster GPIO/SWD routines are candidates for improving sustained extraction. Preserve debugger responsiveness and watchdog service.

For the current implementation, wireless SWD remains useful for flashing, breakpoints, inspection and modest telemetry. UART is the better demonstrated capacity target for bulk telemetry at 921600 baud. An optimized SWD/RTT implementation may improve substantially, but this sweep does not prove it can exceed that UART rate.

## Evidence and reproduction

The JSON files and corresponding `.gdb.txt` logs are in `evidence/robot-rtt-max-2mhz.*`, `robot-rtt-max-4mhz.*`, `robot-rtt-max-8mhz.*` and `robot-rtt-max-40mhz.*`. Each JSON records the exact F407 ELF SHA256, network interface, source IP, target counters and host integrity results.

Example reproduction, using the exact already-loaded RTTStress ELF and the confirmed standalone bench setup.

```powershell
python scripts/robot-rtt-stress.py --skip-load --frequency 40000000 --only-size 8192 --phase-ms 60000 --drain-ms 2000 --output evidence/robot-rtt-max-40mhz.json
```

Source findings refer to `firmware/blackmagic/backend/rtt_if.c` and the pinned `vendor/esp32_blackmagic/main/rtt.c`, `main.c` and `platform.h`. No buffering or SWD performance firmware changes were made during this investigation. The evidence and this report remain local and uncommitted.
