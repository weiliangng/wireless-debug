"""Report retained SEGGER sections from a GNU map, excluding discarded sections."""
import argparse
import json
import re
from pathlib import Path


def union_size(ranges):
    end=total=0
    for start,stop in sorted(ranges):
        total+=max(0,stop-max(start,end));end=max(end,stop)
    return total


def measure(path):
    flash=[];ram=[]
    for line in path.read_text().splitlines():
        if 'SEGGER_RTT.c.obj' not in line:continue
        match=re.search(r'0x([0-9a-fA-F]+)\s+0x([0-9a-fA-F]+)\s',line)
        if not match:continue
        address,size=(int(value,16) for value in match.groups())
        if 0x08000000<=address<0x08100000:flash.append((address,address+size))
        if 0x20000000<=address<0x20020000:ram.append((address,address+size))
    return dict(segger_retained_flash_bytes=union_size(flash),segger_static_ram_bytes=union_size(ram),
                excludes='Target ring, record storage, producer, benchmark counters/task, shared C library and alignment gaps')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('map',type=Path)
    print(json.dumps(measure(parser.parse_args().map),indent=2))
