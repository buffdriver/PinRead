#!/usr/bin/env python3
"""Read-only PinMAME score reader, v0.6.3. Python 3.9+."""
import argparse
import os
from datetime import datetime
import importlib.util
import json
import re
import struct
import sys
import zlib
from pathlib import Path
from native_bcd import MAPS as BCD_MAPS, read_bcd
from native_cards import ROMS as CARD_ROMS, read_card, render_card
from verified_sam import ROMS as VERIFIED_SAM_ROMS, read_card as read_verified_sam
from compat_output import render_transformers
from reader_config import application_path, load_paths

VERSION = '0.6.3'
RANKS = ['Grand Champion', 'First Place', 'Second Place', 'Third Place', 'Fourth Place']
ROOT = application_path(__file__).parent
AFM_ROMS = {'afm_113','afm_113b','afm_113b_me','afm_113b_vanilla'}
SPIKE_ROMS = {'gbust_117','gbust_117h','got_137','got_137h','kiss15_141','kiss15_141h','pabst_101','wnbjm_155','primus_103','wwe_135'}

# Observed ROM-specific raw offsets (not guesses or reference score constants).
# Offset is the start of the GC record; width is the score byte count.
SAM_MAPS = {
    'acd_170hc': (0x37fc, 8),  # Provisional: exact-ROM reset sample only.
    'avr_200': (0x2a38, 4),
    'avs_170h': (0x2f80, 4),
    'bbh_170': (0x2ab8, 4),
    'csi_240': (0x2b98, 4),
    'fg_1200af': (0x2b60, 4),
    'ij4_210': (0x2d40, 4),
    'im_183ve': (0x2ad8, 4),
    'im_185ve': (0x2c08, 4),
    'im_186ve': (0x2c18, 4),
    'mt_145h': (0x2e48, 4),
    'mt_145hc': (0x2e48, 4),
    'mtl_170h': (0x36d8, 4),
    'nba_802': (0x29f8, 4),
    'potc_600as': (0x2948, 4),
    'rsn_110h': (0x2b80, 4),
    'shr_141': (0x2b60, 4),
    'sman_261': (0x2b54, 8),
    'twd_156h': (0x36d8, 4),
    'twd_160': (0x35cc, 8),
    'twenty4_150': (0x2e38, 4),
    'wof_500': (0x2db0, 4),
    'wpt_140a': (0x31e0, 4),
    'xmn_151h': (0x3000, 4),
}
NATIVE_ROMS = AFM_ROMS | SPIKE_ROMS | set(SAM_MAPS) | set(BCD_MAPS) | CARD_ROMS | VERIFIED_SAM_ROMS
class DecodeError(ValueError): pass

def configured_dir(explicit, env, name, ini_path=None):
    """Explicit > environment > INI > shared sibling > old layout > current directory."""
    if explicit is not None: return Path(explicit).expanduser().resolve()
    if os.environ.get(env): return Path(os.environ[env]).expanduser().resolve()
    if ini_path is not None: return Path(ini_path).resolve()
    options = [ROOT.parent/name, ROOT/name, Path.cwd()/name]
    return next((x.resolve() for x in options if x.is_dir()), options[0].resolve())

def load_upstream(upstream):
    if not (upstream/'nvram_parser.py').is_file():
        raise DecodeError(f'Upstream parser missing: {upstream / "nvram_parser.py"}; use --upstream or PINREAD_UPSTREAM_DIR')
    if not (upstream/'maps'/'index.json').is_file():
        raise DecodeError(f'Upstream map index missing: {upstream / "maps" / "index.json"}; check Git submodule checkout')
    try:
        spec=importlib.util.spec_from_file_location('pinread_upstream',upstream/'nvram_parser.py')
        mod=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except Exception as e:
        raise DecodeError(f'Upstream parser import failed ({type(e).__name__}): {e}') from e
    return mod


def u(data, off, size=4):
    if off < 0 or off + size > len(data):
        raise DecodeError('Truncated integer')
    return int.from_bytes(data[off:off+size], 'little')

def spike_files(data):
    """Parse observed S1ST v1 / S1NV v1 filesystem, ignoring outer trailing state."""
    if data[:5] != b'S1ST\x01' or data[9:14] != b'S1NV\x01':
        raise DecodeError('Unsupported SPIKE container version')
    end = 9 + u(data, 5)
    if not 14 <= end <= len(data): raise DecodeError('Invalid S1NV length')
    p, files = 14, {}
    while p < end:
        if p + 3 > end: raise DecodeError('Truncated entry header')
        kind, n = data[p], u(data,p+1,2)
        p += 3
        if kind not in (1,2) or not n or p+n+4 > end:
            raise DecodeError('Invalid filesystem entry')
        name = data[p:p+n].decode('ascii')
        p += n
        size = u(data,p); p += 4
        if p+size > end or (kind == 2 and size): raise DecodeError('Invalid file length')
        if kind == 1:
            if name in files: raise DecodeError('Duplicate embedded path')
            files[name] = (p,data[p:p+size])
        p += size
    return files

