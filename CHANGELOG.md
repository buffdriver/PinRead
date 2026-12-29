# Changelog

## 0.6.4 — Development candidate (not yet released)

- Add native exact-ROM SPIKE-2 ranked-score decoding for 14 revisions, including The Beatles' distinct record format.
- Validate container, namespace, signature, dimensions, CRCs and record checksums; select the newest independently valid LKRAM, warn on fallback or mirror disagreement.
- Preserve ranked initials and zero scores as stored; specialist championships remain opaque.
- Preserve the read-only CLI and existing native/optional upstream decoders.
- Native inventory increases from 67 to 81; add synthetic regression and Windows frozen-smoke tests for both SPIKE-2 layouts.
- Local Python/Java parity completed; Windows executable build and acceptance pending.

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
