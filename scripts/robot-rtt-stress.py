"""FLASH/RUN the opt-in standalone DevC RTT benchmark over the ESP32 probe.

Only use after the human confirms the actuator connections are disconnected.
The ELF must come from the selected robot_firmware standalone RTT preset.
"""
import argparse
import json
import hashlib
import os
import re
import statistics
from pathlib import Path
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'host'))
from wireless_debug.robot_stress import RobotStressParser

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--robot',type=Path,default=ROOT.parent/'robot_firmware')
    p.add_argument('--profile',choices=('RTTStress','RTTLean','RTTLean1K','RTTLean256'),default='RTTStress')
    p.add_argument('--tools',type=Path,default=Path(r'C:\ST\STM32CubeCLT_1.22.0\GNU-tools-for-STM32\bin'))
    p.add_argument('--frequency',type=int,default=100000)
    p.add_argument('--phase-ms',type=int,default=10000)
    p.add_argument('--drain-ms',type=int,default=2000)
    p.add_argument('--batch-ms',type=int,default=100)
    p.add_argument('--frames-per-batch',type=int,default=16,help='Lean profile only')
    p.add_argument('--pause-after-s',type=float,default=5,
                   help='Time after the first received frame to pause host reads')
    p.add_argument('--pause-seconds',type=float,default=0)
    p.add_argument('--poll-min-ms',type=int,default=1)
    p.add_argument('--poll-max-ms',type=int,default=1)
    p.add_argument('--interface',default='Wi-Fi 5')
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--skip-load',action='store_true')
    p.add_argument('--only-size',type=int,choices=(64,128,256,512,1024,2048,4096,8192))
    a=p.parse_args()
    if not 1<=a.batch_ms<=1000 or not 1<=a.frames_per_batch<=256 or a.pause_seconds<0 or not 1<=a.poll_min_ms<=a.poll_max_ms:
        p.error('Require batch 1..1000 ms, frames 1..256, nonnegative pause, and 1 <= min poll <= max poll')
    lean=a.profile!='RTTStress'
    if lean and a.only_size not in (None,64):p.error('Lean records are exactly 64 bytes')
    if not lean and a.only_size==64:p.error('64-byte records require a lean profile')
    elf=a.robot/'build'/a.profile/'standard_bot_v5C.elf'
    symbols={}
    listing=subprocess.check_output([str(a.tools/'arm-none-eabi-nm.exe'),'-n',str(elf)],text=True)
    for line in listing.splitlines():
        parts=line.split()
        if len(parts)==3:
            try:symbols[parts[2]]=int(parts[0],16)
            except ValueError:pass
    for name in ('wd_rtt_phase_stats','wd_rtt_complete','_SEGGER_RTT','wd_rtt_done','wd_rtt_batch_ms','SystemCoreClock'):
        if name not in symbols:raise SystemExit('Not an RTTStress ELF: missing '+name)
    cmd='Get-NetIPAddress -InterfaceAlias $env:WD_USB_INTERFACE -AddressFamily IPv4 | Where-Object AddressState -eq Preferred | Select-Object IPAddress,InterfaceIndex | ConvertTo-Json -Compress'
    info=json.loads(subprocess.check_output(['powershell','-NoProfile','-Command',cmd],
        env=dict(os.environ,WD_USB_INTERFACE=a.interface),text=True))
    if isinstance(info,list) or not info['IPAddress'].startswith('192.168.4.'):
        raise SystemExit('Join the ESP32 AP with the selected USB adapter first')
    sock=socket.socket();sock.settimeout(5)
    if a.pause_seconds:sock.setsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF,4096)
    sock.setsockopt(socket.IPPROTO_IP,31,socket.htonl(info['InterfaceIndex']))
    sock.bind((info['IPAddress'],0));sock.connect(('192.168.4.1',19021))
    sock.settimeout(.2)
    parser=RobotStressParser();stop=threading.Event();started=time.monotonic();total=0;errors=[];pauses=[]
    def receive():
        nonlocal total
        while not stop.is_set():
            if a.pause_seconds and parser.frames and not pauses and time.monotonic()-started-parser.frames[0]['received_s']>=a.pause_after_s:
                pauses.append({'start_s':time.monotonic()-started,'duration_s':a.pause_seconds})
                stop.wait(a.pause_seconds)
            try:data=sock.recv(65536)
            except socket.timeout:continue
            except OSError as exc:
                if not stop.is_set():errors.append(str(exc))
                break
            if not data:errors.append('RTT TCP closed');break
            total+=len(data);parser.feed(data,time.monotonic()-started)
    thread=threading.Thread(target=receive,daemon=True);thread.start()
    a.output.parent.mkdir(parents=True,exist_ok=True)
    log_path=a.output.with_suffix('.gdb.txt')
    with tempfile.TemporaryDirectory(prefix='robot-rtt-') as temp:
        temp=Path(temp);stats_file=temp/'stats.bin';status_file=temp/'status.bin'
        cb=symbols['_SEGGER_RTT']
        commands=['set pagination off','set confirm off','set remotetimeout 60',
            'target extended-remote 192.168.4.1:2345','monitor version','monitor rtt_transport',f'monitor frequency {a.frequency}',
            'monitor swdp_scan','attach 1']
        if not a.skip_load:commands+=['load']
        commands+=['starti','break main','continue','delete breakpoints',
            f'set variable wd_rtt_phase_ms={a.phase_ms}',f'set variable wd_rtt_drain_ms={a.drain_ms}',
            f'set variable wd_rtt_batch_ms={a.batch_ms}',
            f'set variable wd_rtt_phase_mask={1 if lean else (1<<((128,256,512,1024,2048,4096,8192).index(a.only_size)) if a.only_size else 127)}']
        if lean:commands+=[f'set variable wd_rtt_frames_per_batch={a.frames_per_batch}']
        commands+=[
            f'monitor rtt ram {cb:x} {cb+128:x}','monitor rtt channel 1',f'monitor rtt poll {a.poll_max_ms} {a.poll_min_ms} 100',
            'monitor rtt enable','break wd_rtt_complete','continue',
            f'dump binary memory {stats_file.as_posix()} &wd_rtt_phase_stats ((char*)&wd_rtt_phase_stats+sizeof(wd_rtt_phase_stats))',
            f'dump binary memory {status_file.as_posix()} &wd_rtt_done ((char*)&wd_rtt_done+4)',
            f'printf "PENDING=%u CLOCK=%u\\n",wd_rtt_pending_bytes,*(unsigned int*)0x{symbols["SystemCoreClock"]:x}',
            'monitor rtt status','monitor rtt_transport']
        if lean:commands+=['printf "PRODUCER_CYCLES=%llu STACK_FREE_WORDS=%u\\n",wd_rtt_producer_cycles,wd_rtt_stack_free_words']
        commands+=['monitor rtt disable','detach','quit']
        script=temp/'run.gdb';script.write_text('\n'.join(commands)+'\n')
        with log_path.open('w') as log:
            proc=subprocess.Popen([str(a.tools/'arm-none-eabi-gdb.exe'),'-nx','-batch',str(elf),'-x',str(script)],stdout=log,stderr=subprocess.STDOUT)
            try:rc=proc.wait(timeout=180+(a.phase_ms+a.drain_ms)*7/1000)
            except subprocess.TimeoutExpired:
                proc.terminate();proc.wait();rc=-1
        if stats_file.exists():
            raw=stats_file.read_bytes()
            expected=sum(struct.unpack_from('<9I',raw,i*36)[4] for i in range(7))
            deadline=time.monotonic()+30
            while total<expected and not errors and time.monotonic()<deadline:time.sleep(.05)
        time.sleep(.3);stop.set();sock.close();thread.join(2)
        if rc or not stats_file.exists() or not status_file.exists() or status_file.read_bytes()!=b'\x01\0\0\0':
            print(log_path.read_text()[-5000:])
            raise SystemExit('GDB benchmark failed. Evidence: '+str(log_path))
        log_text=log_path.read_text()
        clock_hz=int(re.search(r'CLOCK=(\d+)',log_text).group(1))
        pending=int(re.search(r'PENDING=(\d+)',log_text).group(1))
        raw=stats_file.read_bytes();phases=[]
        for i in range(7):
            fields=struct.unpack_from('<9I',raw,i*36)
            row=dict(zip(('attempts','accepted','rejected','offered_bytes','accepted_bytes','start_ms','end_ms','max_cycles','frame_bytes'),fields))
            frames=[f for f in parser.frames if f['phase']==i]
            row.update(phase=i,received=len(frames),received_bytes=sum(f['bytes'] for f in frames),
                missing_accepted=row['accepted']-len(frames),offered_bytes_s=row['offered_bytes']*1000/max(1,row['end_ms']-row['start_ms']),
                max_producer_ms=row['max_cycles']*1000/clock_hz)
            gaps=[(y['received_s']-x['received_s'])*1000 for x,y in zip(frames,frames[1:])]
            if gaps:row.update(median_arrival_gap_ms=statistics.median(gaps),max_arrival_gap_ms=max(gaps))
            phases.append(row)
    span=(parser.frames[-1]['received_s']-parser.frames[0]['received_s']+a.batch_ms/1000) if parser.frames else 0
    transport=[{key:int(value) for key,value in re.findall(r'(\w+)=(\d+)',line)}
               for line in log_text.splitlines() if line.startswith('RTT_TRANSPORT ')]
    result=dict(requested_swd_hz=a.frequency,batch_ms=a.batch_ms,phase_ms=a.phase_ms,
        target_profile=a.profile,frames_per_batch=a.frames_per_batch if lean else 1,
        poll_min_ms=a.poll_min_ms,poll_max_ms=a.poll_max_ms,host_read_pauses=pauses,
        transport_snapshots=transport,
        elf_sha256=hashlib.sha256(elf.read_bytes()).hexdigest(),pending_target_bytes=pending,
        drain_inclusive_goodput_bytes_s=total/span if span else 0,
        interface=a.interface,source_ip=info['IPAddress'],received_tcp_bytes=total,
        frames=len(parser.frames),crc_errors=parser.crc_errors,pattern_errors=parser.pattern_errors,
        duplicate_frames=len(parser.frames)-len({(f['run'],f['seq']) for f in parser.frames}),
        trailing_partial_bytes=len(parser.buffer),discarded_bytes=parser.discarded,
        socket_errors=errors,referee_input_observed=any(f['robot_rx'] or f['power_rx'] or f['game_rx'] for f in parser.frames),
        phases=phases,referee_samples=parser.frames[:3],gdb_log=log_path.name,
        elapsed_s=round(time.monotonic()-started,3))
    if lean:
        cycles,free=map(int,re.search(r'PRODUCER_CYCLES=(\d+) STACK_FREE_WORDS=(\d+)',log_text).groups())
        result.update(producer_elapsed_cycles=cycles,stack_free_words=free,
            producer_elapsed_percent=cycles/clock_hz/(a.phase_ms/1000)*100,
            variable_payload_bytes_s=result['drain_inclusive_goodput_bytes_s']*48/64)
    result['integrity_passed']=bool(parser.frames) and not any((
        result['crc_errors'],result['pattern_errors'],result['duplicate_frames'],
        result['trailing_partial_bytes'],result['discarded_bytes'],errors,pending,
        any(row['missing_accepted'] for row in phases)))
    if transport and transport[-1]['rejected']!=transport[0]['rejected']:
        result['integrity_passed']=False
    a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
    if not result['integrity_passed']:raise SystemExit('RTT integrity failed; see saved evidence')

if __name__=='__main__':main()
