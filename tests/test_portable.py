import unittest
from pathlib import Path
from g2lab.portable import process, locate, fwpk, PREFIX, CMD, KEY, evenota

class Portable(unittest.TestCase):
    data = Path(__file__).resolve().parents[1]/'data'

    def test_roundtrip(self):
        for name in ('stock.bin','codec.bin'):
            raw=(self.data/name).read_bytes()
            self.assertEqual(process(raw,process(raw)),raw)

    def test_relocated(self):
        raw=(self.data/'codec.bin').read_bytes()
        c,p=locate(raw); c.version+=123
        fw=c.by_type(2); fw.data=b'\0'*64+fw.data
        moved=c.build();head=process(raw)
        self.assertEqual(process(moved),head)
        out=process(moved,head[:-1]+bytes([head[-1]^1]))
        self.assertEqual([i for i,(a,b) in enumerate(zip(moved,out)) if a!=b and i>=48], [fw.offset+p+64+765])

    def test_unknown(self):
        c,p=locate((self.data/'codec.bin').read_bytes());fw=c.by_type(2);original=fw.data
        for i in (p-CMD,p-1,p+900):
            fw.data=original[:i]+bytes([original[i]^1])+original[i+1:]
            with self.assertRaises(ValueError): process(c.build())
        fw.data=PREFIX+original
        with self.assertRaises(ValueError):process(c.build())

    def test_ota_edit(self):
        ota=(self.data/'stock.bin').read_bytes();head=process(ota)
        out=process(ota,b'\0\0'+head[2:])
        self.assertNotEqual(out,ota)
        for entry in evenota.validate(out):
            if entry.name!=KEY:self.assertEqual(entry.payload(out),entry.payload(ota))