def score_block(blob, base):
    if blob[:4] != b'NFI2' or u(blob,4)+8 != len(blob):
        raise DecodeError('Invalid NFI2 header')
    signature = b'NMEM'
    matches=[]
    for m in re.finditer(signature,blob):
        p=m.start()
        if blob[p+8:p+12] == bytes.fromhex('dd2004ee'): matches.append(p)
    if len(matches)!=1: raise DecodeError('Expected one LKRAM score block')
    p=matches[0]; length=u(blob,p+4); stride=u(blob,p+12); count=u(blob,p+16)
    if stride not in (32,40) or not 6<=count<=256 or length!=12+stride*count or p+8+length>len(blob):
        raise DecodeError('Unsupported score record dimensions')
    rows=[]
    for i in range(count):
        off=p+20+i*stride; r=blob[off:off+stride]
        if not any(r): continue
        checkoff=28 if stride==32 else 32
        if (sum(r[:checkoff])+u(r,checkoff,2)) & 0xffff != 0xffff:
            raise DecodeError(f'Score checksum mismatch at slot {i}')
        name=r[:24].split(b'\0',1)[0]
        if not name or any(c<32 or c>126 for c in name):
            raise DecodeError(f'Invalid initials at slot {i}')
        score=u(r,24,4 if stride==32 else 8)
        # Slot 0 is empty in all samples. Do not assign a semantic label to it.
        label=RANKS[i-1] if 1<=i<=5 else f'Unmapped record {i}'
        rows.append(dict(slot=i,label=label,initials=name.decode('ascii'),score=score,
                         offset=base+off,record_checksum='valid'))
    return rows,stride,count

# Exact-ROM, namespace- and shape-gated labels. No fixed NMEM offset:
# Pro and LE use the same score records at different LKRAM offsets.
KISS_NAMESPACES = {'kiss15_141': 'KISS', 'kiss15_141h': 'KISS_LE'}
KISS_CHAMPIONSHIPS = {
    6: ('City Combo Champion', 'combos'),
    7: ("Heaven's on Fire Champion", 'points'),
    8: ('KISS Army Champion', 'points'),
    9: ('Rock City Champion', 'points'),
}


GHOSTBUSTERS_NAMESPACES = {'gbust_117': 'ghostbusters_pro', 'gbust_117h': 'ghostbusters_le'}
GHOSTBUSTERS_CHAMPIONSHIPS = {
    6: ('Gozer Champion', 'points'),
    7: ('Terror Dog Champion', 'points'),
    8: ('Super Jackpot Champion', 'points'),
    9: ('Loopin Supers Champion', 'loops'),
    10: ('Storage Facility Champion', 'points'),
    11: ('Mass Hysteria Champion', 'points'),
    12: ('Midnight Madness Champion', 'points'),
    13: ('Are You a God? Champion', 'points'),
    14: ('God Mode Champion', 'points'),
}


GOT_NAMESPACES = {'got_137': 'GOT', 'got_137h': 'GOT_LE'}
GOT_CHAMPIONSHIPS = {
    6: ('Targaryen Champion', 'points'),
    7: ('Stark Champion', 'points'),
    8: ('Baratheon Champion', 'points'),
    9: ('Greyjoy Champion', 'points'),
    10: ('Lannister Champion', 'points'),
    11: ('Martell Champion', 'points'),
    12: ('Tyrell Champion', 'points'),
    13: ('Winter Is Coming Champion', 'points'),
    14: ('Winter Has Come Champion', 'points'),
    15: ('Hand of the King Champion', 'points'),
    16: ('Iron Throne Champion', 'points'),
    17: ('Midnight Madness Champion', 'points'),
}
# Midnight Madness is not displayed in the observed attract cycle; append it.
GOT_DISPLAY_SLOTS = (6, 7, 8, 10, 9, 12, 11, 13, 14, 15, 16, 17)


def identify_spike_championships(rows, rom, source, stride, count):
    """Annotate only corroborated exact-ROM championship records."""
    if rom in KISS_NAMESPACES:
        namespace, expected_count, mapping = KISS_NAMESPACES[rom], 10, KISS_CHAMPIONSHIPS
    elif rom in GHOSTBUSTERS_NAMESPACES:
        namespace, expected_count, mapping = GHOSTBUSTERS_NAMESPACES[rom], 15, GHOSTBUSTERS_CHAMPIONSHIPS
    elif rom in GOT_NAMESPACES:
        namespace, expected_count, mapping = GOT_NAMESPACES[rom], 18, GOT_CHAMPIONSHIPS
    else:
        return []
    if (not source.startswith(f'/data/nv/{namespace}/LKRAM/')
            or (stride, count) != (40, expected_count)):
        return []
    modes = []
    for row in rows:
        if row['slot'] not in mapping:
            continue
        label, unit = mapping[row['slot']]
        row.update(label=label, unit=unit, championship=True)
        if unit in ('combos', 'loops'):
            suffix = unit[:-1] if row['score'] == 1 else unit
            row['formatted'] = f"{row['score']:,} {suffix.upper()}"
        modes.append(row)
    return modes


# WrestleMania Pro 1.35 uses versioned save files, not LKRAM/NFI2/NMEM.
WWE_SAVE_PREFIX = '/data/wwe-g1-1.35.0.r.'
WWE_SAVE_SIZE = 12044
WWE_SCORE_OFFSETS = (0x0d24, 0x0d04, 0x0ce4, 0x0cc4, 0x0ca4, 0x0c84)


