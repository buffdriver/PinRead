"""Exact-ROM score cards for three verified legacy layouts."""

ROMS = frozenset(('pmv112', 'punchy', 'wrldtou2'))
ROLES = ('Lead Guitar', 'Lead Singer', 'Drummer', 'Bass', 'Keyboard')
BANKS = (0, 2642, 5284)


def ascii_name(raw):
    if any(not 32 <= b < 127 for b in raw):
        raise ValueError('Invalid score-card name')
    return raw.decode('ascii').strip()


def item(label, name, score, offset, **fields):
    return dict(label=label, initials=name, score=score, formatted=None,
                timestamp=None, offset=offset, record_checksum='not established', **fields)


def pm_bank(data, base):
    def field(offset, length):
        raw = data[base+offset:base+offset+length*2]
        if len(raw) != length*2 or any(raw[1::2]):
            raise ValueError('Invalid Capcom interleaved field')
        return raw[::2]
    def name(offset):
        return ascii_name(field(offset, 3))
    def score(offset):
        return int.from_bytes(field(offset, 4), 'big') * 10
    main = [(name(280+8*i), score(240+8*i)) for i in range(5)]
    buyin = [(name(360+8*i), score(320+8*i)) for i in range(5)]
    cabal = [name(400+8*i) for i in range(5)]
    return main, buyin, cabal


def read_card(data, rom):
    size = 65582 if rom == 'pmv112' else 8238
    if rom not in ROMS or len(data) != size:
        raise ValueError(f'Unsupported {rom} score-card layout or file size: {len(data)}')
    result = dict(backend='native-scorecard', status='ok', rows=[], modes=[], extra=[], buyin=[],
                  scorecard=rom, warnings=['Native score-card layout; checksums not established.'])
    if rom == 'pmv112':
        banks = [pm_bank(data, base) for base in BANKS]
        if not all(bank == banks[0] for bank in banks[1:]):
            raise ValueError('Pinball Magic score banks disagree; authoritative bank unknown')
        main, buyin, cabal = banks[0]
        result['bank_offsets'] = list(BANKS)
        result['rows'] = [item('Grand Champion' if i == 0 else f'Power Magician {i}',
                               n, s, 240+8*i, slot=i+1) for i, (n, s) in enumerate(main)]
        result['buyin'] = [item(f'Buy-in Magician {i+1}', n, s, 320+8*i)
                           for i, (n, s) in enumerate(buyin)]
        result['extra'] = [item('Members of the Cabal', n, None, 400+8*i, position=i+1)
                           for i, n in enumerate(cabal)]
    else:
        width = 6 if rom == 'punchy' else 3
        for i in range(5):
            offset = 0x1e05+5*i
            raw = data[offset:offset+5].hex()
            if not raw.isdigit():
                raise ValueError('Invalid packed decimal score')
            name = ascii_name(data[0x1f00+width*i:0x1f00+width*(i+1)])
            label = ('My Best Friend' if i == 0 else 'My Other Friends') if rom == 'punchy' else ROLES[i]
            record = item(label, name, int(raw), offset, position=i+1)
            if rom == 'punchy':
                result['rows'].append(dict(record, slot=i+1))
            else:
                result['extra'].append(record)
    return result


def render_card(result):
    def line(row):
        return f"{row['initials']}     {row['score']:,}" if row['initials'] else f"{row['score']:,}"
    def numbered(rows):
        return '\n'.join(f'{i}) {line(row)}' for i, row in enumerate(rows, 1))
    rom = result['scorecard']
    rows = result['rows']
    if rom == 'pmv112':
        return '\n\n'.join(('GRAND CHAMPION\n'+line(rows[0]),
                            'POWER MAGICIANS\n'+numbered(rows[1:]),
                            'BUY-IN MAGICIANS\n'+numbered(result['buyin']),
                            'MEMBERS OF THE CABAL\n'+'\n'.join(x['initials'] for x in result['extra'])))
    if rom == 'punchy':
        return 'MY BEST FRIEND\n'+line(rows[0])+'\n\nMY OTHER FRIENDS\n'+'\n'.join(map(line, rows[1:]))
    return '\n'.join(row['label'].upper()+'\n'+line(row) for row in result['extra'])
