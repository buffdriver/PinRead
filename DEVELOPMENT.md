# Development baseline

Reference decoder version: 0.6.3. The original private release is tagged at commit `82d39cdcaa5ba79c9fc2fe2d1a973cdb611e292b`. Public distribution preparation includes documentation and packaging-notice improvements; a fresh Windows build and package review are required before publishing a revised binary.

## 0.6.4 development candidate (December 29, 2026)

The source baseline is public main commit `3d65028680b2af7467374b57436c54081ab2c2c6` (v0.6.3 distribution). SPIKE-2 ranked decoding follows merged Java Maps PR #8, commit `92d4c69571cae9163f173655450adcdf19c42a8b`, with exact ROM/namespace/NFI2 signature/count/stride profiles. Thirteen revisions use 96-byte records; Beatles uses 88-byte unsigned 32-bit scores. Both are read-only. Zero remains zero, empty remains empty, and specialist records are checked but not interpreted. The standalone history/copy interface is retained.

Local validation: 56 original tests before changes; 66 total tests after changes on Python 3.12. Python 3.9 syntax checked, not runtime tested. All 14 profiles matched the merged Java decoder for 56 archived/prepared images (42 actual cabinet captures and 14 prepared zero-before images) and 29 synthetic fixtures, 425 ranked rows total; SHA-256 unchanged for all 85 images. Java parity used the locally compiled merged decoder core on Java 21 with dependency shims, not a newly published dependency or a full Maven run. No private image or score is distributed. Native count: 81, previously 67. Windows build and cabinet acceptance remain pending; v0.6.3 remains the release fallback. The Windows build adds frozen source/executable parity for both SPIKE-2 layouts and retains existing packaging/notice checks.

## Verified capabilities and limits

- SPIKE-1: S1ST/S1NV container and embedded LKRAM parsing; validate CRC32 and record checksums. Select the newest valid numbered generation, warning if an older generation is used. Generation wraparound and unknown championship labels remain unverified.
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
