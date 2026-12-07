"""Synthetic Game of Thrones SPIKE-1 championships and text presentation order."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import pinread as p
from test_spike_kiss import fixture


VALUES = tuple(1234567 * (i + 1) for i in range(12))
LABELS = ['Targaryen Champion', 'Stark Champion', 'Baratheon Champion',
          'Greyjoy Champion', 'Lannister Champion', 'Martell Champion',
          'Tyrell Champion', 'Winter Is Coming Champion', 'Winter Has Come Champion',
          'Hand of the King Champion', 'Iron Throne Champion', 'Midnight Madness Champion']
ORDER = [6, 7, 8, 10, 9, 12, 11, 13, 14, 15, 16, 17]


class GotChampionshipTests(unittest.TestCase):
    def test_both_editions_and_nonmutating_order(self):
        for rom, namespace, padding in [('got_137', 'GOT', 0x14a0 - 8),
                                        ('got_137h', 'GOT_LE', 0x15a8 - 8)]:
            with self.subTest(rom=rom):
                r = p.read_spike(fixture(namespace, VALUES, count=18, padding=padding), rom=rom)
                self.assertEqual([x['slot'] for x in r['modes']], list(range(6, 18)))
                self.assertEqual([x['label'] for x in r['modes']], LABELS)
                self.assertEqual([x['score'] for x in r['modes']], list(VALUES))
                self.assertEqual([x['unit'] for x in r['modes']], ['points'] * 12)
                self.assertTrue(all(x['record_checksum'] == 'valid' for x in r['modes']))
                self.assertEqual([x['slot'] for x in p.spike_text_order(r['rows'], r['source'])],
                                 list(range(1, 6)) + ORDER)
                before = json.dumps(r, sort_keys=True)
                text = p.render(r)
                positions = [text.index(LABELS[slot - 6].upper()) for slot in ORDER]
                self.assertEqual(positions, sorted(positions))
                self.assertEqual(text, p.render(r, True))
                self.assertEqual(before, json.dumps(r, sort_keys=True))

    def test_missing_source_preserves_physical_order(self):
        r = p.read_spike(fixture('GOT', VALUES, count=18), rom='got_137')
        for source in (None, ''):
            with self.subTest(source=source):
                r['source'] = source
                text = p.render(r)
                self.assertLess(text.index('GREYJOY CHAMPION'), text.index('LANNISTER CHAMPION'))
        r.pop('source')
        self.assertLess(p.render(r).index('GREYJOY CHAMPION'), p.render(r).index('LANNISTER CHAMPION'))
        self.assertEqual([x['slot'] for x in r['modes']], list(range(6, 18)))

    def test_exact_rom_namespace_shape_gate(self):
        for rom, namespace, stride, count in [
            ('other', 'GOT', 40, 18), ('got_137', 'GOT_LE', 40, 18),
            ('got_137h', 'GOT', 40, 18), ('got_137', 'GOT', 32, 18),
            ('got_137', 'GOT', 40, 17), ('got_137', 'GOT', 40, 19)]:
            with self.subTest(rom=rom, namespace=namespace, stride=stride, count=count):
                r = p.read_spike(fixture(namespace, VALUES, stride=stride, count=count), rom=rom)
                self.assertFalse(r.get('modes'))
                self.assertIn('UNMAPPED RECORDS', p.render(r, True))

    def test_missing_championship_and_checksum_fallback(self):
        values = list(VALUES)
        values[4] = None
        data = fixture('GOT', values, count=18, bad_latest=True)
        r = p.read_spike(data, rom='got_137')
        self.assertEqual(r['generation'], 0)
        self.assertEqual([x['slot'] for x in p.spike_text_order(r['modes'], r['source'])],
                         [slot for slot in ORDER if slot != 10])
        self.assertEqual(r['copy_history'][1]['status'], 'invalid')
        with self.assertRaises(p.DecodeError):
            p.read_spike(data, '00000001', 'got_137')

    def test_cli_json_text_and_history(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'snapshot.nv'
            data = fixture('GOT_LE', VALUES, count=18)
            path.write_bytes(data)

            def cli(*args):
                result = subprocess.run([sys.executable, p.__file__, str(path),
                                         '--rom', 'got_137h', *args],
                                        capture_output=True, check=True)
                self.assertEqual(path.read_bytes(), data)
                return result.stdout.decode('utf-8')

            rendered, history = cli('--history').split('LKRAM SAVE HISTORY', 1)
            for part, labels in [(rendered, [label.upper() for label in LABELS]),
                                 (history, LABELS)]:
                positions = [part.index(labels[slot - 6]) for slot in ORDER]
                self.assertEqual(positions, sorted(positions))
            for flags in [('--json', '--history'), ('--json', '--history', '--all')]:
                r = json.loads(cli(*flags))
                self.assertEqual([x['slot'] for x in r['modes']], list(range(6, 18)))
                self.assertEqual([x['slot'] for x in r['copy_history'][0]['rows']],
                                 list(range(1, 18)))
                self.assertEqual([x['slot'] for x in r['rows']],
                                 list(range(1, 18 if '--all' in flags else 6)))


if __name__ == '__main__':
    unittest.main()
