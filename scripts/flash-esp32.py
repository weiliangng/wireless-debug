"""Flash a complete-at-0x0 release image to a classic ESP32 with >=4 MB flash.

Requires esptool 4.11.0 and pyserial, or PlatformIO's cached tools. Replaces the
bootloader, partition table, NVS area and application; no backup is made.
"""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import time

import serial

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port', required=True)
    p.add_argument('--image', required=True, type=Path)
    a = p.parse_args()
    data = a.image.read_bytes()
    if len(data) <= 0x10000 or data[0x1000] != 0xe9 or data[0x10000] != 0xe9:
        p.error('Expected the merged FULL image with bootloader at 0x1000 and app at 0x10000')
    cached = Path.home()/'.platformio/packages/tool-esptoolpy/esptool.py'
    tool = [sys.executable, str(cached)] if cached.exists() else [sys.executable, '-m', 'esptool']
    def run(*args):
        command = tool + ['--chip', 'esp32', '--port', a.port, '--baud', '460800', *args]
        print('> '+subprocess.list2cmdline(command), flush=True)
        process = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
        print(process.stdout, end='', flush=True)
        if process.returncode: raise SystemExit(process.returncode)
        return process.stdout
    print('IMAGE SHA256 '+hashlib.sha256(data).hexdigest(), flush=True)
    identity = run('flash_id')
    if not re.search(r'^Chip is ESP32(?:[ \t]|-(?:D[0-9]|S0|U[0-9]|PICO)[A-Z0-9-]*[ \t])', identity, re.MULTILINE):
        raise SystemExit('Expected a classic ESP32; no image written')
    macs = re.findall(r'^MAC: ([0-9a-fA-F:]{17})\s*$', identity, re.MULTILINE)
    capacity = re.search(r'^Detected flash size: (\d+)MB\s*$', identity, re.MULTILINE)
    if not macs or not capacity or int(capacity[1]) < 4:
        raise SystemExit('Expected a ROM MAC and >=4 MB detected flash; no image written')
    ap = (int(macs[-1].replace(':', ''), 16)+1) & ((1 << 48)-1)
    ssid = f'WirelessDebug-{ap & 0xffffff:06X}'
    run('write_flash', '--flash_mode', 'dio', '--flash_freq', '40m', '--flash_size', '4MB', '0x0', str(a.image.resolve()))
    with serial.Serial(port=None, baudrate=115200, timeout=.2) as console:
        console.dtr = False
        console.rts = False
        console.port = a.port
        console.open()
        console.reset_input_buffer()
        console.rts = True
        time.sleep(.1)
        console.rts = False
        deadline = time.monotonic()+12
        boot = bytearray()
        while time.monotonic() < deadline:
            boot.extend(console.read(console.in_waiting or 1))
        text = boot.decode(errors='replace')
        print('--- USB boot log ---\n'+text, flush=True)
        if f'Access point "{ssid}" started' not in text:
            raise SystemExit('Write verified, but expected AP boot identity not seen; inspect the boot log')
    print(f'PASS: flash verified; AP {ssid}; password 33013401; GDB 192.168.4.1:2345; RTT :19021', flush=True)

if __name__ == '__main__': main()