def wwe_score_block(blob, base):
    if len(blob) != WWE_SAVE_SIZE:
        raise DecodeError('Unexpected WrestleMania save size')
    if (sum(blob[:-4]) + u(blob, len(blob)-4)) & 0xffffffff != 0xffffffff:
        raise DecodeError('WrestleMania file checksum mismatch')
    rows = []
    for slot, off in enumerate(WWE_SCORE_OFFSETS, 1):
        record = blob[off:off+32]
        if not any(record):
            continue
        if (sum(record[:28]) + u(record, 28, 2)) & 0xffff != 0xffff:
            raise DecodeError(f'Score checksum mismatch at slot {slot}')
        name = record[:24].split(b'\0', 1)[0]
        if not name or any(c < 32 or c > 126 for c in name):
            raise DecodeError(f'Invalid initials at slot {slot}')
        score = u(record, 24)
        row = dict(slot=slot, label=RANKS[slot-1] if slot <= 5 else 'Combo Champion',
                   initials=name.decode('ascii'), score=score, offset=base+off,
                   record_checksum='valid')
        if slot == 6:
            row.update(championship=True, unit='combos',
                       formatted=f"{score:,} {'COMBO' if score == 1 else 'COMBOS'}")
        rows.append(row)
    return rows


def read_wwe_spike(files, copy=None):
    """Exact-ROM path; choose the highest numbered checksummed revision."""
    if any(re.fullmatch(r'/data/nv/[^/]+/LKRAM/[0-9]{8}', name) for name in files):
        raise DecodeError('Conflicting LKRAM and WrestleMania save layouts')
    entries = {}
    for name, (base, blob) in files.items():
        if not name.startswith(WWE_SAVE_PREFIX):
            continue
        revision = name[len(WWE_SAVE_PREFIX):]
        if not re.fullmatch(r'[0-9]{1,8}', revision):
            raise DecodeError('Unsupported WrestleMania revision name')
        generation = int(revision)
        if generation in entries:
            raise DecodeError('Duplicate numeric WrestleMania revision')
        entries[generation] = (name, base, blob)
    if copy is not None:
        if not re.fullmatch(r'[0-9]{1,8}', copy):
            raise DecodeError('Invalid WrestleMania revision selection')
        entries = {g: entry for g, entry in entries.items() if g == int(copy)}
    candidates, history, rejected = [], [], []
    for generation, (name, base, blob) in sorted(entries.items()):
        try:
            rows = wwe_score_block(blob, base)
            candidates.append((generation, name, rows))
            history.append(dict(source=name, generation=generation, status='valid', rows=rows))
        except DecodeError as exc:
            rejected.append(f'{name}: {exc}')
            history.append(dict(source=name, generation=generation, status='invalid', error=str(exc)))
    if not candidates:
        raise DecodeError('No valid WrestleMania score revision. ' + '; '.join(rejected))
    generation, name, rows = candidates[-1]
    modes = [row for row in rows if row.get('championship')]
    warnings = ['WrestleMania gameplay validation pending; revision order inferred from observed saves.']
    if copy is not None:
        warnings.append('Explicit copy selection; scores may be historical.')
    elif any(h['generation'] > generation for h in history):
        warnings.append('WARNING: newer revision invalid; selected older valid copy. Scores may be stale.')
    if not rows:
        warnings.append('Selected revision has no populated score records; older scores not substituted.')
    warnings.extend(rejected)
    return dict(backend='spike1', status='ok', source=name, generation=generation,
                save_layout='wwe-versioned', selection='explicit' if copy is not None else 'highest-valid-generation',
                record_size=32, record_count=6, valid_copies=[c[1] for c in candidates],
                copy_history=history, warnings=warnings, rows=rows,
                **({'modes': modes} if modes else {}))


