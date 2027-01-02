"""Independently generate invented test containers. No cabinet captures read."""
from pathlib import Path
import hashlib, json, subprocess, sys, tempfile, unittest
import pinread
import struct,zlib
PROFILES={
 "swars_131h":("star_wars_le","5357000001000000",22),
 "ehoh_113h":("elvira3","4548000001000000",37),
 "munsters_128":("munsters_pro","4d55000001000000",21),
 "aiq_112h":("avengers_infinity_le","4149000001000000",47),
 "bm66_114h":("batman","4241000001000000",40),
 "godzilla_117":("godzilla_pro","5a49000001000000",64),
 "jpark_116h":("jurassic_park_le","4a52000001000000",90),
 "kkong_103h":("king_kong_le","534b000001000000",86),
 "mtlr_105h":("metallica_spike","4d45000001000000",24),
 "mando_145h":("mando_le","4d41000001000000",51),
 "rush_119h":("rush_le","5253000001000000",51),
 "beatles_129h":("beatles","4242000001000000",29),
 "gotg_115":("guardians","4752000001000000",10),
 "iron_118h":("iron_maiden_le","4d44000001000000",36),
 "aero_116":("aerosmith","4152000001000000",9),
 "bksor_119h":("sword_of_rage_le","534f000001000000",25),
 "dnd_111h":("dungeons_and_dragons_le","444e000001000000",42),
 "jb007_106h":("james_bond_le","424e000001000000",20),
 "jaws_102h":("jaws_le","4a57000001000000",94),
 "jw_102":("john_wick_pro","5743000001000000",26),
 "ff_106":("foo_fighters_pro","464f000001000000",80),
 "stle_113h":("stranger_things_le","5354000001000000",17),
 "uxm_098":("uncanny_xmen_pro","584d000000000000",20),
 "venom_107":("venom_pro","5645000001000000",48)}
EXPANSION_ROMS = ("aero_116","bksor_119h","dnd_111h","jb007_106h","jaws_102h","jw_102","ff_106","stle_113h","uxm_098","venom_107")
u32=lambda x:struct.pack("<I",x)
def record(slot,gen,reset,beatles=False,wide=False):
 size,offset,width,check=(88,80,4,84) if beatles else (96,72,8,88)
 if slot==0:return bytes(size)
 r=bytearray(size)
 r[0:4]=u32(slot+gen*100)
 r[32:35]=b"A B" if slot==1 else f"T{slot:02d}".encode()
 if slot<=5:
  if reset:gen=2;r[:4]=u32(slot+gen*100)
  value=0 if reset else 1000000*(6-slot)+gen
 else:value=100*slot+gen
 if wide and slot==1 and not reset:value=0xFEDCBA98 if beatles else 9876543210123
 r[offset:offset+width]=value.to_bytes(width,"little")
 r[check:check+2]=struct.pack("<H",~sum(r[:check])&0xffff)
 return bytes(r)
def nfi(sig,records):
 size=len(records[0])
 section=b"NMEM"+u32(12+size*len(records))+u32(0xEE0420DD)+u32(size)+u32(len(records))+b"".join(records)+b"SYNTHETIC-AUDIT-SENTINEL"
 b=bytearray(64);b[:4]=b"NFI2";b[4:8]=u32(56+len(section));b[8:16]=bytes.fromhex(sig)
 b[44:48]=b"NSEC";b[48:52]=u32(12+len(section));b[56:60]=u32(zlib.crc32(section))
 return bytes(b)+section
def mirror(records):
 out=bytearray(b"MAP0"+b"synthetic-metadata")
 for slot in range(1,len(records)):
  key=bytes.fromhex("a1ff129855ebf122c9a0c24a09448fee73173db4") if slot==1 else u32(slot)+b"synthetic-key!!!"
  assert len(key)==20
  out+=key+u32(slot)+records[slot]
 return bytes(out)+b"OTHER-VALUES"
def entry(path,b):
 name=path.encode("ascii");return b"\x01"+struct.pack("<H",len(name))+name+u32(len(b))+b
def make_spike2_container(rom,reset=False,wide=False):
 profile=PROFILES[rom]
 ns,sig,count=profile;body=bytearray(b"S1NV\x01")
 for gen in (1,2):
  records=[record(slot,gen,reset,ns=="beatles",wide) for slot in range(count)]
  mirrored=[bytes(len(r)) for r in records] if ns=="iron_maiden_le" and gen==1 else records
  for area,b in [("LKRAM",nfi(sig,records)),("NVM",mirror(mirrored)),("OTHER",b"SETTINGS"+bytes([gen]))]:
   path=f"/data/nv/{ns}/{area}/{gen:08d}";body+=entry(path,b)+entry(path+".crc32",u32(zlib.crc32(b)))
 return b"S1ST\x01"+u32(len(body))+body+b"TRAILER-SENTINEL"

