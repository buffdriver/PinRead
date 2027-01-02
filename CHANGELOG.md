# Changelog

## 0.6.6 — Development candidate (not released)

- Add four independently cabinet-validated SPIKE-2 profiles: ff_106, stle_113h, uxm_098, venom_107.
- Native inventory increases from 87 to 91 (24 exact SPIKE-2 ROM revisions).
- Preserve the existing decoder and CLI; add original/zero synthetic regression and frozen build coverage for all 24.

## 0.6.5 — Native SPIKE-2 expansion

- Add six cabinet-validated exact SPIKE-2 ROM revisions: aero_116, bksor_119h,
  dnd_111h, jb007_106h, jaws_102h and jw_102.
- Native inventory increases from 81 to 87 (20 SPIKE-2 revisions). Existing
  decoder algorithms, score output, zero handling and read-only CLI are unchanged.
- Add synthetic exact-revision, corruption, history and CLI tests, plus
  Windows frozen source/executable checks for all 20 SPIKE-2 profiles.
- This standalone reader does not reset scores or decode specialist records.
  Native Windows executable build and cabinet acceptance completed.

## 0.6.4 — Native Stern SPIKE-2 ranked scores

- Add native exact-ROM SPIKE-2 ranked-score decoding for 14 revisions, including The Beatles' distinct record format.
- Validate container, namespace, signature, dimensions, CRCs and record checksums; select the newest independently valid LKRAM, warn on fallback or mirror disagreement.
- Preserve ranked initials and zero scores as stored; specialist championships remain opaque.
- Preserve the read-only CLI and existing native/optional upstream decoders.
- Native inventory increases from 67 to 81; add synthetic regression and Windows frozen-smoke tests for both SPIKE-2 layouts.
- Local Python/Java parity and native-only Windows executable/cabinet acceptance completed.

## 0.6.3 — Initial public source release

- Native Stern SPIKE-1, selected Stern SAM and legacy score decoding.
- Checksum-aware selection of observed SPIKE save generations and supported SAM layouts.
- Game-specific rankings, achievements and text formatting; JSON output.
- Optional external Pinball Memory Maps integration.
- Read-only INI configuration and Windows console executable packaging support.
- Generated ROM inventories and integrity hashes.
- PinRead research incorporated into Syd711's native Java NVRAM parsing library on December 3, 2026.
- Successful VPin-Studio prerelease validation, including five SPIKE-1 ROMs.

PinRead remains an independent reference implementation and research platform. Supported ROM definitions do not imply exhaustive validation of all game revisions, score categories or NVRAM states.

The original private v0.6.3 tag is retained as an immutable reference. Subsequent documentation and distribution-notice improvements do not change its decoder code. See DEVELOPMENT.md for current validation and release status.
