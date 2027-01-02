"""Read-only ranked SPIKE-2 decoding for exact, validated ROMs.

Binary profiles and LKRAM/MAP0 validation follow the merged MIT-licensed
Java Maps implementation by PinRead contributors and Syd711:
https://github.com/syd711/java-pinmame-nvmaps/pull/8
The original fourteen profiles follow that reference; six additional profiles
were independently cabinet-validated on December 31, 2026; four more on
January 1, 2027.
The standalone reader does not reset scores or interpret specialist records.
"""
from dataclasses import dataclass
import re
import zlib


class Spike2DecodeError(ValueError):
    pass


@dataclass(frozen=True)
class Layout:
    size: int
    score_offset: int
    score_width: int
    checksum_offset: int


STANDARD = Layout(96, 72, 8, 88)
BEATLES = Layout(88, 80, 4, 84)
NAME_OFFSET = 32
SCORE_CHUNK_ID = bytes.fromhex('dd2004ee')
MAP_ANCHOR = bytes.fromhex('a1ff129855ebf122c9a0c24a09448fee73173db401000000')
MAP_HEADER = 24
RANKS = ('Grand Champion', 'First Place', 'Second Place', 'Third Place', 'Fourth Place')


@dataclass(frozen=True)
class Profile:
    namespace: str
    signature: str
    count: int
    layout: Layout = STANDARD


PROFILES = {
    'swars_131h': Profile('star_wars_le', '5357000001000000', 22),
    'ehoh_113h': Profile('elvira3', '4548000001000000', 37),
    'munsters_128': Profile('munsters_pro', '4d55000001000000', 21),
    'aiq_112h': Profile('avengers_infinity_le', '4149000001000000', 47),
    'bm66_114h': Profile('batman', '4241000001000000', 40),
    'godzilla_117': Profile('godzilla_pro', '5a49000001000000', 64),
    'jpark_116h': Profile('jurassic_park_le', '4a52000001000000', 90),
    'kkong_103h': Profile('king_kong_le', '534b000001000000', 86),
    'mtlr_105h': Profile('metallica_spike', '4d45000001000000', 24),
    'mando_145h': Profile('mando_le', '4d41000001000000', 51),
    'rush_119h': Profile('rush_le', '5253000001000000', 51),
    'beatles_129h': Profile('beatles', '4242000001000000', 29, BEATLES),
    'gotg_115': Profile('guardians', '4752000001000000', 10),
    'iron_118h': Profile('iron_maiden_le', '4d44000001000000', 36),
    'aero_116': Profile('aerosmith', '4152000001000000', 9),
    'bksor_119h': Profile('sword_of_rage_le', '534f000001000000', 25),
    'dnd_111h': Profile('dungeons_and_dragons_le', '444e000001000000', 42),
    'jb007_106h': Profile('james_bond_le', '424e000001000000', 20),
    'jaws_102h': Profile('jaws_le', '4a57000001000000', 94),
    'jw_102': Profile('john_wick_pro', '5743000001000000', 26),
    'ff_106': Profile('foo_fighters_pro', '464f000001000000', 80),
    'stle_113h': Profile('stranger_things_le', '5354000001000000', 17),
    'uxm_098': Profile('uncanny_xmen_pro', '584d000000000000', 20),
    'venom_107': Profile('venom_pro', '5645000001000000', 48),
}

SPIKE2_ROMS = frozenset(PROFILES)
NAMESPACES = frozenset(profile.namespace for profile in PROFILES.values())


def require(condition, message):
    if not condition:
        raise Spike2DecodeError(message)


def uint(data, offset, width=4):
    require(offset >= 0 and offset + width <= len(data), 'Truncated SPIKE-2 data')
    return int.from_bytes(data[offset:offset + width], 'little')


def checked_slice(data, offset, length):
    require(offset >= 0 and length >= 0 and offset + length <= len(data),
            'Truncated SPIKE-2 record or header')
    return data[offset:offset + length]


def has_known_namespace(files):
    """Prevent a renamed known SPIKE-2 file from reaching the SPIKE-1 parser."""
    for path in files:
        match = re.fullmatch(r'/data/nv/([^/]+)/LKRAM/[0-9]{8}', path)
        if match and match.group(1) in NAMESPACES:
            return True
    return False


def generations(files, profile, area):
    pattern = re.compile(r'/data/nv/([^/]+)/' + re.escape(area) + r'/([0-9]{8})')
    matches = [(int(m.group(2)), path, m.group(1)) for path in files
               for m in [pattern.fullmatch(path)] if m is not None]
    require(matches and all(namespace == profile.namespace for _, _, namespace in matches),
            f'Unexpected SPIKE-2 {area} namespace or no generations')
    return [(number, path) for number, path, _ in sorted(matches)]


def verified(files, path):
    offset, blob = files[path]
    crc = files.get(path + '.crc32', (0, b''))[1]
    require(len(crc) == 4 and uint(crc, 0) == zlib.crc32(blob), 'Embedded CRC32 mismatch')
    return offset, blob


def check_record(record, layout, slot):
    if any(record):
        checksum = (sum(record[:layout.checksum_offset]) +
                    uint(record, layout.checksum_offset, 2)) & 0xffff
        require(checksum == 0xffff, f'SPIKE-2 score checksum mismatch at slot {slot}')


