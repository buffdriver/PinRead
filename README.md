# PinRead

PinRead is a read-only utility for extracting high scores and achievement records from PinMAME NVRAM files.

## Project goals

- Provide accurate and comprehensive extraction of stored pinball scores.
- Support existing and emerging pinball emulation platforms.
- Preserve game-specific score categories, rankings and achievements.
- Facilitate integration with virtual pinball applications.
- Contribute validated research to the virtual pinball development community.

## Current capabilities

- Native Stern SPIKE-1 decoding, including embedded filesystem parsing, save-generation selection and checksum validation.
- Native decoding of selected Stern SAM and legacy NVRAM layouts.
- Optional integration with the Pinball Memory Maps project.
- Game-specific score cards, human-readable text and structured JSON.
- Read-only operation without a running emulator.
- Windows console executable deployment.
- Initial end-to-end SPIKE-1 score extraction and score-card generation in VPin-Studio, demonstrated with Ghostbusters.

## Development

PinRead is a human-directed, AI-assisted development project. The maintainer provides project direction, requirements, experimental data and Windows cabinet testing. OpenAI ChatGPT has contributed substantially to research, implementation, testing and documentation.

Validation uses synthetic regression tests, independent NVRAM samples and game-display captures. A ROM definition in the support inventory does not imply that every version, state or achievement has been independently validated.

## Acknowledgments

PinRead acknowledges Tom Collins and contributors to the [Pinball Memory Maps project](https://github.com/tomlogic/pinball-memory-maps), and the wider virtual pinball development community.

Special thanks to Discord community members **Gorgatron** for providing independent NVRAM samples for validation, and **Syd711**, the developer of VPin-Studio, for his assistance and discussions on integration.

## License

PinRead software is distributed under the MIT License. Third-party components and map content retain their respective licenses; see [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt).

For installation, configuration and supported-ROM inventory details see [USAGE.md](USAGE.md). For release history see [CHANGELOG.md](CHANGELOG.md).