def read_spike(data, copy=None, rom=None):
    """Select the highest numbered valid SPIKE save (observed save order)."""
    files=spike_files(data)
    if rom == 'wwe_135':
        return read_wwe_spike(files, copy)
    candidates=[]; rejected=[]; history=[]
    entries=[(name,base,blob) for name,(base,blob) in files.items()
             if re.fullmatch(r'/data/nv/[^/]+/LKRAM/[0-9]{8}',name)]
    if len({name.rsplit('/',1)[0] for name,_,_ in entries})>1:
        raise DecodeError('Multiple LKRAM namespaces; cannot establish save order')
    entries.sort(key=lambda entry: int(entry[0].rsplit('/',1)[-1]))
    for name,base,blob in entries:
        generation=int(name.rsplit('/',1)[-1])
        if copy is not None and name.rsplit('/',1)[-1] != copy: continue
        try:
            crc=files.get(name+'.crc32',(0,b''))[1]
            if len(crc)!=4 or u(crc,0)!=zlib.crc32(blob): raise DecodeError('Embedded CRC32 mismatch')
            rows,stride,count=score_block(blob,base)
            identify_spike_championships(rows,rom,name,stride,count)
            candidates.append((name,rows,stride,count,generation))
            history.append(dict(source=name,generation=generation,status='valid',rows=rows))
        except DecodeError as e:
            rejected.append(f'{name}: {e}')
            history.append(dict(source=name,generation=generation,status='invalid',error=str(e)))
    if not candidates:
        raise DecodeError('No valid SPIKE score block. '+ '; '.join(rejected))
    name,rows,stride,count,generation=candidates[-1]
    modes=[row for row in rows if row.get('championship')]
    warnings=['Rank labels for slots 1–5 are inferred; verify against attract mode.']
    if any(row['slot'] not in range(1,6) and not row.get('championship') for row in rows):
        warnings.append('Unidentified special records are hidden from normal output.')
    if copy is None:
        warnings.append('Selected highest-numbered valid LKRAM generation; save order inferred from samples.')
        if any(h['generation']>generation for h in history):
            warnings.append('WARNING: newer generation invalid; selected older valid copy. Scores may be stale.')
    else:
        warnings.append('Explicit copy selection; scores may be historical.')
    if not rows:
        warnings.append('Selected generation has no populated score records; older scores not substituted.')
    warnings.extend(rejected)
    return dict(backend='spike1',status='ok',source=name,generation=generation,
                selection='explicit' if copy is not None else 'highest-valid-generation',
                record_size=stride,record_count=count,valid_copies=[c[0] for c in candidates],
                copy_history=history,warnings=warnings,rows=rows,**({'modes':modes} if modes else {}))

def read_sam(data, rom):
    """Native ranked-only SAM maps derived from checksummed raw records."""
    if len(data) not in (0x20000, 0x20000+46):
        raise DecodeError('Unexpected SAM NVRAM size')
    start, width = SAM_MAPS[rom]
    stride = 28 + width
    rows = []
    for i in range(5):
        off = start + i*stride
        record = data[off:off+stride]
        c = 24+width
        if len(record) != stride or record[-2:] != b'\xff\xff':
            raise DecodeError(f'SAM record layout mismatch at slot {i+1}')
        if sum(record[:c]) + u(record,c,2) != 0xffff:
            raise DecodeError(f'SAM score checksum mismatch at slot {i+1}')
        name, sep, padding = record[:24].partition(b'\x00')
        if not sep or not name or not all(32 <= x <= 126 for x in name):
            raise DecodeError(f'Unsupported SAM initials encoding at slot {i+1}')
        rows.append(dict(slot=i+1,label=RANKS[i],initials=name.decode('ascii').strip(),
                         score=u(record,24,width),offset=off,record_checksum='valid'))
    return dict(backend='sam-native',status='ok',rows=rows,record_size=stride,
                warnings=['Native SAM ROM-specific ranked table; special champion titles not mapped.'])

def read_afm(data):
    # Address definitions: Pinball Memory Maps, afm_113.map.json (ODbL/DbCL).
    # https://github.com/tomlogic/pinball-memory-maps
    if len(data) not in (0x3000,0x3000+46): raise DecodeError('Unexpected AFM NVRAM size')
    def check(a,b):
        return (sum(data[a:b])+int.from_bytes(data[b:b+2],'big')) & 0xffff == 0xffff
    def bcd(o,n):
        digits=data[o:o+n].hex()
        if not digits.isdigit(): raise DecodeError('Invalid AFM BCD score')
        return int(digits)
    def initials(o):
        value=data[o:o+3].decode('ascii')
        if not value.isprintable(): raise DecodeError('Invalid AFM initials')
        return value
    def row(i,o,label):
        return dict(slot=i,label=label,initials=initials(o),score=bcd(o+3,6),offset=o,record_checksum='valid (group)')
    if not all(check(a,b) for a,b in [(7435,7471),(7473,7482)]):
        raise DecodeError('AFM high score checksum mismatch')
    rows=[row(i,o,RANKS[i-1]) for i,o in enumerate([7473,7435,7444,7453,7462],1)]
    modes=[]; buyin=[]; warnings=[]
    if check(8086,8095):
        try: modes.append(dict(label='Martian Champion',initials=initials(8086),score=bcd(8089,2),suffix='Martians Destroyed'))
        except (ValueError,UnicodeError) as e: warnings.append('WARNING: Martian Champion omitted: '+str(e))
    else: warnings.append('WARNING: Martian Champion checksum mismatch; omitted.')
    if check(8097,8106) and check(7335,7433):
        try:
            t=data[7412:7419]
            dt=datetime(int.from_bytes(t[:2],'big'),t[2],t[3],t[5],t[6])
            modes.append(dict(label='Ruler of the Universe',initials=initials(8097),timestamp=dt.isoformat(timespec='minutes')))
        except (ValueError,UnicodeError) as e: warnings.append('WARNING: Ruler of the Universe omitted: '+str(e))
    else: warnings.append('WARNING: Ruler of the Universe or timestamp checksum mismatch; omitted.')
    if check(8048,8084):
        try: buyin=[row(i,o,f'Buy-In Score #{i}') for i,o in enumerate(range(8048,8084,9),1)]
        except (ValueError,UnicodeError) as e: warnings.append('WARNING: Buy-In scores omitted: '+str(e))
    else: warnings.append('WARNING: Buy-In scores checksum mismatch; omitted.')
    return dict(backend='afm-map',status='ok',rows=rows,modes=modes,buyin=buyin,warnings=warnings)

