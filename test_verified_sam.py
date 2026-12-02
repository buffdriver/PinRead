import unittest
import verified_sam as v


def fixture(start, width, count):
    data = bytearray(b'\xff'*0x20000)
    stride = 28+width
    for i in range(count):
        payload = b'XYZ\0'.ljust(24, b'\xff') + (123456+i).to_bytes(width, 'little')
        data[start+i*stride:start+(i+1)*stride] = payload + (65535-sum(payload)).to_bytes(2, 'little') + b'\xff\xff'
    return data


class VerifiedSAMTests(unittest.TestCase):
    def test_both_spider_layouts(self):
        for start in (0x2b70, 0x2b80):
            data = fixture(start, 4, 12)
            before = bytes(data)
            result = v.read_card(data, 'smanve_100')
            self.assertEqual(result['rows'][0]['offset'], start)
            self.assertEqual(len(result['modes']), 7)
            self.assertEqual(result['modes'][1]['score'], data[start+6*32+26])
            self.assertEqual(bytes(data), before)

    def test_spider_rejects_missing_rank(self):
        data = fixture(0x2b80, 4, 12)
        data[0x2b80+24] ^= 1
        with self.assertRaisesRegex(ValueError, 'no unique'):
            v.read_card(data, 'smanve_100')

    def test_modes_and_corruption(self):
        for rom, start, width, count in [('mtl_170h', 0x36d8, 4, 10), ('potc_600as', 0x2948, 4, 5), ('twd_160h', 0x3714, 8, 14)]:
            data = fixture(start, width, 5+count)
            result = v.read_card(data, rom)
            self.assertEqual(len(result['modes']), count)
            self.assertEqual(len(result['rows']), 5)
            if rom == 'potc_600as':
                self.assertIsNone(result['modes'][-1]['score'])
                self.assertEqual(result['modes'][-1]['raw_value'], 123465)
            data[start+5*(28+width)+24] ^= 1
            result = v.read_card(data, rom)
            self.assertEqual(len(result['modes']), count-1)
            self.assertTrue(result['warnings'])

    def test_transformers_two_tables(self):
        result = v.read_card(fixture(0x2dc8, 4, 12), 'tf_180')
        self.assertEqual(len(result['extra']), 10)
        self.assertEqual(result['extra'][5]['label'], 'Decepticon Grand Champion')
        self.assertEqual(result['modes'][1]['raw_value'], 123467)

    def test_size(self):
        with self.assertRaisesRegex(ValueError, 'size'):
            v.read_card(bytes(32), 'mtl_170h')

    def test_metallica_display_order_and_group(self):
        modes = v.read_card(fixture(0x36d8, 4, 15), 'mtl_170h')['modes']
        self.assertEqual([m['label'] for m in modes], [v.METALLICA[i] for i in (0, 6, 5, 7, 9, 4, 3, 1, 2, 8)])
        self.assertTrue(all(m['group'] == 'Crank It Up Highest Scores' for m in modes[5:]))
        self.assertEqual(modes[5]['display_label'], 'For Whom The Bell Tolls')
