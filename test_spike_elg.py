"""Synthetic ELG regression tests; no private NVRAM or factory score data."""
import struct
import unittest

import spike_decoder as s


def bridge():
    blob = bytearray(b'\xff' * 64)
    for i, (name, value) in enumerate(((b'XYZ', 9876543), (b'A B', 345678),
                                       (b'QRS', 12345), (b'JKL', 123), (b'MNO', 0))):
        struct.pack_into('<3sI', blob, 11+i*7, name, value)
    return bytes(blob)


def fixture(entries=None, fs=b'S1NV\x01'):
    if entries is None:
        entries = [(0x50, b'\xff'*65536), (0x51, b'\xff'*65536), (0x8000, bridge())]
    payload = b''.join(struct.pack('<HI', device, len(blob))+blob for device, blob in entries)
    return b'S1ST\x01'+struct.pack('<I', len(fs))+fs+struct.pack('<I', len(payload))+payload


class ElgTests(unittest.TestCase):
    def test_display_mapping(self):
        data = fixture()
        r = s.read_spike(data, rom='tfcp_1018')
        self.assertEqual([9876543, 345678, 12345, 123, 0], [x['score'] for x in r['rows']])
        self.assertEqual(['XYZ', 'A B', 'QRS', 'JKL', 'MNO'], [x['initials'] for x in r['rows']])
        self.assertEqual(list(range(1, 6)), [x['slot'] for x in r['rows']])
        self.assertEqual([0x2002f+i*7 for i in range(5)], [x['offset'] for x in r['rows']])
        self.assertTrue(all(x['record_checksum']=='unverified' for x in r['rows']))
        self.assertEqual('elg-bridge-eeprom', r['save_layout'])
        self.assertTrue(any(w.startswith('WARNING:') for w in r['warnings']))
        self.assertNotIn('generation', r)
        self.assertIn('tfcp_1018', s.SPIKE_ROMS)
        self.assertNotIn('avscp_103', s.SPIKE_ROMS)

    def test_device_order_and_size_not_absolute_file_offset(self):
        data = fixture([(0x8000, bridge()), (0x50, b'\xff'*16)])
        r = s.read_spike(data, rom='tfcp_1018')
        self.assertEqual(35, r['rows'][0]['offset'])
        self.assertEqual(9876543, r['rows'][0]['score'])

    def test_exact_rom_and_copy_selection(self):
        for rom in (None, 'avscp_103', 'other'):
            with self.subTest(rom=rom), self.assertRaises(s.DecodeError):
                s.read_spike(fixture(), rom=rom)
        with self.assertRaises(s.DecodeError):
            s.read_spike(fixture(), copy='0', rom='tfcp_1018')

    def test_malformed_device_sections(self):
        for data in (fixture()[:-1], fixture()+b'\0', fixture([]),
                     fixture([(0x8000, bridge()[:-1])]),
                     fixture([(0x8000, bridge()), (0x8000, bridge())]),
                     fixture([(0x8000, b'\xff'*64)]),
                     fixture([(0x8000, b'\0'*64)]),
                     fixture([(0x50, bridge())])):
            with self.subTest(length=len(data)), self.assertRaises(s.DecodeError):
                s.read_spike(data, rom='tfcp_1018')

    def test_conflicting_file_layout(self):
        name = b'/data/test'
        fs = b'S1NV\x01'+struct.pack('<BH',1,len(name))+name+struct.pack('<I',1)+b'x'
        with self.assertRaises(s.DecodeError):
            s.read_spike(fixture(fs=fs), rom='tfcp_1018')


class ElgIntegrationTests(unittest.TestCase):
    def test_pinread_cli_and_shared_api(self):
        import json
        from pathlib import Path
        import subprocess
        import sys
        import tempfile
        import pinread as p

        self.assertIs(p.read_spike, s.read_spike)
        self.assertIs(p.DecodeError, s.DecodeError)
        self.assertIs(p.spike_text_order, s.spike_text_order)
        self.assertIn('tfcp_1018', p.NATIVE_ROMS)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'tfcp_1018.nv'
            data = fixture()
            path.write_bytes(data)
            def cli(*args):
                return subprocess.run([sys.executable, p.__file__, str(path), *args],
                                      capture_output=True)
            result = cli()
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertIn(b'GRAND CHAMPION\nXYZ     9,876,543', result.stdout.replace(b'\r\n', b'\n'))
            self.assertIn(b'WARNING:', result.stderr)
            result = cli('--json', '--history')
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual(5, len(json.loads(result.stdout)['rows']))
            self.assertNotEqual(0, cli('--copy', '1').returncode)
            self.assertEqual(data, path.read_bytes())


if __name__ == '__main__':
    unittest.main()