def container(rom, variants, mirror_mode='match', mutate=None, extra=()):
    """Build test-only images with controllable corruption at distinct layers."""
    ns, sig, count = PROFILES[rom]
    wide = ns == 'beatles'
    body = bytearray(b'S1NV\x01')
    for gen, records in enumerate(variants, 1):
        raw = nfi(sig, records)
        path = f'/data/nv/{ns}/LKRAM/{gen:08d}'
        crc = u32(zlib.crc32(raw))
        if mutate and gen == len(variants):
            raw, crc = mutate(raw, crc)
        body += entry(path, raw) + entry(path + '.crc32', crc)
        if mirror_mode == 'missing':
            continue
        mirrored = variants[0] if mirror_mode == 'stale' else records
        data = mirror(mirrored)
        path = f'/data/nv/{ns}/NVM/{gen:08d}'
        crc = u32(zlib.crc32(data))
        if mirror_mode == 'corrupt':
            crc = b'\0' * 4
        body += entry(path, data) + entry(path + '.crc32', crc)
    for path, data in extra:
        body += entry(path, data)
    return b'S1ST\x01' + u32(len(body)) + body

def records_for(rom, gen=1):
    ns, _, count = PROFILES[rom]
    return [record(slot, gen, False, ns == 'beatles') for slot in range(count)]

def rewrite_nfi(raw, offset, change, nsec=True):
    b = bytearray(raw)
    b[offset:offset+len(change)] = change
    if nsec:
        b[56:60] = u32(zlib.crc32(b[64:]))
    return bytes(b), u32(zlib.crc32(b))

def replace_record(records, slot, name=None, value=None):
    r = bytearray(records[slot])
    score, width, check = (80, 4, 84) if len(r) == 88 else (72, 8, 88)
    if name is not None:
        r[32:score] = name.ljust(score-32, b'\0')
    if value is not None:
        r[score:score+width] = value.to_bytes(width, 'little')
    r[check:check+2] = struct.pack('<H', ~sum(r[:check]) & 0xffff)
    records[slot] = bytes(r)

