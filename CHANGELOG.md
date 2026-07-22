# Changelog

All notable changes to this project are documented here.
Format loosely follows [Keep a Changelog](https://keepachangelog.com/).

## [Unreleased]

### Added

- Windows installer build: `installer/build_installer.ps1`, PyInstaller spec, Inno Setup script, `Install-Portable.ps1`.
- `acbatch.paths` — frozen layout (`_internal` resources + writable dirs beside `.exe`).
- `docs/` documentation set (case study, architecture, testing, config, troubleshooting, …).
- `LICENSE` (MIT), `CONTRIBUTING.md`, `SECURITY.md`, `AGENTS.md`.
- `pyproject.toml` with optional `[dev]` extras; `pytest` unit tests (no AutoCAD).
- GitHub Actions workflow for Python tests on Ubuntu.
- `acbatch/status.py` — testable `parse_acb_status` helper.
- `examples/m05-sample.csv` and `examples/minimal/`.

## [0.1.0] - 2025 (initial public history)

### Added

- Python orchestrator with ten modules (m01–m10), AutoLISP libraries, config-driven pipeline.
- Headless accoreconsole integration with SECURELOAD, UTF-16LE decode, resume, concurrency.
- tkinter GUI with per-run folder selection.
- English codebase; GUI i18n (en / zh / ja / ko); `HELP.md`.
- `DEVELOPMENT.md` consolidated rebuild specification.
- Verified on AutoCAD 2027 accoreconsole: m01, m03, m04, m08, m10.

[Unreleased]: https://github.com/RenNew1/AutoCADBatchTaskGenerator/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/RenNew1/AutoCADBatchTaskGenerator/releases/tag/v0.1.0