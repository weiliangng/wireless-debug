"""Exercise the real GDB server, RTT commands and SEGGER/BMD memory bench over USB Wi-Fi.

Does not scan, attach, halt, reset, read or flash any external target.
"""
import argparse
import json
import os
import re
from pathlib import Path
import socket
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'host'))
from wireless_debug.adapter import W1Adapter
from wireless_debug.dashboard_contract import WirelessRecord,parse_t1

class RSP:
    def __init__(self,sock): self.sock=sock;self.sock.settimeout(15)
    def byte(self):
        data=self.sock.recv(1)
        if not data:raise RuntimeError('GDB connection closed')
        return data
    def command(self,text):
        data=text.encode('ascii')
        self.sock.sendall(b'$'+data+b'#'+('%02x'%(sum(data)&255)).encode())
        console=''
        while True:
            c=self.byte()
            if c==b'-':raise RuntimeError('GDB rejected request checksum')
            if c!=b'$':continue
            packet=b''
            while True:
                c=self.byte()
                if c==b'#':break
                packet+=c
            checksum=int(self.byte()+self.byte(),16)
            if sum(packet)&255!=checksum:raise RuntimeError('Invalid GDB response checksum')
            self.sock.sendall(b'+')
            if packet.startswith(b'O') and packet!=b'OK':
                console+=bytes.fromhex(packet[1:].decode()).decode(errors='replace')
            else:return packet.decode(),console
    def monitor(self,text):return self.command('qRcmd,'+text.encode().hex())

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--interface',default='Wi-Fi 5')
    p.add_argument('--host',default='192.168.4.1')
    p.add_argument('--output',type=Path)
    a=p.parse_args()
    command='Get-NetIPAddress -InterfaceAlias $env:WIRELESS_DEBUG_INTERFACE -AddressFamily IPv4 | Where-Object AddressState -eq Preferred | Select-Object IPAddress,InterfaceIndex | ConvertTo-Json -Compress'
    info=json.loads(subprocess.check_output(['powershell','-NoProfile','-Command',command],
        env=dict(os.environ,WIRELESS_DEBUG_INTERFACE=a.interface),text=True))
    if isinstance(info,list):raise RuntimeError('Expected one preferred IPv4 address')
    ip,index=info['IPAddress'],info['InterfaceIndex']
    gdb=socket.socket();gdb.settimeout(10)
    gdb.setsockopt(socket.IPPROTO_IP,31,socket.htonl(index));gdb.bind((ip,0))
    gdb.connect((a.host,2345));rsp=RSP(gdb)
    replies={}
    try:
        replies['supported']=rsp.command('qSupported')
        replies['version']=rsp.monitor('version')
        if any(tag in replies['version'][1] for tag in ('-wd-rtt-auto','-wd-rtt-recover')):
            raise RuntimeError('Legacy isolated-radio test requires the v0.1.0/cli1 polling model. '
                'Automatic probe builds intentionally pause streaming during an unattached GDB session. '
                'Use check-rtt-peer-recovery.py and docs/rtt-coexistence-2026-12-30.md; no synthetic data was injected.')
        for cmd in ('rtt status','rtt enable','rtt status','rtt disable'):
            replies[cmd]=rsp.monitor(cmd)
            assert replies[cmd][0]=='OK',(cmd,replies[cmd])
        with W1Adapter(a.host,19021,'127.0.0.1',0,source_bind_host=ip,source_interface_index=index) as adapter:
            with socket.create_connection(('127.0.0.1',adapter.listen_port),timeout=5) as viewer:
                viewer.settimeout(5)
                deadline=time.monotonic()+5
                while (adapter.stats.source_connects<1 or adapter.stats.client_attaches<1) and time.monotonic()<deadline:time.sleep(.02)
                assert adapter.stats.source_connects==1
                replies['rtt_selftest']=rsp.monitor('rtt_selftest')
                assert replies['rtt_selftest'][0]=='OK',replies
                assert 'found=1 written=20 drained=1' in replies['rtt_selftest'][1],replies
                frames=[];buffer=b''
                deadline=time.monotonic()+6
                while len(frames)<20 and time.monotonic()<deadline:
                    block=viewer.recv(8192)
                    if not block:raise RuntimeError('Dashboard endpoint closed')
                    buffer+=block
                    while b'\n' in buffer:
                        line,buffer=buffer.split(b'\n',1)
                        record=WirelessRecord.parse(line.decode())
                        assert parse_t1(record.telemetry) is not None
                        assert record.telemetry==(ROOT/'fixtures'/'synthetic-t4.csv').read_text().strip()
                        frames.append(record.telemetry)
                assert len(frames)==20,len(frames)
            stats=adapter.stats.snapshot()
            assert stats['source_local_ip']==ip
        # Verify GDB remains responsive after real RTT polling and TCP transfer.
        replies['after']=rsp.monitor('rtt status')
        assert replies['after'][0]=='OK'
        # Without a viewer, retain records in the ESP32 staging buffer.
        time.sleep(.2)
        replies['without_viewer']=rsp.monitor('rtt_selftest')
        assert replies['without_viewer'][0]=='OK'
        assert 'found=1 written=20 drained=1' in replies['without_viewer'][1]
        drops=re.search(r'transport_drops=(\d+)',replies['without_viewer'][1])
        assert drops and int(drops.group(1))==0,replies['without_viewer']
        replies['buffered']=rsp.monitor('rtt_transport')
        assert replies['buffered'][0]=='OK'
        retained=socket.socket();retained.settimeout(10)
        retained.setsockopt(socket.IPPROTO_IP,31,socket.htonl(index));retained.bind((ip,0))
        retained.connect((a.host,19021))
        raw=b''
        while raw.count(b'\n')<20:
            block=retained.recv(8192)
            if not block:raise RuntimeError('RTT closed while draining retained records')
            raw+=block
        retained.close()
        expected=(ROOT/'fixtures'/'synthetic-t4.csv').read_text().strip().encode()
        assert raw.splitlines()==[expected]*20
        replies['drained']=rsp.monitor('rtt_transport')
        assert replies['drained'][0]=='OK'
        assert re.search(r'\bused=0\b',replies['drained'][1])
        replies['gdb_after_disconnect']=rsp.monitor('version')
        assert replies['gdb_after_disconnect'][0]=='OK'
        result=dict(interface=a.interface,interface_index=index,source_ip=ip,
                    path='SEGGER RTT -> BMD poll_rtt over local memory -> RTT TCP -> W1 -> production parser',
                    external_swd_tested=False,validated_frames=len(frames),retained_frames=20,gdb=replies,adapter=stats)
    finally:gdb.close()
    text=json.dumps(result,indent=2)
    if a.output:a.output.write_text(text+'\n')
    print(text)

if __name__=='__main__':main()
