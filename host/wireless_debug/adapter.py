"""Host RTT-TCP -> W1 TCP adapter with bounded queues and backpressure."""
from __future__ import annotations

import errno
import secrets
import selectors
import socket
import threading
import time
from collections import deque
from dataclasses import asdict, dataclass

from .protocol import (BATCH_BYTES, BATCH_MS, MAX_PAYLOAD_BYTES, MAX_QUEUE_AGE_US,
                       MAX_U32, PENDING_MAX_US, QUEUE_RECORDS, LineFramer,
                       TelemetryRecord, encode_w1, is_allowlisted_telemetry)

RECV_BYTES = 4096


@dataclass
class AdapterStats:
    received_rtt_bytes: int = 0
    complete_lines: int = 0
    accepted_records: int = 0
    filtered_lines: int = 0
    oversize_drops: int = 0
    queue_drops: int = 0
    age_drops: int = 0
    pending_abandoned: int = 0
    queue_depth: int = 0
    queue_peak: int = 0
    records_wrapped: int = 0
    batches_prepared: int = 0
    batches_sent: int = 0
    client_attaches: int = 0
    client_disconnects: int = 0
    client_timeouts: int = 0
    rejected_clients: int = 0
    source_connects: int = 0
    source_disconnects: int = 0
    source_connect_failures: int = 0
    source_local_ip: str = ""
    client_peer: str = ""

    @property
    def bridge_drops(self) -> int:
        # Same wrapping 32-bit diagnostic counter carried inside each W1 envelope.
        return (self.oversize_drops + self.queue_drops + self.age_drops) & MAX_U32

    def snapshot(self) -> dict:
        result = asdict(self)
        result["bridge_drops"] = self.bridge_drops
        return result


