"""Binary bench framing for robot_firmware. CRC32 is an integrity checksum."""
import struct
import zlib

MAGIC=b'RFS1'
HEADER=struct.Struct('<20I')
LEAN_MAGIC=b'RFL1'

def _crc_table_entry(value):
    value<<=24
    for _ in range(8):value=((value<<1)^0x04c11db7 if value&0x80000000 else value<<1)&0xffffffff
    return value

_STM32_TABLE=tuple(_crc_table_entry(i) for i in range(256))

def stm32_crc_words(data):
    """F407 default CRC, 32-bit little-endian memory words fed MSB first."""
    if len(data)%4:raise ValueError('Hardware CRC requires whole words')
    crc=0xffffffff
    for offset in range(0,len(data),4):
        for byte in reversed(data[offset:offset+4]):
            crc=((crc<<8)&0xffffffff)^_STM32_TABLE[(crc>>24)^byte]
    return crc

class RobotStressParser:
    def __init__(self):
        self.buffer=bytearray();self.frames=[];self.crc_errors=0;self.pattern_errors=0;self.discarded=0
    def feed(self,data,received_s):
        self.buffer.extend(data)
        while True:
            offsets=[at for magic in (MAGIC,LEAN_MAGIC) if (at:=self.buffer.find(magic))>=0]
            offset=min(offsets) if offsets else -1
            if offset<0:
                if len(self.buffer)>3:self.discarded+=len(self.buffer)-3;del self.buffer[:-3]
                return
            if offset:self.discarded+=offset;del self.buffer[:offset]
            if self.buffer.startswith(LEAN_MAGIC):
                if len(self.buffer)<64:return
                packet=bytes(self.buffer[:64]);del self.buffer[:64]
                fields=struct.unpack('<16I',packet)
                if stm32_crc_words(packet[:-4])!=fields[-1]:
                    self.crc_errors+=1;continue
                keys=('robot_rx','power_rx','game_rx','robot_id','hp','power_limit',
                      'buffer_energy','voltage','current','power_bits','remaining_energy','stage_remaining')
                self.frames.append(dict(bytes=64,seq=fields[2],phase=0,run=fields[1],target_ms=None,
                    received_s=received_s,**dict(zip(keys,fields[3:15]))))
                continue
            if len(self.buffer)<HEADER.size:return
            fields=HEADER.unpack_from(self.buffer)
            size,seq,phase=fields[1],fields[3],fields[4]
            if size not in (128,256,512,1024,2048,4096,8192) or phase>6:
                self.discarded+=1;del self.buffer[0];continue
            if len(self.buffer)<size:return
            packet=bytes(self.buffer[:size]);del self.buffer[:size]
            if zlib.crc32(packet[:-4])!=struct.unpack_from('<I',packet,size-4)[0]:
                self.crc_errors+=1;continue
            expected=bytes((seq*17+i*31+phase)&255 for i in range(80,size-4))
            if packet[80:-4]!=expected:self.pattern_errors+=1;continue
            self.frames.append({'bytes':size,'seq':seq,'phase':phase,'run':fields[2],
                'target_ms':fields[5],'accepted_before':fields[6],'rejected_before':fields[7],
                'robot_rx':fields[8],'power_rx':fields[9],'game_rx':fields[10],
                'robot_id':fields[11],'hp':fields[12],'power_limit':fields[13],'buffer_energy':fields[14],
                'voltage':fields[15],'current':fields[16],'power_bits':fields[17],
                'remaining_energy':fields[18],'stage_remaining':fields[19],
                'received_s':received_s})