# Compatibility rules derived from the original raw NVRAM samples, not a
# blanket 3-character limit. These ROMs can store longer name fields.
PADDING_ROMS={'austin','godzilla','harl_a30','lostspc','sprk_103'}
def legacy_initials(rom, item):
    name=item['initials']
    if rom in PADDING_ROMS and re.fullmatch(r'[A-Z0-9 ]{4}\[{6}',name):
        clean=name[:3].strip()
    elif rom=='monopoly' and re.fullmatch(r'[A-Z0-9 ]{3}\[{5}',name):
        clean=name[:3].strip()
    else: return False
    item['original_initials']=name
    item['initials']=clean
    return True

# File offsets from the shared Spider-Man Vault Edition map.
SPIDER_MAN_COUNTERS = {
    'COMBO CHAMPION': (0x2c20, 24, 4, ' combos'),
    'BEST COMBO CHAMPION': (0x2c40, 26, 1, '-way'),
    'SPIDER CHAMPION': (0x2c60, 24, 4, ' spiders'),
}


def legacy_mode_correction(item, data, rom, warnings):
    label = item['label'].strip().upper()
    if rom in ('smanve_100', 'smanve_101') and label in SPIDER_MAN_COUNTERS:
        offset, value_offset, width, suffix = SPIDER_MAN_COUNTERS[label]
        record = data[offset:offset + 32]
        initials = item['initials'].encode('ascii', errors='replace')
        if (len(data) not in (0x20000, 0x20000 + 46) or len(record) != 32
                or record[-2:] != b'\xff\xff'
                or sum(record[:28]) + u(record, 28, 2) != 0xffff
                or not initials or record[:24].partition(b'\0')[:2] != (initials, b'\0')):
            warnings.append(f'WARNING: {item["label"]} counter omitted: record validation failed.')
            return
        value = u(record, value_offset, width)
        item.update(score=value, formatted=f'{value:,}{suffix}', record_checksum='valid')
    elif rom == 'i500_11r' and label == 'PIT STOP RECORD':
        # The upstream map reads whole seconds and documents the adjacent tenths byte.
        record = data[8113:8121]
        if (len(data) not in (0x3000, 0x3000 + 46) or len(record) != 8
                or sum(record[:6]) + int.from_bytes(record[6:], 'big') != 0xffff
                or record[4] > 9
                or record[:3] != item['initials'].encode('ascii', errors='replace')
                or record[3] != item['score']):
            warnings.append('WARNING: Pit Stop Record tenths omitted: record validation failed.')
            return
        whole, tenths = record[3:5]
        item.update(score=whole + tenths / 10, formatted=f'{whole}.{tenths} seconds',
                    record_checksum='valid (group)')


def legacy_corrections(result, data, rom):
    warnings=result['warnings']
    if rom in ('i500_11r', 'smanve_100', 'smanve_101'):
        for item in result['modes']:
            legacy_mode_correction(item, data, rom, warnings)
    count=sum(legacy_initials(rom,row) for row in result['rows'])
    if count: warnings.append(f'Normalized observed legacy name-padding pattern in {count} ranked record(s); original_initials retained in JSON.')
    # Dracula L-1: separately checksummed GC record. The upstream map appears
    # to use LOOP CHAMPION initials with the correct GC score. Require the
    # observed layout, valid checksum, BCD, and agreement with the map score.
    if rom=='drac_l1' and len(data) in (8192,8238):
        for item in result['rows']+result['extra']:
            if item['label'].strip().upper()!='GREATEST VAMPIRE HUNTER': continue
            record=data[0x1d39:0x1d43]
            if len(record)!=10 or (sum(record[:8])+int.from_bytes(record[8:],'big'))&0xffff!=0xffff or not record[3:8].hex().isdigit() or int(record[3:8].hex())!=item['score'] or not all(32<=x<127 for x in record[:3]):
                warnings.append('WARNING: Dracula GC correction not applied: record validation failed.')
                continue
            original=item['initials']; item['initials']=record[:3].decode('ascii').strip()
            item['original_initials']=original
            item['record_checksum']='valid (group)'
            warnings.append('Dracula GC initials obtained from the separately checksummed GC record.')
    return result

