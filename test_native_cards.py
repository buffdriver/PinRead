import unittest
from native_cards import BANKS, ROLES, read_card, render_card


class ScoreCardTests(unittest.TestCase):
    def pm_data(self):
        data = bytearray(65582)
        def put(offset, value):
            for base in BANKS:
                data[base+offset:base+offset+2*len(value):2] = value
        for i in range(5):
            put(240+8*i, (12345+i).to_bytes(4, 'big'))
            put(280+8*i, b'XYZ')
            put(320+8*i, (54321+i).to_bytes(4, 'big'))
            put(360+8*i, b'ABC')
            put(400+8*i, b'QRS')
        return data

    def test_pm_all_categories(self):
        data = self.pm_data()
        before = bytes(data)
        result = read_card(data, 'pmv112')
        self.assertEqual([r['score'] for r in result['rows']], [123450+i*10 for i in range(5)])
        self.assertEqual([r['score'] for r in result['buyin']], [543210+i*10 for i in range(5)])
        self.assertEqual([(r['initials'], r['score']) for r in result['extra']], [('QRS', None)]*5)
        output = render_card(result)
        self.assertIn('POWER MAGICIANS\n1) XYZ     123,460', output)
        self.assertIn('BUY-IN MAGICIANS\n1) ABC     543,210', output)
        self.assertTrue(output.endswith('MEMBERS OF THE CABAL\n'+'\n'.join(['QRS']*5)))
        self.assertEqual(bytes(data), before)

    def test_pm_rejects_conflicting_and_bad_banks(self):
        data = self.pm_data()
        data[BANKS[1]+246] ^= 1
        with self.assertRaisesRegex(ValueError, 'banks disagree'):
            read_card(data, 'pmv112')
        data = self.pm_data()
        data[241] = 1
        with self.assertRaisesRegex(ValueError, 'interleaved'):
            read_card(data, 'pmv112')

    def test_named_layouts(self):
        scores = [10, 90, 0, 40, 70]
        for rom, width, name in [('punchy', 6, b'ABCDEF'), ('wrldtou2', 3, b'A B')]:
            with self.subTest(rom=rom):
                data = bytearray(8238)
                for i, score in enumerate(scores):
                    data[0x1e05+5*i:0x1e0a+5*i] = bytes.fromhex(f'{score:010d}')
                    data[0x1f00+width*i:0x1f00+width*(i+1)] = name
                result = read_card(data, rom)
                rows = result['rows'] + result['extra']
                self.assertEqual([r['score'] for r in rows], scores)
                self.assertEqual([r['initials'] for r in rows], [name.decode()]*5)
                output = render_card(result)
                if rom == 'punchy':
                    self.assertIn('MY BEST FRIEND\nABCDEF     10\n\nMY OTHER FRIENDS\nABCDEF     90', output)
                else:
                    self.assertEqual([r['label'] for r in rows], list(ROLES))
                    self.assertIn('LEAD GUITAR\nA B     10\nLEAD SINGER\nA B     90', output)
                data[0x1e05] = 0xfa
                with self.assertRaisesRegex(ValueError, 'decimal'):
                    read_card(data, rom)

    def test_wrong_length_and_name(self):
        with self.assertRaises(ValueError):
            read_card(bytes(8192), 'punchy')
        with self.assertRaisesRegex(ValueError, 'name'):
            read_card(bytes(8238), 'wrldtou2')


if __name__ == '__main__':
    unittest.main()