class W1Adapter:
    """Single-client W1 publisher fed by one reconnecting RTT byte stream."""

    def __init__(self, source_host: str, source_port: int, listen_host: str = "0.0.0.0",
                 listen_port: int = 8881, *, boot_id: int | None = None,
                 source_bind_host: str | None = None,
                 source_interface_index: int | None = None,
                 queue_records: int = QUEUE_RECORDS, batch_bytes: int = BATCH_BYTES,
                 batch_ms: int = BATCH_MS, max_queue_age_ms: int = 500,
                 pending_max_ms: int = 500, source_reconnect_s: float = 0.5,
                 clock_us=None) -> None:
        if not (1 <= queue_records <= 1024 and 1 <= batch_ms <= 2000
                and 1 <= max_queue_age_ms <= 60_000 and 1 <= pending_max_ms <= 60_000
                and batch_bytes >= MAX_PAYLOAD_BYTES + 128 and source_reconnect_s >= 0):
            raise ValueError("adapter bounds out of range")
        self.source_host, self.source_port = source_host, source_port
        self.source_bind_host = source_bind_host
        self.source_interface_index = source_interface_index
        self.listen_host, self.listen_port = listen_host, listen_port
        self.boot_id = secrets.randbits(32) if boot_id is None else boot_id
        if not 0 <= self.boot_id <= MAX_U32:
            raise ValueError("boot_id must be unsigned 32-bit")
        self.queue_records, self.batch_bytes = queue_records, batch_bytes
        self.batch_ms, self.max_queue_age_us = batch_ms, max_queue_age_ms * 1000
        self.pending_max_us = pending_max_ms * 1000
        self.source_reconnect_s = source_reconnect_s
        self._clock_us = clock_us or (lambda: time.monotonic_ns() // 1000)
        self._framer = LineFramer()
        self._queue: deque[TelemetryRecord] = deque()
        self._pending = bytearray()
        self._pending_started_us = 0
        self._next_batch_us = 0
        self._client_attached = False
        self.stats = AdapterStats()
        self._server_sock: socket.socket | None = None
        self._client_sock: socket.socket | None = None
        self._source_sock: socket.socket | None = None
        self._source_connecting = False
        self._source_reconnect_at = 0.0
        self._source_connect_started = 0.0
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    # ---- deterministic core (clock/socket injected by tests) ----
    @property
    def pending_bytes(self) -> int:
        return len(self._pending)

    @property
    def next_batch_us(self) -> int:
        return self._next_batch_us

    def reset_source_stream(self) -> None:
        self._framer.reset()

    def ingest_rtt_bytes(self, data: bytes, now_us: int | None = None) -> list[TelemetryRecord]:
        self.stats.received_rtt_bytes += len(data)
        lines, oversize = self._framer.feed(data)
        self.stats.oversize_drops += oversize
        accepted: list[TelemetryRecord] = []
        for line in lines:
            if not line:
                continue  # empty lines are ignored, not counted as filtered
            self.stats.complete_lines += 1
            if not is_allowlisted_telemetry(line):
                self.stats.filtered_lines += 1
                continue
            captured = self._clock_us() if now_us is None else now_us
            if len(self._queue) >= self.queue_records:
                self._queue.popleft()
                self.stats.queue_drops += 1
            record = TelemetryRecord(captured, line)
            self._queue.append(record)
            accepted.append(record)
            self.stats.accepted_records += 1
        self.stats.queue_depth = len(self._queue)
        self.stats.queue_peak = max(self.stats.queue_peak, self.stats.queue_depth)
        return accepted

    def open_dashboard_client(self, now_us: int) -> None:
        # New viewer starts with newly captured data; cleared backlog is not counted.
        self._queue.clear()
        self.stats.queue_depth = 0
        if self._pending:
            self.stats.pending_abandoned += 1
        self._pending.clear()
        self._pending_started_us = 0
        self._client_attached = True
        self._next_batch_us = now_us + self.batch_ms * 1000
        self.stats.client_attaches += 1

    def close_dashboard_client(self, reason: str = "closed") -> None:
        if not self._client_attached:
            return
        if self._pending:
            self.stats.pending_abandoned += 1
        self._pending.clear()
        self._pending_started_us = 0
        self._client_attached = False
        self.stats.client_disconnects += 1
        if reason == "timeout":
            self.stats.client_timeouts += 1

    def assemble_batch(self, now_us: int) -> bytes:
        if self._pending:
            raise RuntimeError("previous batch still pending")
        while self._queue:
            record = self._queue[0]
            age_us = now_us - record.captured_us
            if age_us > self.max_queue_age_us:
                self._queue.popleft()
                self.stats.age_drops += 1
                self.stats.queue_depth = len(self._queue)
                continue
            envelope = encode_w1(self.boot_id, record.captured_us, now_us,
                                 self.stats.bridge_drops, record.payload)
            if len(self._pending) + len(envelope) > self.batch_bytes:
                break
            self._queue.popleft()
            self.stats.queue_depth = len(self._queue)
            self._pending.extend(envelope)
            self.stats.records_wrapped += 1
        if not self._pending:
            return b""
        self._pending_started_us = now_us
        self.stats.batches_prepared += 1
        return bytes(self._pending)

    def poll_send(self, sock, now_us: int) -> str:
        """Try one nonblocking send. Returns sent|pending|timeout|closed|idle."""
        if not self._pending:
            return "idle"
        if now_us - self._pending_started_us >= self.pending_max_us:
            self._pending.clear()
            self._pending_started_us = 0
            self.stats.pending_abandoned += 1
            return "timeout"
        try:
            sent = sock.send(self._pending)
        except (BlockingIOError, InterruptedError):
            return "pending"
        except OSError:
            self._pending.clear()
            self._pending_started_us = 0
            self.stats.pending_abandoned += 1
            return "closed"
        if not sent or sent <= 0:
            self._pending.clear()
            self._pending_started_us = 0
            self.stats.pending_abandoned += 1
            return "closed"
        del self._pending[:sent]
        if self._pending:
            return "pending"
        self._pending_started_us = 0
        self.stats.batches_sent += 1
        return "sent"

    # ---- network loop ----
    def _bind(self) -> None:
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            server.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((self.listen_host, self.listen_port))
        server.listen(1)
        server.setblocking(False)
        self._server_sock = server
        self.listen_port = server.getsockname()[1]

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        if self._server_sock is None:
            self._bind()
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, name="wireless-debug-adapter", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=3.0)
            if self._thread.is_alive():
                for sock in (self._client_sock, self._source_sock, self._server_sock):
                    if sock is not None:
                        try:
                            sock.close()
                        except OSError:
                            pass
                self._thread.join(timeout=1.0)
            self._thread = None

    def __enter__(self) -> "W1Adapter":
        self.start()
        return self

    def __exit__(self, *exc) -> None:
        self.stop()

    def _disconnect_client(self, sel: selectors.BaseSelector, sock, reason: str) -> None:
        try:
            sel.unregister(sock)
        except (KeyError, ValueError, OSError):
            pass
        try:
            sock.close()
        except OSError:
            pass
        if sock is self._client_sock:
            self._client_sock = None
        self.close_dashboard_client(reason)

    def _close_source(self, sel: selectors.BaseSelector) -> None:
        sock, self._source_sock = self._source_sock, None
        self._source_connecting = False
        if sock is not None:
            try:
                sel.unregister(sock)
            except (KeyError, ValueError, OSError):
                pass
            try:
                sock.close()
            except OSError:
                pass
        self._framer.reset()

    def _begin_source_connect(self, sel: selectors.BaseSelector) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            if self.source_interface_index is not None:
                import os
                if os.name != 'nt':
                    raise ValueError('interface-index currently requires Windows')
                sock.setsockopt(socket.IPPROTO_IP, 31, socket.htonl(self.source_interface_index))
            if self.source_bind_host:
                sock.bind((self.source_bind_host, 0))
            sock.setblocking(False)
            rc = sock.connect_ex((self.source_host, self.source_port))
            if rc == 0:
                self._source_sock, self._source_connecting = sock, False
                self._source_connected(sel, sock)
            elif rc in (errno.EINPROGRESS, errno.EWOULDBLOCK, 10035, 10036):
                self._source_sock, self._source_connecting = sock, True
                self._source_connect_started = time.monotonic()
                sel.register(sock, selectors.EVENT_WRITE, "source-connecting")
            else:
                raise OSError(rc, "RTT source connect_ex failed")
        except OSError:
            try:
                sock.close()
            except OSError:
                pass
            self.stats.source_connect_failures += 1
            self._source_reconnect_at = time.monotonic() + self.source_reconnect_s

    def _source_connected(self, sel: selectors.BaseSelector, sock: socket.socket) -> None:
        self._source_connecting = False
        self._source_sock = sock
        self._framer.reset()
        self.stats.source_connects += 1
        try:
            self.stats.source_local_ip = sock.getsockname()[0]
        except OSError:
            self.stats.source_local_ip = ""
        try:
            sel.modify(sock, selectors.EVENT_READ, "source")
        except KeyError:
            sel.register(sock, selectors.EVENT_READ, "source")

    def _run(self) -> None:
        sel = selectors.DefaultSelector()
        sel.register(self._server_sock, selectors.EVENT_READ, "server")
        self._source_reconnect_at = time.monotonic()
        try:
            while not self._stop_event.is_set():
                now_us = self._clock_us()
                loop_now = time.monotonic()
                if self._source_connecting and loop_now - self._source_connect_started > 5:
                    self._close_source(sel)
                    self.stats.source_connect_failures += 1
                    self._source_reconnect_at = loop_now + self.source_reconnect_s
                if self._source_sock is None and loop_now >= self._source_reconnect_at:
                    self._begin_source_connect(sel)
                if (self._client_sock is not None and self._client_attached
                        and self._pending):
                    result = self.poll_send(self._client_sock, now_us)
                    if result in ("timeout", "closed"):
                        self._disconnect_client(sel, self._client_sock,
                                                "timeout" if result == "timeout" else "closed")
                if (self._client_sock is not None and self._client_attached
                        and not self._pending and now_us >= self._next_batch_us):
                    self.assemble_batch(now_us)
                    self._next_batch_us = now_us + self.batch_ms * 1000
                    if self._pending:
                        result = self.poll_send(self._client_sock, now_us)
                        if result in ("timeout", "closed"):
                            self._disconnect_client(sel, self._client_sock,
                                                    "timeout" if result == "timeout" else "closed")

                timeout = 0.05
                if self._client_sock is not None and self._client_attached:
                    if self._pending:
                        timeout = min(timeout, 0.01)
                    else:
                        timeout = min(timeout, max(0.0, (self._next_batch_us - now_us) / 1e6))
                if self._source_sock is None:
                    timeout = min(timeout, max(0.0, self._source_reconnect_at - loop_now))
                events = sel.select(max(0.0, timeout))
                loop_now = time.monotonic()
                now_us = self._clock_us()
                for key, _mask in events:
                    kind, sock = key.data, key.fileobj
                    if kind == "server":
                        while True:
                            try:
                                conn, addr = sock.accept()
                            except (BlockingIOError, InterruptedError):
                                break
                            except OSError:
                                break
                            if self._client_sock is not None:
                                conn.close()  # one viewer only
                                self.stats.rejected_clients += 1
                                continue
                            conn.setblocking(False)
                            try:
                                conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                            except OSError:
                                pass
                            sel.register(conn, selectors.EVENT_READ, "client")
                            self._client_sock = conn
                            self.stats.client_peer = f"{addr[0]}:{addr[1]}"
                            self.open_dashboard_client(now_us)
                    elif kind == "source-connecting":
                        error = sock.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR)
                        if error:
                            self._close_source(sel)
                            self.stats.source_connect_failures += 1
                            self._source_reconnect_at = loop_now + self.source_reconnect_s
                        else:
                            self._source_connected(sel, sock)
                    elif kind == "source":
                        try:
                            data = sock.recv(RECV_BYTES)
                        except (BlockingIOError, InterruptedError):
                            continue
                        except OSError:
                            data = b""
                        if data:
                            self.ingest_rtt_bytes(data)
                        else:
                            self._close_source(sel)
                            self.stats.source_disconnects += 1
                            self._source_reconnect_at = loop_now + self.source_reconnect_s
                    elif kind == "client":
                        try:
                            data = sock.recv(RECV_BYTES)
                        except (BlockingIOError, InterruptedError):
                            continue
                        except OSError:
                            data = b""
                        if not data:
                            self._disconnect_client(sel, sock, "closed")
                        # Non-empty input is telemetry-only: drained and ignored.
        finally:
            for sock in (self._client_sock, self._source_sock, self._server_sock):
                if sock is not None:
                    try:
                        sel.unregister(sock)
                    except (KeyError, ValueError, OSError):
                        pass
                    try:
                        sock.close()
                    except OSError:
                        pass
            if self._client_attached:
                self.close_dashboard_client("stopped")
            self._client_sock = self._source_sock = self._server_sock = None
            self._source_connecting = False
            sel.close()
