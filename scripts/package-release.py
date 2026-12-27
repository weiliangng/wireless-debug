"""Package existing ESP32 build bytes; never builds, flashes or publishes."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--version', default='0.1.0')
    a = p.parse_args()
    if a.version != '0.1.0':
        p.error('Update the firmware version and packaging contract before another release')
    build = ROOT/'firmware/blackmagic/.pio/build/blackmagic-esp32'
    description = json.loads((build/'project_description.json').read_text())
    if description['project_version'] != a.version:
        raise SystemExit('Rebuild with the release PROJECT_VER before packaging')
    output = ROOT/'dist'/('v'+a.version)
    output.mkdir(parents=True, exist_ok=True)
    prefix = 'wireless-debug-esp32-v'+a.version
    esptool = Path.home()/'.platformio/packages/tool-esptoolpy/esptool.py'
    flash = json.loads((build/'flasher_args.json').read_text())
    # PlatformIO keeps IDF's offsets but renames/moves the built artifacts.
    pio_names = {
        'bootloader/bootloader.bin': 'bootloader.bin',
        'partition_table/partition-table.bin': 'partitions.bin',
        description['app_bin']: 'firmware.bin',
    }
    full = output/(prefix+'-full.bin')
    command = [sys.executable, str(esptool), '--chip', 'esp32', 'merge_bin', '-o', str(full),
               '--flash_mode', 'dio', '--flash_freq', '40m', '--flash_size', '4MB']
    for offset, name in sorted(flash['flash_files'].items(), key=lambda x:int(x[0], 0)):
        source = build/name
        if not source.exists(): source = build/pio_names[name]
        command += [offset, str(source)]
    subprocess.run(command, check=True)
    files = {
        prefix+'-app.bin': build/'firmware.bin',
        prefix+'-probe.elf': build/'firmware.elf',
        'bootloader.bin': build/'bootloader.bin',
        'partition-table.bin': build/'partitions.bin',
        'GPL-3.0.txt': ROOT/'vendor/esp32_blackmagic/COPYING',
        'SEGGER-RTT-LICENSE.md': ROOT/'vendor/segger-rtt/LICENSE.md',
        'ESP-IDF-LICENSE.txt': Path.home()/'.platformio/packages/framework-espidf/LICENSE',
        'THIRD_PARTY.md': ROOT/'THIRD_PARTY.md',
        'flash-esp32.py': ROOT/'scripts/flash-esp32.py',
    }
    for name, source in files.items(): shutil.copyfile(source, output/name)
    (output/'README.txt').write_text(
        f'Wireless Debug {a.version}: classic ESP32, at least 4 MB flash.\n'
        'Provisioning replaces the bootloader, partitions, NVS and application.\n'
        'Install Python, then: py -m pip install esptool==4.11.0\n'
        f'Flash: py flash-esp32.py --port COM5 --image {prefix}-full.bin\n'
        'Replace COM5 with the actual USB port. BOOT+tap EN if auto-download fails.\n'
        'D14=SWDIO, D13=SWCLK, common GND; use 3.3 V target logic.\n'
        'SSID WirelessDebug-<last 3 AP MAC bytes>; password 33013401.\n'
        'GDB 192.168.4.1:2345; raw RTT channel 1 at 192.168.4.1:19021.\n'
        'App-only image belongs at 0x10000 with matching partition layout.\n'
        'Full instructions and corresponding source: https://github.com/weiliangng/wireless-debug\n')
    hashes = {f.name:hashlib.sha256(f.read_bytes()).hexdigest()
              for f in output.iterdir() if f.is_file() and f.name not in ('manifest.json', 'SHA256SUMS', prefix+'-bundle.zip')}
    inputs = sorted(set(
        f for folder in ('firmware/blackmagic', 'scripts', 'vendor')
        for f in (ROOT/folder).rglob('*')
        if f.is_file() and '.pio' not in f.parts and '__pycache__' not in f.parts
        and not f.name.startswith('sdkconfig.')))
    # sdkconfig.defaults is the reproducible configuration; local generated
    # sdkconfig and sdkconfig.old are deliberately excluded.
    inputs = [f for f in inputs if f.name not in ('sdkconfig', 'sdkconfig.old')]
    inputs.append(ROOT/'firmware/blackmagic/sdkconfig.defaults')
    source_hashes = {f.relative_to(ROOT).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for f in inputs}
    manifest = dict(version=a.version, chip='esp32', flash_size='4MB', flash_mode='dio', flash_freq='40m',
        full_image_offset='0x0', app_image_offset='0x10000',
        ssid='WirelessDebug-<last three AP MAC bytes, uppercase hex>', password='33013401',
        swdio_gpio=14, swclk_gpio=13, gdb='192.168.4.1:2345', rtt='192.168.4.1:19021',
        build_tools=json.loads((ROOT/'build-tools.lock.json').read_text()),
        source_files=source_hashes, files=hashes)
    (output/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    hashes['manifest.json'] = hashlib.sha256((output/'manifest.json').read_bytes()).hexdigest()
    (output/'SHA256SUMS').write_text(''.join(f'{value}  {name}\n' for name,value in sorted(hashes.items())))
    archive = output/(prefix+'-bundle.zip')
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
        for name in sorted((*hashes, 'SHA256SUMS')): z.write(output/name, name)
    print('Packaged', output)

if __name__ == '__main__': main()
