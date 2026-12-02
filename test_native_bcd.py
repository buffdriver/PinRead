import unittest
from native_bcd import MAPS, decode_name, decode_score, read_bcd


class NativeBCDTests(unittest.TestCase):
    def test_encodings(self):
        for raw, encoding in [('00123456', 'packed'), ('f1f2f3f4f5f6', 'low'),
                              ('060504030201', 'low-reverse'), ('605040302010', 'high-reverse')]:
            with self.subTest(encoding=encoding):
                self.assertEqual(decode_score(bytes.fromhex(raw), encoding), 123456)
        for raw, encoding in [('ab', 'packed'), ('fa', 'low'), ('a0', 'high-reverse')]:
            with self.assertRaises(ValueError):
                decode_score(bytes.fromhex(raw), encoding)

    def test_names(self):
        self.assertEqual(decode_name(bytes.fromhex('144f1b'), 'bally'), 'D K')
        self.assertEqual(decode_name(bytes.fromhex('1b1114'), 'bally-reverse'), 'DAK')
        self.assertEqual(decode_name(b'\xff'*3, 'bally-reverse'), '')
        self.assertEqual(decode_name(b'ABC       ', 'ascii'), 'ABC')
        with self.assertRaises(ValueError):
            decode_name(b'\xff\x11\xff', 'bally-reverse')

    def test_all_layouts(self):
        for rom, (size, start, width, enc, count, ns, nw, ne) in MAPS.items():
            with self.subTest(rom=rom):
                data = bytearray(size)
                for i in range(count):
                    digits = str(123456 + i).zfill(width * (2 if enc == 'packed' else 1))
                    if enc == 'packed':
                        raw = bytes.fromhex(digits)
                    else:
                        if enc.endswith('-reverse'):
                            digits = digits[::-1]
                        raw = bytes(int(d) << 4 if enc == 'high-reverse' else int(d) for d in digits)
                    data[start+i*width:start+(i+1)*width] = raw
                    if ns is not None:
                        name = b'ABC'.ljust(nw, b' ') if ne == 'ascii' else bytes.fromhex('111213')
                        if ne == 'bally-reverse':
                            name = name[::-1]
                        data[ns+i*nw:ns+(i+1)*nw] = name
                before = bytes(data)
                result = read_bcd(data, rom)
                rows = result['rows'] + result['extra']
                self.assertEqual([r['score'] for r in rows], list(range(123456, 123456+count)))
                self.assertEqual([r['initials'] for r in rows], ['ABC' if ns is not None else '']*count)
                self.assertEqual([r['record_checksum'] for r in rows], ['not established']*count)
                self.assertEqual(bytes(data), before)
                with self.assertRaises(ValueError):
                    read_bcd(data[:-1], rom)

    def test_invalid_digit_rejected(self):
        data = bytearray(2094)
        data[0x618] = 0xa0
        with self.assertRaisesRegex(ValueError, 'Invalid decimal'):
            read_bcd(data, 'blackblt')


if __name__ == '__main__':
    unittest.main()