def read_legacy(data,rom,upstream):
    """Optional external upstream parser; no third-party code bundled."""
    upstream = configured_dir(upstream,'PINREAD_UPSTREAM_DIR','py-pinmame-nvmaps')
    mod=load_upstream(upstream)
    lookup = 'afm_113b' if rom in ('afm_113b_me','afm_113b_vanilla') else rom
    try: mapping=mod.map_for_rom(lookup)
    except Exception as e: raise DecodeError(f'Upstream map lookup failed for {rom}: {e}') from e
    if not mapping: raise DecodeError('No upstream map for '+rom)
    if not Path(mapping).is_file(): raise DecodeError(f'Upstream map file missing for {rom}: {mapping}')
    parser=mod.ParseNVRAM(json.loads(Path(mapping).read_text(encoding='utf-8')),bytearray(data))
    rows=[]; modes=[]; buyin=[]; extra=[]
    for entry in parser.mapping:
        if entry.group not in ('high_scores','mode_champions'): continue
        label=entry.format_label()
        if not label or label=='?' or label.startswith('_'): continue
        subs=entry.sub_entry
        name=subs['initials'].format_entry(parser.memory) if 'initials' in subs else None
        score=subs['score'].get_value(parser.memory) if 'score' in subs else None
        formatted=subs['score'].format_entry(parser.memory) if 'score' in subs else None
        ts=subs['timestamp'].format_entry(parser.memory) if 'timestamp' in subs else None
        if name is None and score is None and ts is None: continue
        item=dict(label=label,initials=name or '',score=score,formatted=formatted,timestamp=ts)
        rank=rank_number(label)
        if entry.group=='high_scores' and rank is not None and score is not None:
            rows.append(dict(item,slot=rank))
        elif entry.group=='high_scores' and re.match(r'(?i)buy[- ]?in score\s*#?\d+',label) and score is not None:
            buyin.append(item)
        elif entry.group=='mode_champions': modes.append(item)
        else: extra.append(item)
    if not (rows or modes or buyin or extra): raise DecodeError('Map returned no identified high scores')
    return legacy_corrections(dict(backend='upstream-maps',status='ok',rows=sorted(rows,key=lambda r:r['slot']),modes=modes,buyin=buyin,extra=extra,
                warnings=['Upstream map decoder; checksums not independently verified except explicitly noted records.']),data,rom)

def rank_number(label):
    label=label.strip().lower()
    if label in ('grand champion','grand champ','gc'): return 1
    words=['first','second','third','fourth','fifth','sixth','seventh','eighth','ninth','tenth']
    for i,word in enumerate(words,1):
        if label in (word,word+' place'): return i+1
    m=re.fullmatch(r'(?:high score\s*#?\s*|score\s*#?\s*|#)?(\d+)(?:st|nd|rd|th)?(?: place)?',label)
    return int(m.group(1))+1 if m and int(m.group(1))>0 else None

def read(path,rom=None,upstream=None,copy=None):
    if path.suffix.lower()!='.nv': raise DecodeError('Only PinMAME .nv files are supported in this release')
    data=path.read_bytes(); rom=(rom or path.stem).lower()
    if data.startswith(b'S1ST'): result=read_spike(data,copy,rom)
    elif rom in AFM_ROMS: result=read_afm(data)
    elif rom in VERIFIED_SAM_ROMS:
        try: result=read_verified_sam(data,rom)
        except ValueError as e: raise DecodeError(str(e)) from e
    elif rom in SAM_MAPS: result=read_sam(data,rom)
    elif rom in CARD_ROMS:
        try: result=read_card(data,rom)
        except ValueError as e: raise DecodeError(str(e)) from e
    elif rom in BCD_MAPS:
        try: result=read_bcd(data,rom)
        except ValueError as e: raise DecodeError(str(e)) from e
    else:
        try: result=read_legacy(data,rom,upstream)
        except DecodeError: raise
        except Exception as e: raise DecodeError(f'Upstream decoding failed for {rom} ({type(e).__name__}): {e}') from e
    return dict(file=path.name,rom=rom,**result)

def score_line(row):
    value=(row.get('formatted') if row.get('championship') else None) or f"{row['score']:,}"
    return f"{row['initials']}     {value}"

def visible_rows(r):
    return [row for row in r['rows'] if r['backend']!='spike1' or 1<=row['slot']<=5]

def spike_text_order(rows, source):
    """Return display order without mutating physical record order."""
    if not source or not any(source.startswith(f'/data/nv/{namespace}/LKRAM/')
               for namespace in GOT_NAMESPACES.values()):
        return rows
    positions = {slot: index + 6 for index, slot in enumerate(GOT_DISPLAY_SLOTS)}
    return sorted(rows, key=lambda row: positions.get(row['slot'], row['slot'])
                  if row.get('championship') else row['slot'])

def render(r,all_records=False):
    if r['backend']=='native-scorecard': return render_card(r)
    if r['backend']=='sam-verified-card' and r.get('rom')=='tf_180': return render_transformers(r)
    sections=[]; rows=visible_rows(r)
    gc=next((x for x in rows if x['slot']==1),None)
    if gc: sections.append('GRAND CHAMPION\n'+score_line(gc))
    ranked=[x for x in rows if x['slot']>1]
    if ranked: sections.append('HIGHEST SCORES\n'+'\n'.join(f"{x['slot']-1}) {score_line(x)}" for x in ranked))
    items=r.get('modes',[])+r.get('extra',[])
    if r['backend']=='spike1': items=spike_text_order(items,r.get('source'))
    last_group=None
    for item in items:
        group=item.get('group') if r['backend']=='sam-verified-card' else None
        if group and group!=last_group: sections.append(group.upper())
        last_group=group
        label=item.get('display_label',item['label']).upper(); name=item['initials']
        if r['backend']=='afm-map' and label=='MARTIAN CHAMPION':
            lines=[label,f"{name} - {item['score']:,}",item['suffix'].upper()]
        elif r['backend']=='afm-map' and label=='RULER OF THE UNIVERSE':
            dt=datetime.fromisoformat(item['timestamp']); month=('JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC')[dt.month-1]
            lines=[label,name,'INAUGURATED',f'{dt.day} {month}, {dt.year} {dt.hour%12 or 12}:{dt.minute:02d} '+('PM' if dt.hour>=12 else 'AM')]
        else:
            value=item.get('formatted') or (f"{item['score']:,}" if item.get('score') is not None else '')
            lines=[label, '     '.join(x for x in (name,value) if x)]
            if item.get('timestamp'): lines.append(item['timestamp'])
            lines=[x for x in lines if x]
        sections.append('\n'.join(lines))
    buyin=r.get('buyin',[])
    if buyin: sections.append('BUY-IN HIGHEST SCORES\n'+'\n'.join(f'{i}) {score_line(x)}' for i,x in enumerate(buyin,1)))
    if all_records and r['backend']=='spike1':
        unknown=[x for x in r['rows'] if x['slot'] not in range(1,6) and not x.get('championship')]
        if unknown: sections.append('UNMAPPED RECORDS (DIAGNOSTIC)\n'+'\n'.join(f"Slot {x['slot']}: {score_line(x)}" for x in unknown))
    return '\n\n'.join(sections) if sections else 'NO IDENTIFIED HIGH SCORES'

