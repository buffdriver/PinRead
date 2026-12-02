# Research tools and evidence management

The runtime reader never requires an emulator, OCR, ROM files or the private research collection. The following utilities are maintained separately in the project working directory.

## Layout and capture

Keep PinRead, nvram, nvram_factory, nvram_reset, independent NVRAM samples, py-pinmame-nvmaps, PinMAME_CLI, the ROM library and pinread_research_0.3 as siblings. Keep personal data and reports out of Git.

From the project root, with the research toolkit and DMD Capture v1.0 installed:

```powershell
py -3 .\pinread_research_0.3\upstream_evidence.py --upstream .\py-pinmame-nvmaps --catalog --output .\upstream_capabilities.json
py -3 .\pinread_research_0.3\dmd_capture.py --list .\pinread_research_0.3\dmd_capture_priority.txt --limit 1
py -3 .\pinread_research_0.3\dmd_capture.py --list .\pinread_research_0.3\dmd_capture_priority.txt
```

Each capture ZIP contains raw frames, before/after saves, configuration, log and manifest. The master dmd_captures folder includes a persistent JSONL journal and failed captures. A validated ZIP is required before deleting temporary data. Inspect exit codes, frames, hashes and timeout state; stderr keyboard sharing warnings alone are nonfatal. Zip the entire master folder for private analysis. Use --force only to intentionally recapture; --accelerate is experimental for display capture.

The frame reviewer reconstructs raw DMD pixels, deduplicates images and preserves the timeline. OCR and automatic category pairing are not yet validated. For Dracula and other animated backgrounds, long-duration filtering misses readable foreground text. Preserve temporal context. Segment display capture and scripted operator menus are pending.

## Research evidence rules

An active score, configurable reset threshold, factory default and mirrored score are different concepts. Never infer a mirror just because two values agree. Use exact ROM identity, file lengths, platform layout, raw field encoding, documented validation, changed samples, and game displays as independent evidence. A checksum establishes data integrity, not semantic labels. Equal initialized achievements may be ambiguous even when every checksum passes.

Do not change upstream dependency in place. Record the map and parser revisions and run a parallel audit before adopting new schema capabilities. Upstream defaults are metadata, not values read from NVRAM. Preserve counter units, timestamps, named lists and names-only records; avoid forcing them into numerical rank tables.

Maintain private catalog and score-card tracking separately from release notes. Count unique ROM names, tested snapshots and records separately. Report archived evidence and fresh execution separately.

## Interface validation

Capture data is evidence of actual scores, initials and achievement meaning. Default text follows the established consuming application's interface, including headings and grouped tables. Maintain separate synthetic text snapshots and value checks; ask the owner about ambiguous game-specific presentation. The private reference archive is not part of Git.
