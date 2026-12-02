# PinRead development guidance

PinRead is a human-directed, AI-assisted, MIT-licensed, read-only Python 3.9+ NVRAM reader. Preserve its documented compatibility interface and the maintainer's release acceptance process.

- Never modify original NVRAM or upstream maps. Use temporary copies for emulator experiments and tests.
- Preserve CLI options, including -v, -lr, bare ROM names and explicit files. Normal score output goes to stdout; diagnostics to stderr. Preserve native and legacy configuration lookup.
- Return known rankings, achievements, units and named lists. Do not invent missing values or labels. Use evidence from actual saves and displays; do not infer validity from initialized values alone.
- Default text follows established consumer expectations, including headings, grouping, spacing and order. Ask the maintainer when presentation is ambiguous. Test formatting separately from numerical correctness.
- Preserve SPIKE filesystem, CRC and generation selection; validate known SAM layouts and avoid speculative cross-ROM inference.
- Credit upstream contributors and respect third-party licenses. Keep private saves, reference reports, correspondence, historical research tools and comparative audits outside the distributed Git repository. Use synthetic regression tests in Git.
- Distinguish factory defaults, operator-configured reset thresholds, active scores and verified mirrors. Hash before/after emulation copies. Do not assume that a checksum establishes record semantics.
- Run py -3 -B -m unittest -v on Windows (python3 on other systems). Report actual tests and distinguish module checks, real fixture tests, packaged CLI checks and end-to-end host testing.
- Release builds must include generated native and configured support inventories, dependency provenance, documentation, license notices and SHA-256 hashes. Do not publish, merge, tag or declare acceptance without the maintainer's approval.

See DEVELOPMENT.md, RESEARCH.md and USAGE.md.