def map_inventory(upstream):
    index=upstream/'maps'/'index.json'
    if not (upstream/'nvram_parser.py').is_file(): raise DecodeError(f'Upstream parser missing: {upstream / "nvram_parser.py"}')
    if not index.is_file(): raise DecodeError(f'Upstream map index missing: {index}')
    maps=json.loads(index.read_text(encoding='utf-8-sig'))
    # The upstream index includes a generator note, not a ROM mapping.
    maps = {rom: rel for rom, rel in maps.items() if rom != '_note'}
    checked={}; names=set(); problems=[]
    for rom, rel in maps.items():
        if rel not in checked:
            try:
                obj=json.loads((index.parent/rel).read_text(encoding='utf-8-sig'))
                checked[rel]=bool(obj.get('high_scores') or obj.get('mode_champions'))
            except (OSError,ValueError) as e:
                checked[rel]=False; problems.append(f'{rel}: {e}')
        if checked[rel]: names.add(rom)
    return names, len(maps), problems

def list_roms(upstream, warn=False):
    names=set(NATIVE_ROMS)
    try:
        extra, _, problems=map_inventory(upstream)
        names=names | extra
        if warn and problems: print(f'WARNING: {len(problems)} map files could not be read; use --diagnostics',file=sys.stderr)
        if warn: load_upstream(upstream)
    except Exception as e:
        if warn: print(f'WARNING: {e}; list may not be usable in full. Use --diagnostics.',file=sys.stderr)
    return sorted(names)

def diagnostics(upstream,nvram):
    report=dict(version=VERSION,python=sys.version.split()[0],python_executable=sys.executable,
                program_dir=str(ROOT),nvram_dir=str(nvram),upstream_dir=str(upstream),
                nvram_exists=nvram.is_dir(),parser_exists=(upstream/'nvram_parser.py').is_file(),
                index_exists=(upstream/'maps'/'index.json').is_file(),native_rom_count=len(NATIVE_ROMS))
    report['nvram_files']=sum(1 for x in nvram.iterdir() if x.is_file() and x.suffix.lower()=='.nv') if nvram.is_dir() else 0
    try:
        names,total,problems=map_inventory(upstream)
        report.update(index_rom_count=total,mapped_score_rom_count=len(names),supported_rom_count=len(names|NATIVE_ROMS),map_problems=problems)
    except Exception as e: report.update(map_error=str(e),supported_rom_count=report['native_rom_count'])
    try:
        mod=load_upstream(upstream)
        mapping=mod.map_for_rom('abv106')
        report.update(parser_import='ok',airborne_map=str(mapping) if mapping else None,
                      airborne_map_exists=bool(mapping and Path(mapping).is_file()))
    except Exception as e: report.update(parser_import='failed',parser_error=str(e))
    report['ready']=bool(report['nvram_exists'] and report['nvram_files'] and report['parser_import']=='ok' and report.get('mapped_score_rom_count') and not report.get('map_problems') and report.get('airborne_map_exists'))
    return report

def resolve_input(path,nvram_dir):
    if path.exists(): return path
    if not path.suffix: path=path.with_suffix('.nv')
    if path.exists(): return path
    if path.is_absolute() or path.parent!=Path('.'): raise DecodeError(f'File not found: {path}')
    dirs=[nvram_dir] if nvram_dir else [Path.cwd(),Path.cwd()/'nvram',ROOT,ROOT/'nvram']
    for directory in dirs:
        candidate=directory/path
        if candidate.is_file(): return candidate
    raise DecodeError(f'File not found: {path}; use --nvram-dir or PINREAD_NVRAM_DIR')

