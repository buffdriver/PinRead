"""Synthetic Ghostbusters championships; no private NVRAM embedded."""
import unittest

import pinread as p
from test_spike_kiss import fixture


VALUES = (1234567, 2345678, 3456789, 2, 4567890, 5678901, 6789012, 7890123, 8901234)
LABELS = ['Gozer Champion', 'Terror Dog Champion', 'Super Jackpot Champion',
          'Loopin Supers Champion', 'Storage Facility Champion', 'Mass Hysteria Champion',
          'Midnight Madness Champion', 'Are You a God? Champion', 'God Mode Champion']


class GhostbustersChampionshipTests(unittest.TestCase):
    def test_both_editions(self):
        for rom, namespace in [('gbust_117', 'ghostbusters_pro'),
                               ('gbust_117h', 'ghostbusters_le')]:
            with self.subTest(rom=rom):
                r = p.read_spike(fixture(namespace, VALUES, count=15, padding=5416), rom=rom)
                self.assertEqual([x['slot'] for x in r['modes']], list(range(6, 15)))
                self.assertEqual([x['label'] for x in r['modes']], LABELS)
                self.assertEqual([x['score'] for x in r['modes']], list(VALUES))
                self.assertEqual([x['unit'] for x in r['modes']],
                                 ['points'] * 3 + ['loops'] + ['points'] * 5)
                self.assertEqual(len(p.visible_rows(r)), 5)
                self.assertEqual(len(r['copy_history'][0]['rows']), 14)
                self.assertTrue(all(x['record_checksum'] == 'valid' for x in r['modes']))
                self.assertIn('LOOPIN SUPERS CHAMPION\nXYZ     2 LOOPS', p.render(r))
                self.assertIn('MIDNIGHT MADNESS CHAMPION', p.render(r))
                self.assertIn('GOD MODE CHAMPION', p.render(r))
                self.assertEqual(p.render(r), p.render(r, True))

    def test_exact_rom_namespace_and_shape(self):
        for rom, namespace, stride, count in [
            ('other', 'ghostbusters_le', 40, 15),
            ('gbust_117', 'ghostbusters_le', 40, 15),
            ('gbust_117h', 'ghostbusters_pro', 40, 15),
            ('gbust_117h', 'ghostbusters_le', 32, 15),
            ('gbust_117h', 'ghostbusters_le', 40, 14),
            ('gbust_117h', 'ghostbusters_le', 40, 16),
            ('kiss15_141h', 'ghostbusters_le', 40, 15)]:
            with self.subTest(rom=rom, namespace=namespace, stride=stride, count=count):
                r = p.read_spike(fixture(namespace, VALUES, stride=stride, count=count), rom=rom)
                self.assertFalse(r.get('modes'))
                self.assertIn('UNMAPPED RECORDS', p.render(r, True))

    def test_quantity_and_missing_championship(self):
        for loops, formatted in [(0, '0 LOOPS'), (1, '1 LOOP'), (12, '12 LOOPS')]:
            values = list(VALUES)
            values[3] = loops
            values[6] = None
            r = p.read_spike(fixture('ghostbusters_le', values, count=15), rom='gbust_117h')
            self.assertEqual(r['modes'][3]['formatted'], formatted)
            self.assertNotIn(12, [x['slot'] for x in r['modes']])

    def test_checksum_fallback(self):
        data = fixture('ghostbusters_le', VALUES, count=15, bad_latest=True)
        r = p.read_spike(data, rom='gbust_117h')
        self.assertEqual(r['generation'], 0)
        self.assertEqual(len(r['modes']), 9)
        self.assertEqual(r['copy_history'][1]['status'], 'invalid')
        with self.assertRaises(p.DecodeError):
            p.read_spike(data, '00000001', 'gbust_117h')


if __name__ == '__main__':
    unittest.main()
