import pathlib
import struct
import sys
import unittest
import zlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'host'))
from wireless_debug.robot_stress import RobotStressParser,stm32_crc_words

def packet(size=128,seq=17,phase=2):
    values=[0x31534652,size,123,seq,phase,100,2,1,3,4,5,101,300,80,40,24000,1000,0,0,60]
    raw=struct.pack('<20I',*values)+bytes((seq*17+i*31+phase)&255 for i in range(80,size-4))
    return raw+struct.pack('<I',zlib.crc32(raw))

class StressParserTests(unittest.TestCase):
    def test_fragmentation_and_referee_values(self):
        p=RobotStressParser();data=packet()
        for b in data:p.feed(bytes([b]),1.25)
        self.assertEqual(len(p.frames),1)
        self.assertEqual(p.frames[0]['robot_id'],101)
        self.assertEqual(p.frames[0]['power_limit'],80)
        self.assertEqual(p.frames[0]['seq'],17)
    def test_corruption_and_resync(self):
        raw=bytearray(packet());raw[-8]^=1
        p=RobotStressParser();p.feed(b'noise'+raw+packet(seq=18),1)
        self.assertEqual(p.crc_errors,1)
        self.assertEqual([f['seq'] for f in p.frames],[18])
        self.assertEqual(p.discarded,5)
    def test_oversized_header_bounded(self):
        p=RobotStressParser();p.feed(b'RFS1'+struct.pack('<I',0xffffffff)+bytes(72)+b'x'*100000+packet(),2)
        self.assertEqual(len(p.frames),1)
        self.assertLessEqual(len(p.buffer),3)
    def test_largest_frame(self):
        p=RobotStressParser();p.feed(packet(8192),3)
        self.assertEqual(p.frames[0]['bytes'],8192)
    def test_lean_hardware_crc_and_mixed_fragmentation(self):
        words=[0x314c4652,123,19,3,4,5,101,300,80,40,24000,1000,0,0,60]
        crc=0xffffffff
        # Independent bit-at-a-time reference, same word order as F407 CRC->DR.
        for word in words:
            crc^=word
            for _ in range(32):crc=((crc<<1)^0x04c11db7 if crc&0x80000000 else crc<<1)&0xffffffff
        raw=struct.pack('<15I',*words)
        self.assertEqual(stm32_crc_words(raw),crc)
        good=raw+struct.pack('<I',crc)
        bad=bytearray(good);bad[20]^=1
        stream=bytes(bad)+packet()+good
        p=RobotStressParser()
        for offset in range(0,len(stream),7):p.feed(stream[offset:offset+7],4)
        self.assertEqual(p.crc_errors,1)
        self.assertEqual([f['bytes'] for f in p.frames],[128,64])
        self.assertEqual(p.frames[-1]['robot_id'],101)
        self.assertEqual(p.frames[-1]['seq'],19)
        with self.assertRaises(ValueError):stm32_crc_words(b'partial')

if __name__=='__main__':unittest.main()