USAGE='Usage:\nPinRead -v                   displays the version of PinRead\nPinRead -lr                  lists supported ROM names / installed score maps\nPinRead <romname>.nv         displays identified high scores\nPinRead <romname>            searches for <romname>.nv\nPinRead <path>               reads a file or batch directory\nPinRead --help               displays all options'

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__,prog='PinRead',epilog='Only PinMAME .nv is implemented; .fpram and vpreg.stg are not yet supported.')
    p.add_argument('path',type=Path,nargs='?');p.add_argument('--rom',help='Exact ROM name override for renamed NVRAM files')
    p.add_argument('--nvram-dir',type=Path,help='Directory for bare ROM/file names (or PINREAD_NVRAM_DIR or shared nvram folder)')
    p.add_argument('--upstream',type=Path,help='Upstream checkout (or PINREAD_UPSTREAM_DIR or shared sibling folder)')
    p.add_argument('--config',type=Path,help='Read path settings from this INI file; default is beside the application')
    p.add_argument('--copy',help='SPIKE save copy, e.g. 00000001 (LKRAM) or 3 (WrestleMania)')
    p.add_argument('--all',action='store_true',help='Diagnostic: include unidentified SPIKE records, not ranked')
    p.add_argument('--json',action='store_true',help='Structured JSON output; add --all for unmapped records')
    p.add_argument('--history',action='store_true',help='Show SPIKE save generations and identified scores')
    p.add_argument('--verbose',action='store_true',help='Show routine diagnostics on stderr')
    p.add_argument('--encoding',choices=['utf-8','utf-16'],default='utf-8',help='Output encoding; utf-16 writes LE BOM and CRLF for reference-file comparison')
    p.add_argument('-v','--version',action='version',version='PinRead '+VERSION)
    p.add_argument('-lr','--list-roms',action='store_true',help='List supported ROM names, one per line')
    p.add_argument('--diagnostics',action='store_true',help='Check paths, map database and upstream import')
    p.add_argument('--count',action='store_true',help='Count known supported ROM names')
    a=p.parse_args(argv)
    try:
        ini, paths = load_paths(application_path(__file__), a.config)
    except Exception as exc:
        print(f'Cannot read configuration: {exc}', file=sys.stderr)
        return 1
    a.upstream=configured_dir(a.upstream,'PINREAD_UPSTREAM_DIR','py-pinmame-nvmaps',paths.get('py-pinmame-nvmaps'))
    a.nvram_dir=configured_dir(a.nvram_dir,'PINREAD_NVRAM_DIR','nvram',paths.get('nvram'))
    def emit(text):
        if a.encoding=='utf-16': sys.stdout.buffer.write(b'\xff\xfe'+text.replace('\n','\r\n').encode('utf-16-le'))
        else: print(text,end='')
    if a.diagnostics:
        report=diagnostics(a.upstream,a.nvram_dir)
        report['config']=str(ini) if ini else None
        if a.json: emit(json.dumps(report,indent=2)+'\n')
        else:
            emit('PinRead diagnostics\n'+'\n'.join(f'{k}: {v}' for k,v in report.items())+'\n')
        return 0 if report['ready'] else 1
    if a.list_roms or a.count:
        names=list_roms(a.upstream,warn=True)
        emit((str(len(names)) if a.count else '\n'.join(names))+'\n'); return 0
    if a.path is None: emit(USAGE+'\n'); return 0
    try: path=resolve_input(a.path,a.nvram_dir)
    except DecodeError as e: print(str(e),file=sys.stderr); return 1
    batch=path.is_dir()
    paths=sorted(x for x in path.iterdir() if x.is_file() and x.suffix.lower()=='.nv') if batch else [path]
    if not paths: p.error('No .nv files found')
    if batch and a.rom: p.error('--rom requires one file')
    results=[]; outputs=[]
    for path in paths:
        try: r=read(path,a.rom,a.upstream,a.copy)
        except Exception as e: r=dict(file=path.name,status='error',error=str(e))
        results.append(r)
        if r['status']!='ok':
            print(f"{path.name}: {r['error']}",file=sys.stderr); continue
        for w in r['warnings']:
            if a.verbose or w.startswith('WARNING:') or 'historical' in w: print(f'{path.name}: {w}',file=sys.stderr)
        if a.json:
            if not a.all:
                r['rows']=visible_rows(r)
                for h in r.get('copy_history',[]):
                    if 'rows' in h: h['rows']=[x for x in h['rows'] if 1<=x['slot']<=5 or x.get('championship')]
            if not a.history: r.pop('copy_history',None)
        else:
            out=render(r,a.all)
            if a.history and r.get('copy_history'):
                lines=['WRESTLEMANIA SAVE HISTORY' if r.get('save_layout')=='wwe-versioned' else 'LKRAM SAVE HISTORY']
                for h in r['copy_history']:
                    lines.append(f"{h['generation']:08d} {h['status']}"+(' (selected)' if h['source']==r['source'] else ''))
                    if h['status']=='invalid': lines.append('  '+h['error'])
                    else:
                        for row in spike_text_order(h['rows'],h['source']):
                            if a.all or 1<=row['slot']<=5 or row.get('championship'): lines.append(f"  {row['label']}: {score_line(row)}")
                out+='\n\n'+'\n'.join(lines)
            outputs.append((path.name+'\n' if batch else '')+out)
    if a.json: emit(json.dumps(results if batch else results[0],indent=2)+'\n')
    elif outputs: emit('\n\n'.join(outputs)+'\n')
    return int(any(r['status']!='ok' for r in results))
if __name__=='__main__': sys.exit(main())
