# Development baseline

Reference decoder version: 0.6.3. The original private release is tagged at commit `82d39cdcaa5ba79c9fc2fe2d1a973cdb611e292b`. Public distribution preparation includes documentation and packaging-notice improvements; a fresh Windows build and package review are required before publishing a revised binary.

## 0.6.4 development candidate (December 29, 2026)

The source baseline is public main commit `3d65028680b2af7467374b57436c54081ab2c2c6` (v0.6.3 distribution). SPIKE-2 ranked decoding follows merged Java Maps PR #8, commit `92d4c69571cae9163f173655450adcdf19c42a8b`, with exact ROM/namespace/NFI2 signature/count/stride profiles. Thirteen revisions use 96-byte records; Beatles uses 88-byte unsigned 32-bit scores. Both are read-only. Zero remains zero, empty remains empty, and specialist records are checked but not interpreted. The standalone history/copy interface is retained.

Local validation: 56 original tests before changes; 66 total tests after changes on Python 3.12. Python 3.9 syntax checked, not runtime tested. All 14 profiles matched the merged Java decoder for 56 archived/prepared images (42 actual cabinet captures and 14 prepared zero-before images) and 29 synthetic fixtures, 425 ranked rows total; SHA-256 unchanged for all 85 images. Java parity used the locally compiled merged decoder core on Java 21 with dependency shims, not a newly published dependency or a full Maven run. No private image or score is distributed. Native count: 81, previously 67. The native-only Windows build and cabinet acceptance subsequently passed for the reviewed v0.6.4 source tree; v0.6.4 is the fallback for the independent v0.6.5 candidate. A configured upstream build was not part of that acceptance. The Windows build adds frozen source/executable parity for both SPIKE-2 layouts and retains existing packaging/notice checks.

## 0.6.6 development candidate (January 1, 2027)

Source baseline: public PinRead main commit `71d8c595d1e2de61bd9da496a1ed183f2e9e731f`, tree `5988865f789f4a5330ed71597ff5bb205ff18c31` (accepted v0.6.5). Four new cabinet-validated exact ROM revisions use the existing standard 96-byte layout without decoder changes: Foo Fighters, Stranger Things, Uncanny X-Men and Venom. Native inventory: 91, including 24 exact SPIKE-2 profiles. Windows build coverage includes populated and zero-ranked cases for every profile. Local validation: 70 synthetic/regression tests on Python 3.12; Python 3.9 syntax checked. Full JSON history, text and diagnostics identical to v0.6.5 for 92 archived/prepared image instances; 24 new image instances and 420 historical ranked rows matched the independent research decoder and recorded results. In all, 580 latest ranked rows across 116 image instances matched; input hashes unchanged. Source-as-executable build-smoke helper passed 48 SPIKE-2 cases and one SPIKE-1 control. Windows frozen executable and cabinet acceptance are pending for this candidate.

## 0.6.5 development candidate (December 31, 2026)

Independent source baseline: public PinRead main commit `ab7e39f027925f9fd12909c721e2e4cc5411b44c`, reviewed v0.6.4 tree `3cbbeb992df7556e5e80a5ff8b3ba196273765e7`. Six independently cabinet-validated exact ROM revisions (Aerosmith, Black Knight Sword of Rage, Dungeons & Dragons, James Bond 007, Jaws, John Wick) use the existing 96-byte ranked-record decoder without changes to its decoding algorithm. Native inventory: 87, including 20 SPIKE-2 revisions. Reading zero-valued scores retains initials; standalone reset and specialist interpretation remain out of scope. The prior 14-ROM Java reference is unchanged; the six additions have not been submitted to Java Maps or Studio.

Local validation: 70 synthetic/regression tests on Python 3.12; Python 3.9 syntax checked, not runtime tested. All 56 original-14 archived/prepared images gave identical JSON history, text and stderr to v0.6.4. The 36 new-ROM image instances matched the independent cabinet research decoder and recorded results, including 620 historical ranked rows checked through explicit copy selection. Across all 92 image instances (including repeated game-before snapshots), 460 latest ranked rows were compared and input hashes remained unchanged. Private evidence is not distributed. Windows build smoke coverage is extended to populated and zero-ranked synthetic fixtures for each of the 20 exact ROMs, with a retained SPIKE-1 control. Windows native executable build and cabinet acceptance subsequently passed for v0.6.5; it is the fallback for this candidate.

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

The release suite retains synthetic decoder, format and CLI tests. Historical comparison tools and private sample-specific tests are preserved in the maintainer's historical archive, not distributed. The new build script runs synthetic tests, packages a Windows console executable, checks its native and optional upstream inventory, exercises a synthetic SPIKE save, and, for a configured upstream build, verifies decoding against a local upstream smoke sample. No sample data is included in the distribution. The original private Windows package records successful synthetic, frozen-inventory and source/frozen smoke checks. The native-only v0.6.4 distribution completed Windows acceptance; v0.6.5 subsequently completed native Windows build and cabinet acceptance; v0.6.6 acceptance is pending.

## Open work

- More SPIKE and SAM championship labels, integrity checks and alternative layouts.
- Generic upstream counters and repeat handling, with verified semantics; reset adjustment and validation integration.
- Further capture review, Star Light segment-display research and zero-only Bushido validation.
- Collaborative contributions to mapping projects where licensing permits; preserve the Python reference implementation alongside native Java integration.
- Continue VPin-Studio integration validation across supported ROMs; preserve ordinary score sources and unrelated competition features.

See RESEARCH.md for methodology. Keep private research evidence outside Git.
