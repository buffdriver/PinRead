"""Synthetic versioned SPIKE-1 saves; no private samples."""
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

import pinread as p


def fix_file_checksum(blob):
    blob[-4:] = ((~sum(blob[:-4])) & 0xffffffff).to_bytes(4, 'little')
    return blob


def blob(top=1000, combos=2, name='ABC', empty=False):
    data = bytearray(12044)
    if not empty:
        for slot, offset in enumerate((0xd24, 0xd04, 0xce4, 0xcc4, 0xca4, 0xc84), 1):
            value = top-slot+1 if slot < 6 else combos
            row = name.encode('ascii').ljust(24, b'\0') + value.to_bytes(4, 'little')
            data[offset:offset+30] = row + ((~sum(row)) & 0xffff).to_bytes(2, 'little')
    return fix_file_checksum(data)


def container(*entries):
    fs = bytearray(b'S1NV\x01')
    for revision, data in entries:
        path = f'/data/wwe-g1-1.35.0.r.{revision}'.encode('ascii')
        fs += struct.pack('<BH', 1, len(path)) + path + struct.pack('<I', len(data)) + data
    return b'S1ST\x01' + struct.pack('<I', len(fs)) + fs


class WrestleManiaTests(unittest.TestCase):
    def test_numeric_revision_order_and_explicit_copy(self):
        data = container(('10', blob(500, 3, 'XYZ')), ('2', blob(1000, 15)))
        result = p.read_spike(data, rom='wwe_135')
        self.assertEqual(10, result['generation'])
        self.assertEqual(list(range(1, 7)), [r['slot'] for r in result['rows']])
        self.assertEqual([500, 499, 498, 497, 496, 3], [r['score'] for r in result['rows']])
        self.assertEqual(['XYZ'] * 6, [r['initials'] for r in result['rows']])
        for copy in ('2', '00000002'):
            self.assertEqual(1000, p.read_spike(data, copy, 'wwe_135')['rows'][0]['score'])
        self.assertEqual('3 COMBOS', result['modes'][0]['formatted'])
        self.assertEqual('Combo Champion', result['modes'][0]['label'])

    def test_checksum_fallback_and_explicit_invalid(self):
        for corrupt in ('file', 'record', 'size', 'name'):
            with self.subTest(corrupt=corrupt):
                bad = blob(2000)
                if corrupt == 'file':
                    bad[1] ^= 1
                elif corrupt == 'record':
                    bad[0xc84] ^= 1
                    fix_file_checksum(bad)
                elif corrupt == 'size':
                    bad = bad[:-4]
                else:
                    bad = blob(2000, name='\x01BC')
                data = container(('2', blob()), ('3', bad))
                r = p.read_spike(data, rom='wwe_135')
                self.assertEqual(2, r['generation'])
                self.assertEqual('invalid', r['copy_history'][-1]['status'])
                self.assertTrue(any('stale' in w for w in r['warnings']))
                with self.assertRaises(p.DecodeError):
                    p.read_spike(data, '3', 'wwe_135')
                with self.assertRaises(p.DecodeError):
                    p.read_spike(container(('3', bad)), rom='wwe_135')

    def test_empty_latest_and_quantities(self):
        r = p.read_spike(container(('2', blob()), ('3', blob(empty=True))), rom='wwe_135')
        self.assertEqual(3, r['generation'])
        self.assertEqual([], r['rows'])
        for value in (0, 1, 2):
            r = p.read_spike(container(('3', blob(combos=value))), rom='wwe_135')
            self.assertEqual(f"{value} {'COMBO' if value == 1 else 'COMBOS'}", r['modes'][0]['formatted'])

    def test_exact_rom_and_ambiguous_revisions(self):
        data = container(('3', blob()))
        for rom in (None, 'wwe_135h', 'other'):
            with self.assertRaises(p.DecodeError):
                p.read_spike(data, rom=rom)
        with self.assertRaises(p.DecodeError):
            p.read_spike(container(('3', blob()), ('03', blob())), rom='wwe_135')
        with self.assertRaises(p.DecodeError):
            p.read_spike(data, 'bad', 'wwe_135')
        with self.assertRaises(p.DecodeError):
            p.read_spike(data[:-1], rom='wwe_135')

    def test_cli_text_json_and_read_only(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'snapshot.nv'
            data = container(('2', blob()), ('3', blob(combos=1)))
            path.write_bytes(data)

            def cli(*args):
                result = subprocess.run([sys.executable, p.__file__, str(path), '--rom', 'wwe_135', *args],
                                        capture_output=True, check=True)
                self.assertEqual(data, path.read_bytes())
                return result.stdout.decode('utf-8').replace('\r\n', '\n')

            self.assertIn('COMBO CHAMPION\nABC     1 COMBO', cli())
            self.assertIn('WRESTLEMANIA SAVE HISTORY', cli('--history'))
            self.assertIn('2 COMBOS', cli('--copy', '2'))
            r = json.loads(cli('--json', '--history'))
            self.assertEqual(5, len(r['rows']))
            self.assertEqual(1, r['modes'][0]['score'])
            self.assertEqual(6, len(json.loads(cli('--json', '--all'))['rows']))


class PrimusTests(unittest.TestCase):
    def test_primus_ranked_layout_and_inventory(self):
        from test_spike_kiss import fixture
        data = fixture('primus', values=(), stride=32, count=6, padding=0xd94-8)
        r = p.read_spike(data, rom='primus_103')
        self.assertEqual([999998, 999997, 999996, 999995, 999994],
                         [row['score'] for row in r['rows']])
        self.assertEqual(5, len(p.visible_rows(r)))
        self.assertFalse(r.get('modes'))
        self.assertTrue({'primus_103', 'wwe_135'} <= p.NATIVE_ROMS)
        self.assertNotIn('wwe_135h', p.NATIVE_ROMS)


if __name__ == '__main__':
    unittest.main()
