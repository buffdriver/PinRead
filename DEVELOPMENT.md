# Development baseline

Reference decoder version: 0.6.3. The original private release is tagged at commit `82d39cdcaa5ba79c9fc2fe2d1a973cdb611e292b`. Public distribution preparation includes documentation and packaging-notice improvements; a fresh Windows build and package review are required before publishing a revised binary.

## Verified capabilities and limits

- SPIKE-1: S1ST/S1NV container and embedded LKRAM parsing; validate CRC32 and record checksums. Select the newest valid numbered generation, warning if an older generation is used. Generation wraparound and championship labels outside the mapped games remain unverified. Development: KISS LE (`kiss15_141h`) slots 6–9 identify City Combo, Heaven's on Fire, KISS Army and Rock City championships. Display captures and controlled operator/gameplay evidence corroborate the LE labels and combo-count semantics. The pinned upstream KISS Pro (`kiss15_141`) fixture has the same 40-byte, ten-slot layout and identical factory initials/values, with the NMEM block 72 bytes earlier; the same labels are enabled for Pro. On December 7, 2026, a Pro attract-mode capture independently confirmed all five ranked scores and four championship labels, initials, values and display order against an unchanged, checksummed factory-value NVRAM. Non-default Pro championship values have not yet been independently display-validated. Ghostbusters Pro and LE (`gbust_117`, `gbust_117h`) share a 40-byte, 15-slot layout with nine championships in slots 6–14. Both attract-mode captures corroborate seven labels. A controlled LE operator adjustment and subsequent score reset independently identify Midnight Madness and God Mode in the two remaining slots, and confirm Loopin Supers counts rather than points. Pro has the same championship layout and matching factory records; its two non-displayed labels are inferred from the LE reset evidence, not independently reset-tested. Game of Thrones Pro and LE (`got_137`, `got_137h`) share a 40-byte, 18-slot layout containing twelve point-based championships. The NMEM block offsets differ by 264 bytes. Both editions' attract-mode captures corroborate eleven labels and presentation order; the LE operator adjustment and score reset identify slot 17 as Midnight Madness. Pro has matching factory championship records, so Midnight Madness is inferred for Pro from the LE evidence, not independently reset-tested. Text output, including history, presents slots 6, 7, 8, 10, 9, 12, 11, 13, 14, 15, 16, 17, appending the unobserved Midnight Madness card by convention. JSON retains physical order and original slot numbers. The mapping requires the exact ROM, matching embedded namespace and expected record dimensions. Operator reset data is not read or modified by this feature.
- SAM: exact-ROM, checksum-validated 32- and 64-bit ranked records. Some ROMs additionally have named special championships. acd_170hc remains provisional.
- Legacy: 23 exact-ROM BCD layouts and three named score cards (pmv112, punchy, wrldtou2). Validate observed field encodings and file lengths; undocumented checksums are not claimed.
- Dracula: five-byte BCD GC score validated against the mapped score before correcting initials.
- Spider-Man Vault Edition: two verified layouts for smanve_100, unique valid ranked-table selection, known mode counters; smanve_101 and smanve_101c fixed observed layout.
- Metallica, Pirates, Walking Dead and Transformers: named championships; preserve separate faction rankings, units, names-only fields, and validated counter encodings.
- AFM: checksum-validated ranked records, known achievements, timestamp and buy-in scores.
- Other ROMs: optional external Pinball Memory Maps parser and maps. Keep its revision separate from the reader.

## Integration evidence

On December 2, 2026, the maintainer demonstrated Ghostbusters score extraction and graphical score-card generation in VPin-Studio using experimental external-reader substitution. On December 3, PinRead's research was incorporated into Syd711's native Java [java-pinmame-nvmaps](https://github.com/syd711/java-pinmame-nvmaps) library (commit `72b4c63ed3c717656203c1f47cc3b69ca0efd64f`). Subsequent VPin-Studio prerelease testing succeeded for five SPIKE-1 ROMs. Clean Whoa Nellie factory and played samples confirmed the existing record layout and save-generation selection; the maintainer confirmed the Studio results. These findings do not constitute exhaustive validation or a claim that the integration has shipped in a stable Studio release. Manual external-reader substitution is no longer the recommended integration path.

## Validation and release preparation

The new SAM decoder was checked on 34 snapshots (450 checksum-valid records, not 450 independently display-confirmed values). The 34-ROM capture batch produced 33 usable captures. Before/after evidence confirmed that Spider-Man can relocate its score table and change stored scores during emulation. Private evidence and prior research history are retained outside this release tree.

The release suite retains synthetic decoder, format and CLI tests. Historical comparison tools and private sample-specific tests are preserved in the maintainer's historical archive, not distributed. The new build script runs synthetic tests, packages a Windows console executable, checks its native and optional upstream inventory, exercises a synthetic SPIKE save, and, for a configured upstream build, verifies decoding against a local upstream smoke sample. No sample data is included in the distribution. The original private Windows package records successful synthetic, frozen-inventory and source/frozen smoke checks. The revised distribution build has not yet completed Windows acceptance.

## Open work

- More SPIKE and SAM championship labels, integrity checks and alternative layouts.
- Generic upstream counters and repeat handling, with verified semantics; reset adjustment and validation integration.
- Further capture review, Star Light segment-display research and zero-only Bushido validation.
- Collaborative contributions to mapping projects where licensing permits; preserve the Python reference implementation alongside native Java integration.
- Continue VPin-Studio integration validation across supported ROMs; preserve ordinary score sources and unrelated competition features.

See RESEARCH.md for methodology. Keep private research evidence outside Git.

### Additional SPIKE-1 layouts (December 7, 2026)

Primus `primus_103`: namespace `primus`, LKRAM NFI2 length 3820, NMEM at 0x0d94, stride 32, count 6; all five ranks matched the factory DMD. No additional populated championship record was identified. Existing LKRAM generation and integrity logic is unchanged.

WrestleMania Pro `wwe_135`: exact embedded prefix `/data/wwe-g1-1.35.0.r.` and 12044-byte file length. The observed revisions 2 and 3 use a 32-bit little-endian complement of the sum of preceding bytes as the final four-byte checksum. Logical slots 1–6 correspond to embedded offsets 0x0d24, 0x0d04, 0x0ce4, 0x0cc4, 0x0ca4, 0x0c84 (ranked GC through fourth place and Combo Champion). Each record has 24-byte printable ASCII name, LE uint32 value and the existing 16-bit complement checksum; remaining two bytes observed zero. Factory ranked values match the DMD; the controlled operator reset confirms the sixth record is Combo Champion and that a newer revision may hold lower scores. The capture retained revision 3 and removed revision 2. Select highest numeric valid revision with explicit historical-copy option and stale-score warning on fallback. Revision numbers are bounded to eight digits, duplicate numeric revisions and mixed LKRAM/WrestleMania saves rejected. Wraparound and live gameplay remain unverified; corruption fallback is synthetic evidence. The maintainer reports LE is not operational in PinMAME; no LE decoder is enabled. Operator adjustment decoding/writing is outside scope. No private snapshots in Git.
