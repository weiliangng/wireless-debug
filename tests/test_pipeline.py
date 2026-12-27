import pathlib
import socket
import sys
import threading
import time
import unittest

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'host'))
sys.path.insert(0,str(ROOT.parent/'scv2-dashboard'/'src'))
from wireless_debug.protocol import LineFramer, encode_w1, is_allowlisted_telemetry
from wireless_debug.adapter import W1Adapter
from wireless import WirelessRecord
from scv2_dashboard import parse_t1, FIELDS, T2_FIELDS, T4_FIELDS

class Tests(unittest.TestCase):
    def test_fragment_and_crlf(self):
        f=LineFramer()
        self.assertEqual(f.feed(b'T4,1'),([],0))
        self.assertEqual(f.feed(b',2\r\nT1,0\n'),([b'T4,1,2',b'T1,0'],0))

    def test_oversize_recovers(self):
        f=LineFramer(6)
        self.assertEqual(f.feed(b'x'*1000),( [],1))
        self.assertEqual(f.feed(b'\nT1,0\n'),([b'T1,0'],0))
        f.feed(b'bad'); f.reset()
        self.assertEqual(f.feed(b'T2,1\n')[0],[b'T2,1'])

    def test_filter(self):
        for prefix in ('T1','T2','T3','T4','D1','D2','L1'):
            self.assertTrue(is_allowlisted_telemetry((prefix+',0').encode()))
        for bad in (b'CLI,1',b'T4,\x00',b'W1,1',b''):
            self.assertFalse(is_allowlisted_telemetry(bad))

    def test_invalid_metadata(self):
        for values in ((-1,0,1,0),(1,2,1,0),(1,0,1,2**32)):
            with self.assertRaises(ValueError):
                encode_w1(*values,b'T1,0')

    def test_source_reset_discards_partial(self):
        a=W1Adapter('127.0.0.1',1)
        a.ingest_rtt_bytes(b'T1,stale')
        a.reset_source_stream()
        accepted=a.ingest_rtt_bytes(b'T4,2\n',now_us=1)
        self.assertEqual([record.payload for record in accepted],[b'T4,2'])

    def test_dashboard(self):
        for name,fields in [('T1',FIELDS),('T2',T2_FIELDS),('T3',T2_FIELDS),('T4',T4_FIELDS)]:
            raw=(name+','+','.join('0' for _ in fields)).encode()
            record=WirelessRecord.parse(encode_w1(1,10,20,0,raw).decode())
            self.assertEqual(record.telemetry,raw.decode())
            self.assertIsNotNone(parse_t1(record.telemetry))
        for name in ('D1','D2','L1'):
            raw=(name+',0').encode()
            self.assertEqual(WirelessRecord.parse(encode_w1(1,0,1,0,raw).decode()).telemetry,raw.decode())

    def test_bounds_and_backpressure(self):
        a=W1Adapter('127.0.0.1',1,queue_records=2)
        a.open_dashboard_client(0)
        a.ingest_rtt_bytes(b'T1,0\n'*5,now_us=1)
        self.assertEqual(a.stats.queue_drops,3)
        self.assertLessEqual(a.stats.queue_depth,2)
        a.assemble_batch(2)
        class Blocked:
            def send(self,data): raise BlockingIOError()
        self.assertEqual(a.poll_send(Blocked(),3),'pending')
        self.assertEqual(a.poll_send(Blocked(),600002),'timeout')
        a.ingest_rtt_bytes(b'T1,0\n',now_us=1)
        self.assertEqual(a.assemble_batch(1000000),b'')
        self.assertGreater(a.stats.age_drops,0)

    def test_real_tcp_reconnect(self):
        raw=(ROOT/'fixtures'/'synthetic-t4.csv').read_bytes()
        with socket.create_server(('127.0.0.1',0)) as source:
            source.settimeout(3)
            with W1Adapter('127.0.0.1',source.getsockname()[1],'127.0.0.1',0,source_reconnect_s=.02) as a:
                for attempt in range(2):
                    upstream,_=source.accept()
                    with upstream, socket.create_connection(('127.0.0.1',a.listen_port),timeout=3) as client:
                        client.settimeout(3)
                        # Ensure the viewer is registered before sending source data.
                        deadline=time.monotonic()+2
                        while a.stats.client_attaches<attempt+1 and time.monotonic()<deadline:
                            time.sleep(.01)
                        upstream.sendall(b'filtered log\n'+raw[:7])
                        upstream.sendall(raw[7:])
                        data=b''
                        while b'\n' not in data: data+=client.recv(4096)
                        record=WirelessRecord.parse(data.split(b'\n')[0].decode())
                        self.assertEqual(record.telemetry,raw.decode().strip())
                        self.assertIsNotNone(parse_t1(record.telemetry))
                    time.sleep(.15)
                self.assertGreaterEqual(a.stats.source_connects,2)
                self.assertGreaterEqual(a.stats.filtered_lines,2)

if __name__=='__main__': unittest.main()