class Spike2Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.rom = 'swars_131h'

    def write(self, blob, rom=None):
        p = self.root / ((rom or self.rom) + '.nv')
        p.write_bytes(blob)
        return p

    def read(self, blob, filename_rom=None, **kwargs):
        p = self.write(blob, filename_rom)
        before = hashlib.sha256(p.read_bytes()).digest()
        try:
            return pinread.read(p, **kwargs)
        finally:
            self.assertEqual(before, hashlib.sha256(p.read_bytes()).digest())

    def test_all_exact_roms_original_and_zero(self):
        self.assertEqual(len(pinread.NATIVE_ROMS), 91)
        self.assertEqual(set(PROFILES), set(pinread.SPIKE2_ROMS))
        self.assertEqual(len(PROFILES), 24)
        self.assertTrue(set(PROFILES) <= pinread.NATIVE_ROMS)
        for rom in PROFILES:
            for zero in (False, True):
                with self.subTest(rom=rom, zero=zero):
                    r = self.read(make_spike2_container(rom, zero), rom)
                    self.assertEqual(r['backend'], 'spike2')
                    self.assertEqual(r['generation'], 2)
                    self.assertEqual(r['valid_copies'], [1, 2])
                    self.assertEqual(r['record_size'], 88 if rom == 'beatles_129h' else 96)
                    self.assertEqual(r['record_count'], PROFILES[rom][2])
                    self.assertEqual([(x['slot'], x['initials'], x['score']) for x in r['rows']],
                                     [(s, 'A B' if s == 1 else f'T{s:02d}',
                                       0 if zero else 1000000*(6-s)+2) for s in range(1, 6)])

    def test_expansion_exact_revision_and_wrong_namespaces(self):
        for rom in EXPANSION_ROMS:
            with self.subTest(rom=rom):
                blob=make_spike2_container(rom)
                alias=rom[:-1] if rom.endswith('h') else rom+'h'
                with self.assertRaises(pinread.DecodeError):
                    self.read(blob, alias)
                with self.assertRaises(pinread.DecodeError):
                    self.read(blob, 'swars_131h')
                self.assertEqual(self.read(blob, 'renamed', rom=rom.upper())['rom'],rom)

    def test_expansion_corrupt_signature_and_count(self):
        for rom in EXPANSION_ROMS:
            rows=records_for(rom)
            for offset,value in ((8,b'XX'), (80,u32(len(rows)+1))):
                with self.subTest(rom=rom,offset=offset):
                    def mutate(b, crc):return rewrite_nfi(b,offset,value)
                    with self.assertRaises(pinread.DecodeError):
                        self.read(container(rom,[rows],mutate=mutate),rom)

    def test_expansion_history_preserves_zero_and_specialists_opaque(self):
        for rom in EXPANSION_ROMS:
            with self.subTest(rom=rom):
                old=records_for(rom)
                new=records_for(rom,2)
                for slot in range(1,6):
                    replace_record(new,slot,value=0)
                # Deliberately invalid text bytes in a checksum-valid, opaque
                # specialist record. It must never be treated as a ranked name.
                replace_record(new,6,name=b'\xff\xfe')
                blob=container(rom,[old,new])
                r=self.read(blob,rom)
                self.assertEqual(r['generation'],2)
                self.assertEqual([x['score'] for x in r['rows']],[0]*5)
                self.assertEqual(len(r['rows']),5)
                self.assertEqual(len(r['copy_history']),2)
                self.assertEqual(self.read(blob,rom,copy='00000001')['rows'][0]['score'],5000001)

    def test_expansion_cli_original_and_zero(self):
        cli=[sys.executable,'-B',str(Path(pinread.__file__).resolve())]
        for rom in EXPANSION_ROMS:
            for zero in (False,True):
                with self.subTest(rom=rom,zero=zero):
                    path=self.write(make_spike2_container(rom,zero),rom)
                    before=hashlib.sha256(path.read_bytes()).digest()
                    args=[*cli,rom,'--nvram-dir',str(self.root),'--json','--history','--all']
                    j=subprocess.run(args,capture_output=True,text=True)
                    self.assertEqual(j.returncode,0,j.stderr)
                    actual=json.loads(j.stdout)
                    self.assertEqual(actual['rows'],pinread.read(path)['rows'])
                    self.assertEqual(len(actual['copy_history']),2)
                    result=subprocess.run([*cli,str(path),'--all'],capture_output=True,text=True)
                    self.assertEqual(result.returncode,0,result.stderr)
                    self.assertEqual(result.stdout.strip(),pinread.render(pinread.read(path),True).strip())
                    self.assertEqual(hashlib.sha256(path.read_bytes()).digest(),before)

    def test_unsigned_beatles_and_wide_standard(self):
        r = self.read(make_spike2_container('beatles_129h', wide=True), 'beatles_129h')
        self.assertEqual(r['rows'][0]['score'], 0xFEDCBA98)
        rows = records_for(self.rom)
        replace_record(rows, 1, value=9876543210123)
        self.assertEqual(self.read(container(self.rom, [rows]))['rows'][0]['score'], 9876543210123)

    def test_empty_latest_not_fallback(self):
        rows = records_for(self.rom)
        result = self.read(container(self.rom, [rows, [bytes(96)] * len(rows)]))
        self.assertEqual(result['generation'], 2)
        self.assertEqual(result['rows'], [])
        self.assertEqual(pinread.render(result), 'NO IDENTIFIED HIGH SCORES')

    def test_names_and_opaque_specialist(self):
        rows = records_for(self.rom)
        replace_record(rows, 1, name=b'  LONG PLAYER NAME  ')
        replace_record(rows, 2, name=b'')
        replace_record(rows, 6, name=b'\xff\xfe')
        r = self.read(container(self.rom,[rows]))
        self.assertEqual(r['rows'][0]['initials'], 'LONG PLAYER NAME')
        self.assertEqual(r['rows'][1]['initials'], '')
        self.assertEqual(len(r['rows']), 5)

    def test_bad_rank_name_and_signed_overflow_fallback(self):
        for argument in (dict(name=b'\x01'), dict(value=1<<63)):
            rows = records_for(self.rom, 2)
            replace_record(rows, 2, **argument)
            result = self.read(container(self.rom,[records_for(self.rom), rows]))
            self.assertEqual(result['generation'],1)
            self.assertTrue(any('WARNING: Newer' in w for w in result['warnings']))

    def test_layers_corruption_and_fallback(self):
        good = records_for(self.rom)
        new = records_for(self.rom, 2)
        mutations = [
            ('outer', lambda blob, crc: (blob, b'\0'*4), 'Embedded CRC32'),
            ('nsec', lambda blob, crc: rewrite_nfi(blob, 90, b'\xff', False), 'NSEC CRC32'),
            ('record', lambda blob, crc: rewrite_nfi(blob, 84 + 6*96, b'\xff'), 'score checksum'),
            ('signature', lambda blob, crc: rewrite_nfi(blob, 8, b'XX'), 'signature'),
            ('dimensions', lambda blob, crc: rewrite_nfi(blob, 76, u32(88)), 'dimensions'),
            ('reserved', lambda blob, crc: rewrite_nfi(blob, 84, b'\xff'), 'reserved slot'),
            ('duplicate', lambda blob, crc: rewrite_nfi(blob, 84, b'NMEM'+u32(0)+u32(0xEE0420DD)), 'one SPIKE-2 score block'),
        ]
        for label, mutate, message in mutations:
            with self.subTest(label=label):
                r = self.read(container(self.rom,[good,new], mutate=mutate))
                self.assertEqual(r['generation'],1)
                self.assertIn(message, r['copy_history'][1]['error'])
                with self.assertRaisesRegex(pinread.DecodeError, message):
                    self.read(container(self.rom,[new], mutate=mutate))

    def test_mirror_is_diagnostic(self):
        for mode in ('missing', 'stale', 'corrupt'):
            with self.subTest(mode=mode):
                r = self.read(container(self.rom,[records_for(self.rom),records_for(self.rom,2)],mode))
                self.assertEqual(r['generation'],2)
                self.assertTrue(any(w.startswith('WARNING:') and 'mirror' in w for w in r['warnings']))
        with self.assertRaisesRegex(pinread.DecodeError,'no generations'):
            self.read(container(self.rom,[],extra=[('/data/nv/star_wars_le/NVM/00000001', b'MAP0')]))

    def test_namespace_and_exact_override(self):
        blob = make_spike2_container('gotg_115')
        with self.assertRaises(pinread.DecodeError):
            self.read(blob, 'gotg_115h')
        with self.assertRaises(pinread.DecodeError):
            self.read(blob, 'swars_131h')
        self.assertEqual(self.read(blob, 'renamed', rom='GOTG_115')['rom'], 'gotg_115')
        rows = records_for(self.rom)
        with self.assertRaisesRegex(pinread.DecodeError, 'namespace'):
            self.read(container(self.rom,[rows],extra=[('/data/nv/other/LKRAM/00000001', b'bad')]))
        with self.assertRaisesRegex(pinread.DecodeError, 'Duplicate'):
            self.read(container(self.rom,[rows],extra=[('/data/nv/star_wars_le/LKRAM/00000001', b'bad')]))

    def test_explicit_history_and_missing_copy(self):
        blob = make_spike2_container(self.rom)
        r = self.read(blob, copy='00000001')
        self.assertEqual(r['generation'],1)
        self.assertEqual(r['rows'][0]['score'],5000001)
        self.assertEqual(r['selection'],'explicit')
        self.assertFalse(any('mirror' in w for w in r['warnings']))
        with self.assertRaisesRegex(pinread.DecodeError,'Requested copy not found'):
            self.read(blob, copy='00000003')

    def test_cli_compatibility(self):
        p = self.write(make_spike2_container(self.rom))
        cli = [sys.executable,'-B',str(Path(pinread.__file__).resolve())]
        def run(*args):
            return subprocess.run([*cli,*map(str,args)],capture_output=True,text=True)
        expected = ('GRAND CHAMPION\nA B     5,000,002\n\nHIGHEST SCORES\n'
                    '1) T02     4,000,002\n2) T03     3,000,002\n'
                    '3) T04     2,000,002\n4) T05     1,000,002')
        text_result = run(p,'--all')
        self.assertEqual(text_result.returncode,0)
        self.assertEqual(text_result.stdout.strip(),expected)
        j = run(p,'--json','--history','--all')
        self.assertEqual(j.returncode,0)
        result = json.loads(j.stdout)
        self.assertEqual(len(result['rows']),5)
        for generation in result['copy_history']:
            self.assertEqual(len(generation['rows']),5)
        self.assertEqual(run(self.rom,'--nvram-dir',self.root).stdout.strip(),expected)
        self.assertEqual(run(self.root).returncode,0)
        p.write_bytes(container(self.rom,[records_for(self.rom)],'missing'))
        self.assertIn('WARNING:',run(p).stderr)
        self.assertNotIn('WARNING:',run(p).stdout)

if __name__ == '__main__':
    unittest.main()
