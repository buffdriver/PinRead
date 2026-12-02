"""Exact-ROM legacy score layouts; offsets refer to complete .nv files."""

# size, score offset, width, encoding, count, name offset, width, encoding
MAPS = {
    'atlantis': (2094, 0x425, 4, 'packed', 4, 0x406, 3, 'bally'),
    'trucksp3': (2094, 0x420, 4, 'packed', 4, 0x405, 3, 'bally'),
    'black100': (2094, 0x420, 4, 'packed', 4, 0x405, 3, 'bally'),
    'esclwrld': (2094, 0x420, 4, 'packed', 4, 0x405, 3, 'bally'),
    'seawitfp': (302, 0xca, 4, 'packed', 1, None, 0, None),
    'alpok_b6': (302, 0x48, 7, 'low', 1, None, 0, None),
    'frpwr_b7': (302, 0x48, 7, 'low', 1, None, 0, None),
    'bushidoa': (558, 0x7f, 7, 'low-reverse', 1, None, 0, None),
    'goldcue': (8238, 0x1449, 5, 'packed', 10, 0x149b, 10, 'ascii'),
    'kiko_a10': (8238, 0x1da0, 4, 'packed', 4, 0x1dbc, 3, 'ascii'),
}
for rom in ('eatpm_l1', 'eatpm_p7'):
    MAPS[rom] = (2094, 0x6fb, 4, 'packed', 4, 0x70b, 3, 'ascii')
for rom in ('f14_p3', 'f14_p4'):
    MAPS[rom] = (2094, 0x727, 4, 'packed', 4, 0x737, 3, 'ascii')
for rom in ('blackblt', 'cityslck', 'dungdrag', 'hardbody', 'hvymetal',
            'motrdome', 'prtyanim', 'specforc', 'strngsci'):
    MAPS[rom] = (2094, 0x618, 7, 'high-reverse', 1 if rom == 'motrdome' else 4,
                 0x6c3, 3, 'bally-reverse')


def decode_score(raw, encoding):
    if encoding == 'packed':
        digits = [n for b in raw for n in (b >> 4, b & 15)]
    else:
        digits = [b >> 4 if encoding == 'high-reverse' else b & 15 for b in raw]
        if encoding.endswith('-reverse'):
            digits.reverse()
    if not digits or any(n > 9 for n in digits):
        raise ValueError('Invalid decimal score digit')
    return int(''.join(str(n) for n in digits))


def decode_name(raw, encoding):
    if encoding == 'ascii':
        if any(not 32 <= b < 127 for b in raw):
            raise ValueError('Invalid ASCII name')
        return raw.decode('ascii').strip()
    if encoding == 'bally-reverse':
        if raw == b'\xff' * len(raw):
            return ''
        raw = raw[::-1]
    if any(not (0x11 <= b <= 0x2a or b == 0x4f) for b in raw):
        raise ValueError('Invalid Bally name')
    return ''.join(' ' if b == 0x4f else chr(b + 0x30) for b in raw).strip()


def read_bcd(data, rom):
    size, start, width, enc, count, ns, nw, ne = MAPS[rom]
    if len(data) != size:
        raise ValueError(f'Unsupported {rom} NVRAM size: {len(data)} (expected {size})')
    rows, extra = [], []
    for i in range(count):
        off = start + width * i
        score = decode_score(data[off:off + width], enc)
        name = decode_name(data[ns + nw*i:ns + nw*(i+1)], ne) if ns is not None else ''
        item = dict(initials=name, score=score, formatted=None, timestamp=None,
                    record_checksum='not established', offset=off)
        if count == 1:
            extra.append(dict(item, label='TOP SCORE' if rom == 'bushidoa' else 'HIGHEST SCORE'))
        else:
            rows.append(dict(item, label=f'High Score {i+1}', slot=i+2))
    return dict(backend='native-bcd', status='ok', rows=rows, extra=extra, modes=[], buyin=[],
                warnings=['Native exact-ROM BCD layout; checksums and bank selection not established.'])
