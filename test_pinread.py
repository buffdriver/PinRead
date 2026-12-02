"""Synthetic reader and command-line regression tests."""
import os
import subprocess
import sys
import json
import tempfile
import struct
import unittest
import zlib
from pathlib import Path
import pinread as p

def make_blob(score, stride=40):
    rows=bytearray(stride*6)
    for i in range(1,6):
        start=i*stride; rows[start:start+3]=b'ABC'
        n=4 if stride==32 else 8; off=start+24+n
        rows[start+24:off]=(score-i+1).to_bytes(n,'little')
        rows[off:off+2]=((~sum(rows[start:off]))&65535).to_bytes(2,'little')
    block=b'NMEM'+struct.pack('<I',12+len(rows))+bytes.fromhex('dd2004ee')+struct.pack('<II',stride,6)+rows
    return b'NFI2'+struct.pack('<I',len(block))+block

def make_container(blobs):
    fs=bytearray(b'S1NV\x01')
    for i,blob in enumerate(blobs):
        name=f'/data/nv/test/LKRAM/{i:08d}'.encode()
        for path,value in [(name,blob),(name+b'.crc32',struct.pack('<I',zlib.crc32(blob)))]:
            fs+=struct.pack('<BH',1,len(path))+path+struct.pack('<I',len(value))+value
    return b'S1ST\x01'+struct.pack('<I',len(fs))+fs

class SyntheticTests(unittest.TestCase):
    def test_changed_score_64bit(self):
        result=p.read_spike(make_container([make_blob(9876543210123)]))
        self.assertEqual(result['rows'][0]['score'],9876543210123)
    def test_32bit(self):
        self.assertEqual(p.read_spike(make_container([make_blob(3000,32)]))['rows'][0]['score'],3000)
    def test_conflicting_copies(self):
        data=make_container([make_blob(100),make_blob(200)])
        result=p.read_spike(data)
        self.assertEqual(result['rows'][0]['score'],200)
        self.assertEqual(result['generation'],1)
        self.assertEqual(p.read_spike(data,'00000000')['rows'][0]['score'],100)
    def test_latest_score_can_be_lower(self):
        self.assertEqual(p.read_spike(make_container([make_blob(100),make_blob(10)]))['rows'][0]['score'],10)
    def test_empty_latest_not_replaced_by_old_scores(self):
        blob=bytearray(make_blob(100)); blob[28:]=bytes(len(blob)-28)
        result=p.read_spike(make_container([make_blob(100),blob]))
        self.assertEqual(result['generation'],1)
        self.assertEqual(result['rows'],[])
    def test_corrupt_latest_warns(self):
        blob=bytearray(make_blob(200)); blob[blob.index(b'ABC')]=ord('Z')
        result=p.read_spike(make_container([make_blob(100),blob]))
        self.assertEqual(result['generation'],0)
        self.assertTrue(any('stale' in w for w in result['warnings']))
        self.assertEqual(result['copy_history'][-1]['status'],'invalid')
    def test_order_independent(self):
        data=make_container([make_blob(100),make_blob(200)])
        files=p.spike_files(data); fs=bytearray(b'S1NV\x01')
        for name,(_,value) in reversed(list(files.items())):
            path=name.encode(); fs+=struct.pack('<BH',1,len(path))+path+struct.pack('<I',len(value))+value
        result=p.read_spike(b'S1ST\x01'+struct.pack('<I',len(fs))+fs)
        self.assertEqual(result['generation'],1)
        self.assertEqual(result['rows'][0]['score'],200)
    def test_bad_crc(self):
        data=bytearray(make_container([make_blob(3000)]));data[data.index(b'ABC')]=ord('Z')
        with self.assertRaisesRegex(p.DecodeError,'CRC32'):p.read_spike(data)
    def test_bad_row_checksum_even_with_valid_crc(self):
        blob=bytearray(make_blob(3000));blob[blob.index(b'ABC')]=ord('Z')
        with self.assertRaisesRegex(p.DecodeError,'checksum mismatch'):p.read_spike(make_container([blob]))
    def test_truncated(self):
        with self.assertRaises(p.DecodeError):p.read_spike(make_container([make_blob(100)])[:-5])

