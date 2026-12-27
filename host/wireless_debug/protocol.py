"""Bounded RTT line framing and W1 envelopes matching ESP-Serial-Bridge."""
from __future__ import annotations

from dataclasses import dataclass

# Convention match: ESP-Serial-Bridge scv2_wireless.h / scv2_protocol.h.
MAX_RECORD_BYTES = 640
MAX_PAYLOAD_BYTES = MAX_RECORD_BYTES - 1  # CR is removed; LF is the delimiter
MAX_W1_ENVELOPE_BYTES = MAX_RECORD_BYTES + 96
BATCH_BYTES = 16_384
QUEUE_RECORDS = 64
BATCH_MS = 100
MAX_QUEUE_AGE_US = 500_000
PENDING_MAX_US = 500_000
MAX_U32 = 0xFFFF_FFFF
MAX_I63 = 0x7FFF_FFFF_FFFF_FFFF
TELEMETRY_PREFIXES = (b"T1,", b"T2,", b"T3,", b"T4,", b"D1,", b"D2,", b"L1,")


@dataclass(frozen=True)
class TelemetryRecord:
    captured_us: int
    payload: bytes


def is_allowlisted_telemetry(line: bytes) -> bool:
    """Prefix allowlist plus printable ASCII. Schema validation stays in dashboard."""
    return (len(line) >= 3 and line.startswith(TELEMETRY_PREFIXES)
            and all(0x20 <= byte <= 0x7E for byte in line))


class LineFramer:
    """LF-delimited byte framer bounded to MAX_PAYLOAD_BYTES per record."""

    def __init__(self, max_payload: int = MAX_PAYLOAD_BYTES) -> None:
        if max_payload < 3:
            raise ValueError("max_payload must be at least 3")
        self._max_payload = max_payload
        self._buffer = bytearray()
        self._discarding = False

    @property
    def discarding(self) -> bool:
        return self._discarding

    def reset(self) -> None:
        """Discard any partial line without counting it as an oversized drop."""
        self._buffer.clear()
        self._discarding = False

    def feed(self, data: bytes) -> tuple[list[bytes], int]:
        """Return (complete LF-stripped payloads, oversized line events)."""
        lines: list[bytes] = []
        oversize = 0
        for byte in data:
            if byte == 0x0A:  # LF
                if self._discarding:
                    self._discarding = False
                else:
                    lines.append(bytes(self._buffer))
                self._buffer.clear()
            elif byte == 0x0D:  # CR is ignored like the ESP UART capture path
                continue
            elif self._discarding:
                continue
            elif len(self._buffer) < self._max_payload:
                self._buffer.append(byte)
            else:
                self._buffer.clear()
                self._discarding = True
                oversize += 1
        return lines, oversize


def encode_w1(boot_id: int, captured_us: int, prepared_us: int,
              bridge_drops: int, payload: bytes) -> bytes:
    """Build one unchanged W1 record for an allowlisted telemetry payload."""
    if not (0 <= boot_id <= MAX_U32 and 0 <= bridge_drops <= MAX_U32):
        raise ValueError("W1 boot_id and bridge_drops must be unsigned 32-bit")
    if not (0 <= captured_us <= prepared_us <= MAX_I63):
        raise ValueError("W1 requires 0 <= captured_us <= prepared_us <= INT64_MAX")
    if not payload or len(payload) > MAX_PAYLOAD_BYTES:
        raise ValueError("W1 payload size outside adapter bounds")
    if any(byte in (0x0A, 0x0D) for byte in payload):
        raise ValueError("W1 payload must not contain LF or CR")
    header = f"W1,{boot_id},{captured_us},{prepared_us},{bridge_drops},".encode("ascii")
    return header + payload + b"\n"
