"""Stall one RTT viewer and verify a replacement can connect; no CPU control.

Close other RTT viewers first. This intentionally causes telemetry loss while
the target/ESP buffers fill. Counters use read-only TCP 19023, never GDB.
"""
import argparse
import json
from pathlib import Path
import socket
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='192.168.4.1')
    parser.add_argument('--stall-seconds', type=float, default=12)
    parser.add_argument('--output', type=Path, default=Path('build/rtt-peer-recovery.json'))
    cfg = parser.parse_args()
    if cfg.stall_seconds < 8: parser.error('Allow at least eight seconds to fill buffers and time out')
    def snapshot():
        with socket.create_connection((cfg.host,19023),timeout=3) as connection:
            data=bytearray()
            while b'\n' not in data:
                block=connection.recv(2048)
                if not block:raise ConnectionError('No probe status')
                data.extend(block)
                if len(data)>8192:raise ValueError('Oversized probe status')
            result=json.loads(data.partition(b'\n')[0])
            if result.get('protocol')!='WD-STATUS/1':raise ValueError('auto2 probe status is required')
            return result
    started = time.monotonic()
    result = dict(host=cfg.host, stall_seconds=cfg.stall_seconds, target_control_commands=0)
    with socket.socket() as slow:
        slow.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1024)
        slow.settimeout(5); slow.connect((cfg.host, 19021))
        result['local_address'] = slow.getsockname()[0]
        result['receiver_buffer'] = slow.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF)
        result['initial_bytes'] = len(slow.recv(128))
        result['before'] = snapshot()
        time.sleep(cfg.stall_seconds)
        # Keep the old socket open: the probe must evict it by itself.
        with socket.create_connection((cfg.host, 19021), timeout=3) as fresh:
            fresh.settimeout(5)
            data = bytearray()
            deadline = time.monotonic()+1
            while time.monotonic() < deadline:
                block = fresh.recv(16384)
                if not block: break
                data.extend(block)
            result['replacement_bytes'] = len(data)
            result['replacement_has_T4'] = b'T4,' in data
            result['after'] = snapshot()
    before = result['before']['stalled_disconnects']
    after = result['after']['stalled_disconnects']
    result.update(stalled_peer_evicted=after > before, elapsed_s=round(time.monotonic()-started,3))
    result['passed'] = bool(result['stalled_peer_evicted'] and result['replacement_has_T4'])
    cfg.output.parent.mkdir(parents=True, exist_ok=True)
    cfg.output.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
    return int(not result['passed'])


if __name__ == '__main__': raise SystemExit(main())