class CLITests(unittest.TestCase):
    def run_cli(self,*args):
        return subprocess.run([sys.executable,str(Path(p.__file__)),*map(str,args)],capture_output=True)
    def test_version_and_list(self):
        self.assertEqual(self.run_cli('-v').stdout.strip(),b'PinRead 0.6.3')
        self.assertIn(b'got_137h',self.run_cli('-lr').stdout.splitlines())
    def test_bare_name_and_extension(self):
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/'example.nv'; file.write_bytes(make_container([make_blob(12345)]))
            r=self.run_cli('example','--nvram-dir',tmp)
            self.assertEqual(r.returncode,0)
            self.assertEqual(r.stdout,self.run_cli('example.nv','--nvram-dir',tmp).stdout)
            self.assertEqual(r.stdout.decode().splitlines()[:2],['GRAND CHAMPION','ABC     12,345'])
            self.assertEqual(r.stderr,b'')
    def test_default_hides_unknown_records(self):
        r=dict(backend='spike1',rows=[dict(slot=1,initials='ABC',score=100),dict(slot=6,initials='ZZZ',score=90)])
        self.assertNotIn('ZZZ',p.render(r)); self.assertIn('ZZZ',p.render(r,True))
    def test_json_history_opt_in(self):
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/'example.nv'; file.write_bytes(make_container([make_blob(100),make_blob(200)]))
            a=json.loads(self.run_cli(file,'--json').stdout)
            b=json.loads(self.run_cli(file,'--json','--history').stdout)
            self.assertNotIn('copy_history',a); self.assertEqual(len(b['copy_history']),2)
class V04Tests(unittest.TestCase):
    def test_shared_paths_and_override(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); version=root/'pinread_0.4'; version.mkdir(); nv=root/'nvram'; nv.mkdir()
            with patch.object(p,'ROOT',version),patch.dict(os.environ,{},clear=True):
                self.assertEqual(p.configured_dir(None,'PINREAD_NVRAM_DIR','nvram'),nv)
                with patch.dict(os.environ,{'PINREAD_NVRAM_DIR':str(version)}):
                    self.assertEqual(p.configured_dir(None,'PINREAD_NVRAM_DIR','nvram'),version)
                    self.assertEqual(p.configured_dir(nv,'PINREAD_NVRAM_DIR','nvram'),nv)
    def test_diagnostics_missing_parser_and_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); nv=root/'nvram'; nv.mkdir(); up=root/'up'; up.mkdir()
            self.assertFalse(p.diagnostics(up,nv)['ready'])
            with self.assertRaisesRegex(p.DecodeError,'parser missing'): p.load_upstream(up)
            (up/'nvram_parser.py').touch()
            with self.assertRaisesRegex(p.DecodeError,'map index missing'): p.load_upstream(up)
    def test_mock_upstream_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); up=root/'up'; up.mkdir(); maps=up/'maps'; maps.mkdir(); nv=root/'nvram'; nv.mkdir()
            (nv/'abv106.nv').touch()
            (up/'nvram_parser.py').write_text('from pathlib import Path\ndef map_for_rom(rom): return Path(__file__).parent / "maps" / "a.json"\n')
            (maps/'index.json').write_text(json.dumps({'_note':'Automatically generated by tools/update-index.py','abv106':'a.json','other':'a.json'}))
            (maps/'a.json').write_text(json.dumps({'high_scores':[{}]}))
            r=p.diagnostics(up,nv)
            self.assertTrue(r['ready']); self.assertEqual(r['mapped_score_rom_count'],2); self.assertEqual(r['supported_rom_count'],len(p.NATIVE_ROMS)+2)
            self.assertEqual(r['index_rom_count'],2); self.assertEqual(r['map_problems'],[])
            self.assertNotIn('_note',p.list_roms(up))
    def test_missing_real_map_still_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); up=root/'up'; maps=up/'maps'; maps.mkdir(parents=True); nv=root/'nvram'; nv.mkdir()
            (nv/'abv106.nv').touch()
            (up/'nvram_parser.py').write_text('from pathlib import Path\ndef map_for_rom(rom): return Path(__file__).parent / "maps" / "a.json"\n')
            (maps/'index.json').write_text(json.dumps({'_note':'Automatically generated by tools/update-index.py','abv106':'a.json','missing':'missing.map.json'}))
            (maps/'a.json').write_text(json.dumps({'high_scores':[{}]}))
            r=p.diagnostics(up,nv)
            self.assertFalse(r['ready']); self.assertEqual(r['index_rom_count'],2)
            self.assertEqual(len(r['map_problems']),1); self.assertIn('missing.map.json',r['map_problems'][0])