def lkram_block(profile, blob):
    layout = profile.layout
    require(len(blob) >= 64 and blob[:4] == b'NFI2' and uint(blob, 4) + 8 == len(blob),
            'Invalid SPIKE-2 NFI2 header/length')
    require(blob[44:48] == b'NSEC' and uint(blob, 48) + 52 == len(blob),
            'Unexpected SPIKE-2 NFI2/NSEC envelope')
    require(uint(blob, 56) == zlib.crc32(blob[64:]), 'SPIKE-2 NSEC CRC32 mismatch')
    require(blob[8:16] == bytes.fromhex(profile.signature), 'Unexpected SPIKE-2 NFI2 signature')
    offsets = [m.start() for m in re.finditer(b'NMEM', blob)
               if blob[m.start() + 8:m.start() + 12] == SCORE_CHUNK_ID]
    require(len(offsets) == 1, 'Expected one SPIKE-2 score block')
    pos = offsets[0]
    length = uint(blob, pos + 4)
    require(length == 12 + layout.size * profile.count
            and uint(blob, pos + 12) == layout.size and uint(blob, pos + 16) == profile.count,
            'Unexpected SPIKE-2 score record dimensions')
    start = pos + 20
    body = checked_slice(blob, start, layout.size * profile.count)
    records = [body[i:i + layout.size] for i in range(0, len(body), layout.size)]
    require(not any(records[0]), 'SPIKE-2 reserved slot 0 is not empty')
    for slot, record in enumerate(records):
        check_record(record, layout, slot)
    return start, records


def ranked_rows(profile, records, offset):
    layout = profile.layout
    rows = []
    for slot in range(1, 6):
        record = records[slot]
        if not any(record):
            continue
        name = record[NAME_OFFSET:layout.score_offset].split(b'\0', 1)[0]
        require(all(32 <= char <= 126 for char in name),
                f'Unsupported SPIKE-2 initials at slot {slot}')
        score = uint(record, layout.score_offset, layout.score_width)
        require(score <= 0x7fffffffffffffff, f'Ranked score exceeds signed long at slot {slot}')
        rows.append(dict(slot=slot, label=RANKS[slot - 1],
                         initials=name.decode('ascii').strip(' '), score=score,
                         offset=offset + slot * layout.size, record_checksum='valid'))
    return rows


def mirror_records(profile, blob):
    """Read the independently checksummed MAP0 mirror; never source scores here."""
    layout = profile.layout
    require(blob[:4] == b'MAP0', 'Unexpected SPIKE-2 NVM mirror header')
    offsets = [m.start() for m in re.finditer(re.escape(MAP_ANCHOR), blob)]
    require(len(offsets) == 1, 'Expected one SPIKE-2 NVM mirror anchor')
    stride = MAP_HEADER + layout.size
    records = [bytes(layout.size)]
    keys = set()
    for slot in range(1, profile.count):
        pos = offsets[0] + (slot - 1) * stride
        header = checked_slice(blob, pos, MAP_HEADER)
        require(uint(header, 20) == slot, 'Unexpected SPIKE-2 MAP0 slot')
        key = header[:20]
        require(key not in keys, 'Duplicate SPIKE-2 MAP0 key')
        keys.add(key)
        record = checked_slice(blob, pos + MAP_HEADER, layout.size)
        check_record(record, layout, slot)
        records.append(record)
    return records


def mirror_warning(files, profile, selected_path, selected_records):
    try:
        _, mirror_path = generations(files, profile, 'NVM')[-1]
        _, blob = verified(files, mirror_path)
        if mirror_records(profile, blob) != selected_records:
            return f'WARNING: SPIKE-2 NVM mirror {mirror_path} disagrees with LKRAM {selected_path}.'
    except Spike2DecodeError as exc:
        return f'WARNING: Cannot verify SPIKE-2 NVM mirror for {selected_path}: {exc}.'
    return None


def read_spike2(files, rom, copy=None):
    """Select the newest independently valid LKRAM, or an explicitly requested copy.

    All populated record checksums are checked, but only the ranked names and
    values are decoded. A valid empty newest generation is not a fallback
    condition. Mirror disagreement is diagnostic, not a reading veto.
    """
    profile = PROFILES.get(rom.lower())
    require(profile is not None, f'Unsupported SPIKE-2 ranked-score ROM: {rom}')
    entries = generations(files, profile, 'LKRAM')
    warnings, rejected, history, valid = [], [], [], []
    for generation, path in entries:
        if copy is not None and path.rsplit('/', 1)[-1] != copy:
            continue
        try:
            base, blob = verified(files, path)
            start, records = lkram_block(profile, blob)
            rows = ranked_rows(profile, records, base + start)
            valid.append((generation, path, rows, records))
            history.append(dict(source=path, generation=generation, status='valid', rows=rows))
        except Spike2DecodeError as exc:
            rejected.append(f'{path}: {exc}')
            history.append(dict(source=path, generation=generation, status='invalid', error=str(exc)))
    require(valid, 'No valid SPIKE-2 LKRAM score block found.' +
            (' ' + '; '.join(rejected) if rejected else ' Requested copy not found.'))
    generation, path, rows, records = valid[-1]
    if copy is None:
        warnings.append('Selected highest-numbered valid SPIKE-2 LKRAM generation.')
        if generation < entries[-1][0]:
            warnings.append('WARNING: Newer SPIKE-2 generation invalid; selected older valid copy. Scores may be stale.')
    else:
        warnings.append('Explicit copy selection; scores may be historical.')
    # A deliberately selected historical LKRAM is not expected to match the newest mirror.
    if copy is None or generation == entries[-1][0]:
        warning = mirror_warning(files, profile, path, records)
        if warning:
            warnings.append(warning)
    if not rows:
        warnings.append('Selected generation has no populated ranked records; older scores not substituted.')
    warnings.extend(rejected)
    return dict(backend='spike2', status='ok', source=path, generation=generation,
                selection='explicit' if copy is not None else 'highest-valid-generation',
                record_size=profile.layout.size, record_count=profile.count,
                valid_copies=[item[0] for item in valid], copy_history=history,
                warnings=warnings, rows=rows)
