"""Windows radio test pinned to the named USB adapter, plus dashboard parser."""
import argparse
import json
import os
import pathlib
import socket
import subprocess
import sys
import time

ROOT=pathlib.Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument('--interface',default='Wi-Fi 5')
p.add_argument('--host',default='192.168.4.1')
p.add_argument('--dashboard',type=pathlib.Path,default=ROOT.parent/'scv2-dashboard')
p.add_argument('--output',type=pathlib.Path)
a=p.parse_args()
# Pass the alias through an environment variable to preserve spaces in Windows PowerShell.
command="Get-NetIPAddress -InterfaceAlias $env:WIRELESS_DEBUG_INTERFACE -AddressFamily IPv4 | Where-Object AddressState -eq Preferred | Select-Object IPAddress,InterfaceIndex | ConvertTo-Json -Compress"
env=dict(os.environ,WIRELESS_DEBUG_INTERFACE=a.interface)
info=json.loads(subprocess.check_output(['powershell','-NoProfile','-Command',command],env=env,text=True))
if isinstance(info,list): raise SystemExit('Expected one preferred IPv4 address')
ip,index=info['IPAddress'],int(info['InterfaceIndex'])
print('Pinned USB interface',index,'source',ip,flush=True)
def bound_connect(port):
    s=socket.socket(); s.settimeout(5)
    s.setsockopt(socket.IPPROTO_IP,31,socket.htonl(index))
    s.bind((ip,0)); s.connect((a.host,port))
    return s
with bound_connect(80) as s:
    s.sendall(b'GET /status HTTP/1.0\r\nHost: probe\r\n\r\n')
    response=b''
    while True:
        part=s.recv(4096)
        if not part: break
        response+=part
status=json.loads(response.split(b'\r\n\r\n',1)[1])
assert status['mode']=='MOCK_TRANSPORT_ONLY',status
sys.path.insert(0,str(ROOT/'host'))
sys.path.insert(0,str(a.dashboard/'src'))
from wireless_debug.adapter import W1Adapter
from wireless import WirelessRecord
from scv2_dashboard import parse_t1
received=0
started=time.monotonic()
with W1Adapter(a.host,19021,'127.0.0.1',0,source_bind_host=ip,source_interface_index=index) as adapter:
    for attempt in range(2):
        with socket.create_connection(('127.0.0.1',adapter.listen_port),timeout=5) as viewer:
            viewer.settimeout(5)
            buffer=b''; count=0
            while count<20:
                block=viewer.recv(4096)
                if not block: raise RuntimeError('Dashboard TCP closed')
                buffer+=block
                while b'\n' in buffer:
                    line,buffer=buffer.split(b'\n',1)
                    parsed=WirelessRecord.parse(line.decode('ascii'))
                    assert parse_t1(parsed.telemetry) is not None
                    count+=1; received+=1
        time.sleep(.25)
    stats=adapter.stats.snapshot()
    assert stats['source_local_ip']==ip
result=dict(mode='MOCK_TRANSPORT_ONLY',interface=a.interface,interface_index=index,
            local_ip=ip,remote=a.host,validated_frames=received,viewer_sessions=2,
            elapsed_s=round(time.monotonic()-started,3),status=status,adapter=stats)
text=json.dumps(result,indent=2)
if a.output: a.output.write_text(text+'\n',encoding='utf-8')
print(text)