class V05Tests(unittest.TestCase):
    def test_narrow_padding_rule(self):
        for rom,name,expected in [('austin','ABCD[[[[[[','ABC'),('lostspc','AAAA[[[[[[','AAA'),('monopoly','ABC[[[[[','ABC')]:
            row={'initials':name}; self.assertTrue(p.legacy_initials(rom,row)); self.assertEqual(row['initials'],expected); self.assertEqual(row['original_initials'],name)
        for rom,name in [('austin','LONGNAME'),('other','ABCD[[[[[['),('monopoly','ABC')]:
            row={'initials':name}; self.assertFalse(p.legacy_initials(rom,row)); self.assertEqual(row['initials'],name)
    def test_dracula_checksum_guard(self):
        raw=bytearray(8192); record=b'ABC\0'+bytes.fromhex('42575120'); raw[0x1d39:0x1d43]=record+((~sum(record))&65535).to_bytes(2,'big')
        def result(): return dict(rows=[],extra=[dict(label='Greatest Vampire Hunter',initials='CD',score=42575120)],warnings=[])
        a=p.legacy_corrections(result(),raw,'drac_l1'); self.assertEqual(a['extra'][0]['initials'],'ABC'); self.assertEqual(a['extra'][0]['record_checksum'],'valid (group)')
        raw[0x1d39]^=1
        b=p.legacy_corrections(result(),raw,'drac_l1'); self.assertEqual(b['extra'][0]['initials'],'CD'); self.assertTrue(b['warnings'][0].startswith('WARNING'))
