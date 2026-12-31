# Changelog

All notable changes to P3IF are documented in this root changelog. The format
follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
[Calendar Versioning](https://calver.org/). The detailed
release-by-release history is maintained in
[docs/releases/CHANGELOG.md](docs/releases/CHANGELOG.md); this root file keeps
the released headings and links required by the docxology public-repository
standard.

## [Unreleased]

### Added

- Docxology public-repository standard surfaces: `CHANGELOG.md` (this root
  file), `codemeta.json`, `compliance_profile.yaml`, `run.sh`,
  `docs/documentation-index.md`, `docs/repository-standard.md`,
  `docs/verification.md`, `docs/guides/`, `docs/api/index.md`,
  `docs/releases/v2.5.0.md`, offline manuscript render/version scripts, and
  repository-standard contract tests.
- `docs/manuscript/config.yaml` now lists the six existing manuscript sections
  (`00_abstract.md`, `01_background.md`, `02_methods.md`, `03_results.md`,
  `04_discussion.md`, `99_references.md`).
- `CITATION.cff` records the software version and `README.md` documents
  testing and citation.
- `.github/workflows/compliance.yml` with SHA-pinned actions running standard
  contract tests, manuscript validation/render/check, version consistency, and
  the compliance audit.

### Fixed

- Framework copies now isolate nested pattern and relationship data. Dimension
  moves reject occupied targets before modifying any relationships.
- The v2 API combines pattern and relationship filters before pagination,
  counts each relationship once and returns computed pattern analysis.
- YAML readers can load the compliance profile's license description.

### Security

- Update locked kaleido to 1.5.2 (and choreographer to 1.4.0), which drops the
  orjson dependency and removes the unpatched orjson package from `uv.lock`.

## [2026.12.29] (planned)

### Changed

- Use CalVer for new development. Keep the published 2.5.0 edition and
  its release notes under their original version.
- Use the package version for framework metadata and JSON exports.

## [2.5.0] - 2026-07-23

Type-annotations and test-coverage release: fixed the `OperationFailedError`
constructor and added type annotations, `AnalysisReport.__repr__`, and new
tests (see [docs/releases/CHANGELOG.md](docs/releases/CHANGELOG.md) for the full
entry).

## Earlier releases

See [docs/releases/CHANGELOG.md](docs/releases/CHANGELOG.md) for 2.4.0, 2.3.0,
2.2.0, 2.1.0, and 2.0.0 entries.
