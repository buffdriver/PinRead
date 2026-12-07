"""Synthetic KISS championships; no private NVRAM or factory scores embedded."""
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

import pinread as p


def fixture(namespace, values=(2, 1234567, 2345678, 3456789), stride=40,
            count=10, padding=0, bad_latest=False):
    def blob(vals, corrupt=False):
        records = bytearray(stride * count)
        for slot in range(1, min(count, 6 + len(vals))):
            if slot >= 6 and vals[slot - 6] is None:
                continue
            score = 999999 - slot if slot <= 5 else vals[slot - 6]
            width = 8 if stride == 40 else 4
            start = slot * stride
            payload = b'XYZ'.ljust(24, b'\0') + score.to_bytes(width, 'little')
            records[start:start + len(payload)] = payload
            check = (65535 - sum(payload)) ^ int(corrupt and slot == 6)
            records[start + len(payload):start + len(payload) + 2] = check.to_bytes(2, 'little')
        block = (b'NMEM' + struct.pack('<I', 12 + len(records))
                 + bytes.fromhex('dd2004ee') + struct.pack('<II', stride, count) + records)
        content = bytes(padding) + block
        return b'NFI2' + struct.pack('<I', len(content)) + content

    fs = bytearray(b'S1NV\x01')
    copies = [blob(values)] + ([blob(values, True)] if bad_latest else [])
    for i, data in enumerate(copies):
        name = f'/data/nv/{namespace}/LKRAM/{i:08d}'.encode()
        for path, value in ((name, data), (name + b'.crc32', struct.pack('<I', zlib.crc32(data)))):
            fs += struct.pack('<BH', 1, len(path)) + path + struct.pack('<I', len(value)) + value
    return b'S1ST\x01' + struct.pack('<I', len(fs)) + fs


class KissChampionshipTests(unittest.TestCase):
    def test_both_layouts(self):
        for rom, namespace, padding in [('kiss15_141', 'KISS', 5368),
                                        ('kiss15_141h', 'KISS_LE', 5440)]:
            with self.subTest(rom=rom):
                r = p.read_spike(fixture(namespace, padding=padding), rom=rom)
                self.assertEqual([x['label'] for x in r['modes']],
                                 ['City Combo Champion', "Heaven's on Fire Champion",
                                  'KISS Army Champion', 'Rock City Champion'])
                self.assertEqual([x['score'] for x in r['modes']], [2, 1234567, 2345678, 3456789])
                self.assertEqual([x['unit'] for x in r['modes']], ['combos', 'points', 'points', 'points'])
                self.assertTrue(all(x['record_checksum'] == 'valid' for x in r['modes']))
                self.assertEqual(len(p.visible_rows(r)), 5)
                text = p.render(r)
                self.assertIn('CITY COMBO CHAMPION\nXYZ     2 COMBOS', text)
                self.assertIn("HEAVEN'S ON FIRE CHAMPION\nXYZ     1,234,567", text)
                self.assertEqual(text, p.render(r, True))
                self.assertNotIn('5) XYZ', text)

    def test_exact_rom_namespace_and_shape_gate(self):
        for rom, namespace, stride, count in [
            ('other', 'KISS_LE', 40, 10), ('kiss15_141', 'KISS_LE', 40, 10),
            ('kiss15_141h', 'KISS', 40, 10), ('kiss15_141h', 'KISS_LE', 32, 10),
            ('kiss15_141h', 'KISS_LE', 40, 11)]:
            with self.subTest(rom=rom, namespace=namespace, stride=stride, count=count):
                r = p.read_spike(fixture(namespace, stride=stride, count=count), rom=rom)
                self.assertFalse(r.get('modes'))
                self.assertNotIn('CITY COMBO CHAMPION', p.render(r))
                self.assertIn('UNMAPPED RECORDS', p.render(r, True))

    def test_zero_singular_plural_and_empty(self):
        for value, formatted in [(0, '0 COMBOS'), (1, '1 COMBO'), (7, '7 COMBOS')]:
            r = p.read_spike(fixture('KISS_LE', values=(value, None, 20, 30)), rom='kiss15_141h')
            self.assertEqual(r['modes'][0]['formatted'], formatted)
            self.assertEqual([x['slot'] for x in r['modes']], [6, 8, 9])
            self.assertNotIn("HEAVEN'S ON FIRE", p.render(r))

    def test_checksum_fallback_and_explicit_copy(self):
        data = fixture('KISS_LE', bad_latest=True)
        r = p.read_spike(data, rom='kiss15_141h')
        self.assertEqual(r['generation'], 0)
        self.assertEqual(r['copy_history'][1]['status'], 'invalid')
        self.assertTrue(any('newer generation invalid' in w for w in r['warnings']))
        self.assertEqual(p.read_spike(data, '00000000', 'kiss15_141h')['modes'][0]['score'], 2)
        with self.assertRaises(p.DecodeError):
            p.read_spike(data, '00000001', 'kiss15_141h')

    def test_cli_text_json_history_and_renamed_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'played.nv'
            data = fixture('KISS_LE')
            path.write_bytes(data)
            def cli(*args):
                result = subprocess.run([sys.executable, p.__file__, str(path),
                                         '--rom', 'kiss15_141h', *args], capture_output=True, check=True)
                self.assertEqual(path.read_bytes(), data)
                return result.stdout.decode('utf-8')
            self.assertIn('CITY COMBO CHAMPION', cli())
            r = json.loads(cli('--json', '--history'))
            self.assertEqual(len(r['rows']), 5)
            self.assertEqual(len(r['modes']), 4)
            self.assertEqual(len(r['copy_history'][0]['rows']), 9)
            self.assertEqual(len(json.loads(cli('--json', '--all'))['rows']), 9)
            self.assertIn('City Combo Champion: XYZ     2 COMBOS', cli('--history'))
            self.assertNotIn('UNMAPPED RECORDS', cli('--all'))


if __name__ == '__main__':
    unittest.main()
