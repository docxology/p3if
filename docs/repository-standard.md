# Repository standard compliance — P3IF

This repository follows the docxology public-repository standard described in
`docxology/template_docxology_public` (`compliance_profile.yaml`, version 0.1.0).

## Status

- Required layout: `docs/`, `docs/manuscript/`, `docs/api/`, `docs/guides/`,
  `tests/`, `.github/workflows/`.
- Release metadata: `README.md`, `LICENSE` (MIT), `CITATION.cff` (version
  `2026.12.29`, license `MIT`), root `CHANGELOG.md` (mirrors released headings and
  links to the detailed `docs/releases/CHANGELOG.md`), `AGENTS.md`,
  `CONTRIBUTING.md` (kept unchanged; points to `docs/contributing.md`),
  `pyproject.toml`, `codemeta.json`, `compliance_profile.yaml`, `run.sh`.
- Verification: see [verification.md](verification.md).

## Package layout and manifest

- Python package at `src/p3if` (`__version__ = "2026.12.29"`), requiring Python
  3.13 or later; `pyproject.toml` declares version `2026.12.29`, MIT license, the
  console script `p3if = "p3if.cli:main"`, dependencies, optional extras, and
  dev dependency group; `uv.lock` locks the environment.
- `CITATION.cff` carries title, author, repository code, `license: MIT`, and
  `version: "2026.12.29"`.
- `codemeta.json` carries name P3IF, version `2026.12.29`, MIT license URL, and the
  correct repository URL.

## Versioning

The planned development version is `2026.12.29`. Keep these CalVer fields in sync.

| File | Field |
| --- | --- |
| `pyproject.toml` | `[project].version` |
| `src/p3if/__init__.py` | `__version__` |
| `CITATION.cff` | `version` |
| `CHANGELOG.md` (root) | first numbered heading `## [2026.12.29] (planned)` |
| `codemeta.json` | `"version"` |
| `docs/manuscript/config.yaml` | `paper.version` |

Check with `python scripts/check_versioning.py`. The root `CHANGELOG.md`
summarizes releases and links to the maintained detailed changelog at
`docs/releases/CHANGELOG.md`; `docs/releases/` also holds `v2.5.0.md`.

## Manuscript

`docs/manuscript/config.yaml` lists the six existing ordered sections:

1. `00_abstract.md`
2. `01_background.md`
3. `02_methods.md`
4. `03_results.md`
5. `04_discussion.md`
6. `99_references.md`

All are non-empty, placeholder-free, and inside `docs/manuscript/`;
`references.bib` cites RFC 8259 (JSON). `docs/manuscript/README.md` documents
the repository's own replay + pinned Template rebuild recipe; the standard
offline validation/render uses `scripts/render_manuscript.py`. The
`docs/manuscript/` directory also holds JSON study receipts, manifests, and
archived packet directories with their own `AGENTS.md` ownership rules; those
are preserved unchanged.

## Tests and CI

- Full test suite: pytest across `tests/unit/`, `tests/integration/`, and
  `tests/visualization/` (existing suite plus the standard contract test
  `test_repository_standard.py`); `pytest.ini` defaults to
  `-n auto --dist loadgroup`. Run with `uv run --no-sync pytest tests/ -n 2`
  (cap workers on shared machines).
- `tests/unit/test_repository_standard.py` parses the compliance profile with
  PyYAML when available. It also checks the required docs, placeholder-free
  manuscript sections, version `2026.12.29` consistency, README test and citation
  text, MIT license and existing CONTRIBUTING pointer.
- Existing `.github/workflows/ci.yml` matrix (Python 3.13, 3.14, 3.15.2) runs
  `uv lock --check`, `uv sync --frozen`, ruff, black, mypy, `pytest tests/
  --cov=p3if`, and `uv build`.
- Added `.github/workflows/compliance.yml` with SHA-pinned
  `actions/checkout@3d3c42e5…` (v7.0.1) and `actions/setup-python@6d4fd22b…`
  (v7.1.0): runs the standard contract tests, manuscript
  validate/render/check, version consistency, and the compliance audit.

## Deviations/notes

- `docs/manuscript/` contains additional study receipts, manifests, and
  packet directories beyond the six manuscript sections; they are preserved
  and listed in `docs/documentation-index.md`.
- `docs/api/index.md` is a curated index (not machine-generated); the existing
  `docs/api/README.md` remains the detailed web JSON API v2 reference.
- `CONTRIBUTING.md` was intentionally left as the existing pointer to
  `docs/contributing.md`.