class SAMTests(unittest.TestCase):
    def make_data(self,rom):
        off,width=p.SAM_MAPS[rom]; stride=28+width
        data=bytearray(b'\xff'*0x20000)
        for i in range(5):
            r=bytearray(b'\xff'*stride); r[:4]=b'XYZ\x00'
            score=(10_000_000_000 if width==8 else 7000000)-i
            c=24+width; r[24:c]=score.to_bytes(width,'little')
            r[c:c+2]=(65535-sum(r[:c])).to_bytes(2,'little')
            data[off+i*stride:off+(i+1)*stride]=r
        return data
    def test_sam_changed_values_32_and_64_bit(self):
        for rom in ('avr_200','sman_261'):
            with self.subTest(rom=rom):
                result=p.read_sam(self.make_data(rom),rom)
                self.assertEqual(result['rows'][0]['initials'],'XYZ')
                self.assertEqual(result['rows'][0]['score'],10_000_000_000 if rom=='sman_261' else 7000000)
                self.assertEqual(len(result['rows']),5)
    def test_sam_corruption_rejected(self):
        rom='avr_200'; d=self.make_data(rom); d[p.SAM_MAPS[rom][0]+24]^=1
        with self.assertRaisesRegex(p.DecodeError,'checksum mismatch'): p.read_sam(d,rom)
    def test_sam_wrong_size_rejected(self):
        with self.assertRaisesRegex(p.DecodeError,'size'): p.read_sam(bytes(1024),'avr_200')
    def test_sam_no_upstream_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'avr_200.nv'; path.write_bytes(self.make_data('avr_200'))
            self.assertEqual(p.read(path,upstream=Path(tmp)/'missing')['backend'],'sam-native')
    def test_v062_native_sam_layouts(self):
        layouts = {
            'acd_170hc': (0x37fc, 8),
            'csi_240': (0x2b98, 4),
            'im_186ve': (0x2c18, 4),
            'mt_145h': (0x2e48, 4),
            'twd_156h': (0x36d8, 4),
            'twd_160': (0x35cc, 8),
            'wof_500': (0x2db0, 4),
        }
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            upstream = folder / 'missing'
            for rom, (offset, width) in layouts.items():
                with self.subTest(rom=rom):
                    self.assertEqual(p.SAM_MAPS.get(rom), (offset, width))
                    data = self.make_data(rom)
                    # Also exercise the PinMAME variant with a 46-byte trailer.
                    if width == 8:
                        data.extend(bytes(46))
                    path = folder / (rom + '.nv')
                    path.write_bytes(data)
                    result = p.read(path, upstream=upstream)
                    self.assertEqual(result['backend'], 'sam-native')
                    self.assertEqual(len(result['rows']), 5)
                    score = 10_000_000_000 if width == 8 else 7_000_000
                    for index, row in enumerate(result['rows']):
                        self.assertEqual(row['label'], p.RANKS[index])
                        self.assertEqual(row['offset'], offset + index * (28 + width))
                        self.assertEqual((row['initials'], row['score']), ('XYZ', score - index))
                        self.assertEqual(row['record_checksum'], 'valid')

                    data[offset + 24] ^= 1
                    path.write_bytes(data)
                    with self.assertRaisesRegex(p.DecodeError, 'SAM score checksum mismatch'):
                        p.read(path, upstream=upstream)

    def test_v062_same_bytes_under_unknown_rom_still_require_map(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path = folder / 'twd_160_unknown.nv'
            path.write_bytes(self.make_data('twd_160'))
            with self.assertRaisesRegex(p.DecodeError, 'Upstream parser missing'):
                p.read(path, upstream=folder / 'missing')



class LegacyModeCorrectionTests(unittest.TestCase):
    def test_spider_man_reads_each_counter_and_checks_the_record(self):
        layouts = [
            ('Combo Champion', 0x2c20, bytes.fromhex('2a000000'), 42, '42 combos'),
            ('Best Combo Champion', 0x2c40, bytes.fromhex('01000700'), 7, '7-way'),
            ('Spider Champion', 0x2c60, bytes.fromhex('5e010000'), 350, '350 spiders'),
        ]
        for rom in ('smanve_100', 'smanve_101'):
            for label, offset, counter, expected, formatted in layouts:
                with self.subTest(rom=rom, label=label):
                    data = bytearray(0x20000)
                    payload = b'XYZ'.ljust(24, b'\0') + counter
                    check = (0xffff - sum(payload)).to_bytes(2, 'little')
                    data[offset:offset+32] = payload + check + b'\xff\xff'

                    for valid in (True, False):
                        item = dict(label=label, initials='XYZ', score=None,
                                    formatted=None, timestamp=None)
                        result = dict(backend='upstream-maps', rows=[], modes=[item],
                                      warnings=[])
                        if not valid:
                            data[offset+28] ^= 1
                        p.legacy_corrections(result, data, rom)
                        if valid:
                            self.assertEqual((item['score'], item['formatted']),
                                             (expected, formatted))
                            self.assertIn(f'XYZ     {formatted}', p.render(result))
                        else:
                            self.assertIsNone(item['score'])
                            self.assertIn('record validation failed', result['warnings'][0])

    def test_indy_pit_stop_keeps_tenths_only_when_record_validates(self):
        for tenths, valid in ((7, True), (0, True), (10, False), (7, False)):
            with self.subTest(tenths=tenths, valid=valid):
                data = bytearray(0x3000)
                record = b'XYZ' + bytes([12, tenths, 0x0f])
                checksum = 0xffff - sum(record)
                if not valid and tenths < 10:
                    checksum ^= 1
                data[8113:8121] = record + checksum.to_bytes(2, 'big')
                item = dict(label='Pit Stop Record', initials='XYZ', score=12,
                            formatted='12 seconds', timestamp=None)
                result = dict(backend='upstream-maps', rows=[], modes=[item], warnings=[])
                p.legacy_corrections(result, data, 'i500_11r')
                if valid:
                    self.assertEqual(item['score'], 12 + tenths / 10)
                    self.assertIn(f'XYZ     12.{tenths} seconds', p.render(result))
                else:
                    self.assertEqual(item['formatted'], '12 seconds')
                    self.assertIn('record validation failed', result['warnings'][0])




class DisplayEvidenceIntegrationTests(unittest.TestCase):
    def test_dracula_full_five_byte_bcd(self):
        for score in (12345678, 234567890, 1234567890):
            raw = bytearray(8192)
            payload = b'XYZ' + bytes.fromhex(f'{score:010d}')
            raw[0x1d39:0x1d43] = payload + (65535-sum(payload)).to_bytes(2, 'big')
            result = dict(rows=[], extra=[dict(label='Greatest Vampire Hunter', initials='OLD', score=score)], warnings=[])
            p.legacy_corrections(result, raw, 'drac_l1')
            self.assertEqual(result['extra'][0]['initials'], 'XYZ')
            self.assertEqual(result['extra'][0]['score'], score)

    def test_verified_card_dispatch(self):
        from test_verified_sam import fixture
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'smanve_100.nv'
            path.write_bytes(fixture(0x2b70, 4, 12))
            result = p.read(path, upstream=Path(tmp)/'missing')
            self.assertEqual(result['backend'], 'sam-verified-card')
            self.assertIn('BEST COMBO CHAMPION', p.render(result))
            self.assertIn('smanve_100', p.NATIVE_ROMS)

    def test_metallica_render_group_and_transformers_order(self):
        from test_verified_sam import fixture
        from verified_sam import read_card
        text = p.render(dict(rom='mtl_170h', **read_card(fixture(0x36d8, 4, 15), 'mtl_170h')))
        self.assertEqual(text.count('CRANK IT UP HIGHEST SCORES'), 1)
        self.assertLess(text.index('LADY JUSTICE CHAMPION'), text.index('CRANK IT UP HIGHEST SCORES'))
        self.assertLess(text.index('FOR WHOM THE BELL TOLLS'), text.index('FADE TO BLACK'))
        text = p.render(dict(rom='tf_180', **read_card(fixture(0x2dc8, 4, 12), 'tf_180')))
        self.assertLess(text.index('AUTOBOT\nGRAND CHAMPION'), text.index('DECEPTICON\nGRAND CHAMPION'))
        self.assertLess(text.index('DECEPTICON\nHIGH SCORES'), text.index('COMBO CHAMPION'))
        self.assertEqual(text.count('HIGH SCORES'), 2)
        self.assertEqual(text.count('#4 XYZ'), 2)


class AFMSyntheticTests(unittest.TestCase):
    def fixture(self):
        data = bytearray(0x3000)
        def check(start, end):
            data[end:end+2] = (65535-sum(data[start:end])).to_bytes(2, 'big')
        for i, off in enumerate([7473,7435,7444,7453,7462]):
            data[off:off+9] = b'XYZ' + bytes.fromhex(f'{9876543210-i:012d}')
        check(7435,7471)
        check(7473,7482)
        data[8086:8095] = b'ABC' + bytes.fromhex('004200000000')
        check(8086,8095)
        data[8097:8106] = b'DEF' + bytes(6)
        check(8097,8106)
        data[7412:7419] = (2025).to_bytes(2,'big') + bytes([6,15,0,14,25])
        check(7335,7433)
        for i, off in enumerate(range(8048,8084,9)):
            data[off:off+9] = b'QRS' + bytes.fromhex(f'{1234567-i:012d}')
        check(8048,8084)
        return data

    def test_afm_categories_and_checksum(self):
        data = self.fixture()
        result = p.read_afm(data)
        self.assertEqual([row['score'] for row in result['rows']], [9876543210-i for i in range(5)])
        self.assertEqual(result['modes'][0]['score'], 42)
        self.assertEqual(result['modes'][1]['timestamp'], '2025-06-15T14:25')
        self.assertEqual(len(result['buyin']), 4)
        data[8086] ^= 1
        result = p.read_afm(data)
        self.assertEqual(len(result['modes']), 1)
        self.assertTrue(any('Martian Champion checksum' in w for w in result['warnings']))

    def test_utf16_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'afm_113b.nv'
            path.write_bytes(self.fixture())
            result = subprocess.run([sys.executable, str(Path(p.__file__)), str(path), '--encoding', 'utf-16'], capture_output=True)
            self.assertEqual(result.returncode, 0)
            self.assertTrue(result.stdout.startswith(b'\xff\xfe'))
            text = result.stdout.decode('utf-16')
            self.assertTrue(text.startswith('GRAND CHAMPION\r\nXYZ     9,876,543,210\r\n'))
            self.assertNotIn('\n', text.replace('\r\n', ''))


if __name__ == '__main__':
    unittest.main()
