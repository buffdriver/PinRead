# Changelog

## Unreleased

- Extract the dependency-free, MIT-licensed SPIKE-1 decoder to `spike_decoder.py`, retaining the existing PinRead API and CLI. Add provisional Transformers The Pin (`tfcp_1018`) five-rank ELG bridge EEPROM support, with explicit unverified-checksum diagnostics and synthetic regression tests. No other ELG ROMs enabled.

- Add Primus (`primus_103`) ranked scores through the existing LKRAM decoder, and WrestleMania Pro (`wwe_135`) ranked scores and Combo Champion through an exact-version alternative save decoder. Validate both the additive file checksum and individual record checksums; select the highest numbered valid revision, warn on fallback, and support history and explicit copy selection. WrestleMania factory display and controlled operator reset validation completed; live gameplay validation pending.

- Decode and display four KISS SPIKE-1 championships (City Combo, Heaven's on Fire, KISS Army and Rock City) for `kiss15_141h` and `kiss15_141`. Both editions are corroborated by attract-mode displays; Pro validation used factory-value records.
- Decode nine Ghostbusters SPIKE-1 championships for `gbust_117` and `gbust_117h`, including quantity-based Loopin Supers. Both editions' display captures and a controlled LE score-reset experiment support the mapping.
- Decode twelve Game of Thrones championships for `got_137` and `got_137h`; use observed DMD presentation order in text and text history, with Midnight Madness appended. Preserve physical slot order in JSON.
- Preserve raw values and checksums, format combo counts separately from points, and expose identified championships in JSON and save history. Unknown records remain diagnostic-only.

- Fix SPIKE text rendering when optional source metadata is absent; preserve physical record order in that case.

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
