# Wireless Debug

An isolated integration project for wireless SCV2 debugging and telemetry using
an ESP32, Black Magic Debug and SEGGER RTT. The current milestone is a working
transport bench test. Real target SWD debugging, flashing and RTT extraction
remain to be implemented and tested after wiring.

## What runs today

- A classic ESP32 test image creates a `WirelessDebug-TEST-xxxxxx` access point.
  The test password is `33013401`, matching the serial bridge convention.
- `/status` identifies the image as `MOCK_TRANSPORT_ONLY`. Port 19021 emits
  synthetic T4 records at 10 Hz. It does no SWD, target UART or RTT capture.
- A Python adapter reads raw CSV over TCP and publishes unchanged records in
  W1 envelopes on loopback port 8881, with 100 ms batches and one viewer.
- The current production SCV2 dashboard accepts this output through its
  **Wi-Fi TCP (100 ms)** transport at `127.0.0.1:8881`.
- Unit and real TCP tests import the sibling dashboard's production parsers.

No GDB server is implemented by the test image. Port 2345 is reserved for the
future real Black Magic integration. Synthetic data must only be used in an
offline test dashboard session.

## Build and isolated test

Use Python 3.10 or later. The host adapter itself uses the standard library.
The integration tests use the existing sibling `scv2-dashboard/.venv`, including
its Qt dependencies. Set a different dashboard path in the scripts if needed.

```powershell
./scripts/test-host.ps1
& ../scv2-dashboard/.venv/Scripts/python.exe scripts/generate-fixture.py
platformio run
# Replaces the connected classic ESP32 firmware. Target wires must be disconnected.
platformio run -t upload --upload-port COM5
```

Join the test AP using the USB Wi-Fi adapter. Keep the PC's other adapter on its
usual network. Then run the physical radio and dashboard parser test.

```powershell
& ../scv2-dashboard/.venv/Scripts/python.exe scripts/test-radio.py --interface 'Wi-Fi 5'
$env:PYTHONPATH = 'host'
python -m wireless_debug --source 192.168.4.1 --source-ip <USB-adapter-IPv4> --interface-index <USB-interface-index>
```

The radio test uses Windows `IP_UNICAST_IF` and an explicit source IPv4 address.
It fails if that interface has no usable address. The CLI uses the same binding
when supplied both options. Use the dashboard with the adapter running and the
automated test stopped, since the publisher accepts one viewer.

For a hardware-free test, run `python scripts/mock-rtt.py` in a separate terminal,
then `python -m wireless_debug` with `PYTHONPATH=host`.

## Protocol and limits

The adapter follows `ESP-Serial-Bridge` W1 field order, allowlist
T1/T2/T3/T4/D1/D2/L1, 640-byte capture capacity, bounded queue, 100 ms batching,
500 ms queue age and send timeout. CR is removed and LF delimits records.
Incoming dashboard bytes are discarded. Telemetry travels only toward the PC.
The allowlist validates prefixes and printable ASCII. Full field schema
validation belongs to the dashboard. It never rewrites payload fields.

W1 capture/prepared timestamps are **host monotonic receipt and batching times**
in this prototype. Its boot ID identifies a host adapter session. They do not
measure MCU generation time, RTT polling delay or ESP capture time. Drop counts
cover adapter oversize, queue and age losses, and cannot reveal target RTT buffer
losses. Pending batch abandonment has a separate diagnostic counter.

## Next integration milestone

The intended path is SCV2 record emitter → SEGGER RTT up-buffer → ESP32 SWD
reader → raw RTT TCP 19021 → host W1 adapter → existing dashboard. GDB uses a
separate TCP connection on port 2345 to the real Black Magic server.

See [architecture and source audit](docs/architecture.md),
[hardware validation](docs/hardware-validation.md) and
[validation results](docs/validation.md). Existing SCV2, dashboard and serial
bridge checkouts are unchanged. No target pin assignments have been assumed.
