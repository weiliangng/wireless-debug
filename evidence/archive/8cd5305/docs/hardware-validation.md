> Historical snapshot from commit 8cd5305. Superseded by the current README; the mock firmware is no longer a supported build.

# Hardware validation, 2026-12-27

The supervisor ran these physical checks separately from worker host tests.

## USB Wi-Fi

Realtek 8811CU on Windows interface Wi-Fi 5, driver 1030.38.712.2019, connected at reported 433.3 Mbps. Scan succeeded. An HTTPS socket explicitly set Windows IP_UNICAST_IF to interface 21 and bound source 192.168.1.26. Connection to 1.1.1.1:443 with certificate verification for cloudflare-dns.com succeeded with TLS 1.3, HTTP 301, 557 bytes received, 188 ms for the measured operation. Reported adapter receive/transmit packet errors were both zero. This is connectivity evidence, not sustained throughput or reliability evidence. The previously staged newer driver was not active during this check.

The existing saved home-network profile was copied to the USB adapter without exporting a plaintext key. Temporary XML was deleted. No credentials are stored in this repository.

## ESP32

The first board failed automatic download entry with boot mode 0x13. The user replaced it. The replacement on COM5 passed esptool flash_id with automatic USB reset:
- ESP32-D0WD-V3, silicon revision 3.1
- 240 MHz dual core, 40 MHz crystal
- 4 MB SPI flash
- MAC 38:18:2b:95:d7:58

The initial backup read was cancelled and any partial backup removed at the user's request. The user authorized replacing the existing ESP32 firmware for isolated tests.

## Scope

The user reports the target connections are unsoldered. No SCV2 SWD attach, target halt/reset/flash, real SEGGER RTT capture, or physical end-to-end target debug has been validated.
