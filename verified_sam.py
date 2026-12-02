"""Exact-ROM SAM score cards corroborated by game display captures.

Addresses/labels cross-checked with Pinball Memory Maps (Tom Collins and
contributors, ODbL 1.0 / DbCL 1.0): github.com/tomlogic/pinball-memory-maps.
No original save data or reference score constants are embedded.
"""
RANKS = ('Grand Champion', 'First Place', 'Second Place', 'Third Place', 'Fourth Place')
SPIDER = ('smanve_100', 'smanve_101', 'smanve_101c')
METALLICA = ('Combo Champion', 'Battery Champion', 'Enter Sandman Champion',
             'Fade To Black Champion', 'For Whom The Bell Tolls Champion',
             'Fuel Champion', 'Lady Justice Champion', 'Seek & Destroy Champion',
             'The End Of The Line Champion', 'Blackened Champion')
PIRATES = ('Pirate King', 'Gauntlet Champion 1', 'Gauntlet Champion 2',
           'Gauntlet Champion 3', 'Davy Jones Champion')
WALKING = ('Walkers Killed Champion', 'Combo Champion', 'Bicycle Girl Champion',
           'Barn Champion', 'CDC Champion', 'Riot Champion', 'Tunnel Champion',
           'Arena Champion', 'Terminus Champion', 'Blood Bath Champion',
           'Crossbow Champion', 'X Champion', 'Horde Champion', 'Last Man Standing Champion')
SPIDER_MODES = ('Combo Champion', 'Best Combo Champion', 'Spider Champion',
                'Spider Sense Champion', 'Battle Royale Champion', 'Super Hero Champion',
                'Best Bonus Champion')
ROMS = set(SPIDER) | {'mtl_170h', 'potc_600as', 'twd_160h', 'tf_180'}


def record(data, off, width, label):
    r = data[off:off + 28 + width]
    c = 24 + width
    if len(r) != 28 + width or r[-2:] != b'\xff\xff' or sum(r[:c]) + int.from_bytes(r[c:c+2], 'little') != 65535:
        raise ValueError(f'{label}: invalid SAM record at {off:#x}')
    name, sep, _ = r[:24].partition(b'\0')
    if not sep or not name or not all(32 <= b <= 126 for b in name):
        raise ValueError(f'{label}: unsupported name at {off:#x}')
    return dict(label=label, initials=name.decode('ascii').strip(),
                score=int.from_bytes(r[24:c], 'little'), offset=off, record_checksum='valid')


def read_card(data, rom):
    if len(data) not in (0x20000, 0x20000 + 46):
        raise ValueError('Unexpected SAM NVRAM size')
    warnings = []
    modes = []
    extra = []
    if rom in SPIDER:
        candidates = []
        for start in (0x2b70, 0x2b80) if rom == 'smanve_100' else (0x2b80,):
            try:
                rows = [dict(record(data, start + 32*i, 4, label), slot=i+1) for i, label in enumerate(RANKS)]
            except ValueError:
                continue
            candidates.append((start, rows))
        if len(candidates) != 1:
            raise ValueError('Spider-Man: no unique checksum-valid ranked layout')
        start, rows = candidates[0]
        width, labels = 4, SPIDER_MODES
    elif rom == 'tf_180':
        # Preserve the two named faction tables, not an invented single ranking.
        start, width, labels = 0x2dc8, 4, ('Combo Champion', 'Best Combo Champion')
        rows = []
        for group, base in (('Autobot', start), ('Decepticon', start+160)):
            for i in range(5):
                label = f'{group} Grand Champion' if i == 0 else f'{group} #{i}'
                extra.append(record(data, base+32*i, width, label))
        start += 160  # Mode offsets are calculated after the second table.
    else:
        start, width, labels = {
            'mtl_170h': (0x36d8, 4, METALLICA),
            'potc_600as': (0x2948, 4, PIRATES),
            'twd_160h': (0x3714, 8, WALKING),
        }[rom]
        rows = [dict(record(data, start+(28+width)*i, width, label), slot=i+1) for i, label in enumerate(RANKS)]
    for i, label in enumerate(labels):
        off = start + (28+width)*(5+i)
        try:
            item = record(data, off, width, label)
        except ValueError as exc:
            warnings.append(f'WARNING: {exc}; omitted.')
            continue
        if label == 'Best Combo Champion':
            item['raw_value'] = item['score']
            item['score'] = data[off+26]
            item['formatted'] = f"{item['score']}-way"
        elif label == 'Combo Champion' and rom != 'twd_160h':
            item['formatted'] = f"{item['score']:,} combos"
        elif label == 'Spider Champion':
            item['formatted'] = f"{item['score']:,} spiders"
        elif label == 'Walkers Killed Champion':
            item['formatted'] = f"{item['score']:,} walkers"
        elif rom == 'potc_600as':
            if i == 4:
                item['raw_value'] = item['score']
                item['score'] = None  # Display is names-only; stored counter meaning unverified.
            else:
                item['formatted'] = f"{item['score']:,} points"
        modes.append(item)
    if rom == 'mtl_170h':
        # Display order differs from memory order; preserve both via offsets.
        by_label = {item['label']: item for item in modes}
        order = (0, 6, 5, 7, 9, 4, 3, 1, 2, 8)
        modes = [by_label[METALLICA[i]] for i in order if METALLICA[i] in by_label]
        for item in modes:
            if item['label'] in (METALLICA[i] for i in (4, 3, 1, 2, 8)):
                item['group'] = 'Crank It Up Highest Scores'
                item['display_label'] = item['label'].removesuffix(' Champion')
    return dict(backend='sam-verified-card', status='ok', rows=rows, modes=modes,
                extra=extra, warnings=warnings, record_size=28+width)
