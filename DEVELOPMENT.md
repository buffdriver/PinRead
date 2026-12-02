# Development baseline

Initial private release target: 0.6.3. Release preparation is underway; Windows build and acceptance must be completed before tagging.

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

On December 2, 2026, the maintainer built a Windows executable and successfully demonstrated Ghostbusters score extraction and graphical score-card generation in VPin-Studio. This was an experimental substitution using the host's existing external reader interface, not a supported production installation. Startup resource synchronization and cached support inventory complicate substitution. Game of Thrones remains blocked in Studio by the existing VPReg scoring path according to the maintainer. A user-selectable scoring source and/or separate reader backend are potential collaboration topics.

## Validation and release preparation

The new SAM decoder was checked on 34 snapshots (450 checksum-valid records, not 450 independently display-confirmed values). The 34-ROM capture batch produced 33 usable captures. Before/after evidence confirmed that Spider-Man can relocate its score table and change stored scores during emulation. Private evidence and prior research history are retained outside this release tree.

The release suite retains synthetic decoder, format and CLI tests. Historical comparison tools and private sample-specific tests are preserved in the maintainer's historical archive, not distributed. The new build script runs synthetic tests, packages a Windows console executable, checks its native and optional upstream inventory, exercises a synthetic SPIKE save, and, for a configured upstream build, verifies decoding against a local upstream smoke sample. No sample data is included in the distribution. Final packaged and Windows tests are pending.

## Open work

- More SPIKE and SAM championship labels, integrity checks and alternative layouts.
- Generic upstream counters and repeat handling, with verified semantics; reset adjustment and validation integration.
- Further capture review, Star Light segment-display research and zero-only Bushido validation.
- Collaborative contributions to mapping projects where licensing permits; no commitment to a particular host integration architecture.
- Supported deployment in VPin-Studio; preserve ordinary score sources and unrelated competition features.

See RESEARCH.md for methodology. Keep private research evidence outside Git.
