# PinRead historical milestone — upstream Java integration

**Recorded:** December 3, 2026  
**Status:** Verified against GitHub commit, source files and CI run; library-level integration.

## Immutable upstream reference

- Repository: `syd711/java-pinmame-nvmaps`
- Commit: `72b4c63ed3c717656203c1f47cc3b69ca0efd64f`
- Commit message: `1.0.1`
- Timestamp: 2026-12-03 19:04:29 UTC (13:04:29 CST)
- Permanent commit URL: https://github.com/syd711/java-pinmame-nvmaps/commit/72b4c63ed3c717656203c1f47cc3b69ca0efd64f
- Comparison commit (December 2): `4f88a81c9a4db2dcf2bbf2f35be7f65c6271cea4`
- GitHub Actions Build #38: completed successfully — https://github.com/syd711/java-pinmame-nvmaps/actions/runs/47180965710

## Significance

This commit marks the verified historical point at which PinRead's research entered Syd711's Java NVRAM parsing library. It introduces native Java SPIKE-1 decoding ported from PinRead 0.6.3, additional memory maps, fixtures, regression tests, and explicit MIT-license attribution. The upstream README identifies PinRead as a source of code and data and links to https://github.com/buffdriver/PinRead.

## Verified integration scope

- `src/main/java/net/nvrams/mapping/spike/SpikeParser.java`: native SPIKE-1 decoder, explicitly attributed to PinRead 0.6.3; validates CRC32 and per-record checksums, selects the newest valid numbered save generation, and falls back to an older valid generation if necessary.
- Eight supported SPIKE-1 ROMs, with NVRAM fixtures and expected score files: `gbust_117`, `gbust_117h`, `got_137`, `got_137h`, `kiss15_141`, `kiss15_141h`, `pabst_101`, `wnbjm_155`.
- `resources/pinread/index.json`: 23 ROM identifiers referencing 14 distinct map files.
- `resources/pinread/LICENSE` and `resources/pinread/README.md`: included in the commit.
- `src/test/java/net/nvrams/mapping/PinReadMapsTest.java` and `src/test/java/net/nvrams/mapping/spike/SpikeParserTest.java`: dedicated tests.
- CI success verified from the GitHub Actions push run associated with the exact commit. Tests were not independently rerun when preparing this record.

## Project direction

PinRead v0.6.3 remains the validated Python reference implementation; native Java integration is the intended production direction for VPin-Studio. This record establishes library-level integration and does not assert that the code has already shipped in a VPin-Studio release. The upstream commit is not the PinRead release commit and should not be used as a tag target in the PinRead repository.

## Preservation

Retain this record with the private development baseline and independent research archive. Do not rewrite either repository's history to record this milestone. An optional local archival clone of the upstream repository can preserve the exact commit independently of the remote repository. Any public documentation update should be separately reviewed before publication.
