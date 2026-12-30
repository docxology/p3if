# Verification — P3IF

Run these commands from a clean checkout on the exact commit under review.
Python 3.13 or later is required; the locked environment uses [uv](https://docs.astral.sh/uv/).

## 1. Full test suite (locked environment)

```bash
uv lock --check
uv sync --frozen
uv run --no-sync pytest tests/ -n 2
```

`pytest.ini` sets `testpaths = tests`, `pythonpath = src`, and defaults to
`-n auto --dist loadgroup`; `-n 2` caps workers on shared machines while
preserving the load groups that serialize tests writing fixed paths (see
`tests/conftest.py`). In CI the tracked matrix runs
`uv run --no-sync pytest tests/ --cov=p3if --cov-report=xml` on Python 3.13,
3.14, and 3.15.2 after ruff, black, and mypy.

The standard contract tests can also be run alone without the scientific
stack. Observed on adoption: `tests/unit` with `-n 2` reported
`395 passed, 1 skipped`; the standard file alone reported `4 passed`.

The full suite also collects the standard contract tests. Install PyYAML
alongside pytest to include the compliance profile parsing check when running
them separately.

```bash
python -m pytest -q -o addopts="" --noconftest tests/unit/test_repository_standard.py
```

Proves: required standard docs exist; `docs/manuscript/config.yaml` lists the
six real sections, which exist, are non-empty, and contain no placeholders;
`references.bib` cites RFC 8259; version `2026.12.29` agrees across
`pyproject.toml`, `src/p3if/__init__.py`, `CITATION.cff`, root `CHANGELOG.md`,
`codemeta.json`, and `docs/manuscript/config.yaml`; README mentions docs,
test, license, and citation; MIT license and existing CONTRIBUTING pointer are
intact. Observed on adoption: `4 passed`.

## 2. Lint, types, build (CI equivalents)

```bash
uv run --no-sync ruff check src tests
uv run --no-sync black --check src tests
uv run --no-sync mypy src/p3if --ignore-missing-imports
uv build
```

## 3. Manuscript validate, render, and check (offline standard renderer)

```bash
python -m pip install pyyaml
python scripts/render_manuscript.py --root . --formats md,html
python scripts/render_manuscript.py --root . --check
```

Validates the six files listed in `docs/manuscript/config.yaml` (exist,
non-empty, inside `docs/manuscript/`, no `{{token}}`/`<<TOKEN>>`
placeholders), renders Markdown + HTML to ignored `output/manuscript/` with a
deterministic `render_manifest.json`, and `--check` confirms source and output
SHA-256 digests match the manifest. Observed on adoption: `manuscript.files: 6
sections`, all listed checks PASS.

The full scientific replay that produces the manuscript measurements and PDF
uses the pinned Template pipeline documented in
[docs/manuscript/README.md](manuscript/README.md) (`python -m
docs.reproduce_interchange` + Template stages 03/04); it needs uv, Pandoc with
matching pandoc-crossref, and XeLaTeX.

## 4. Version consistency

```bash
python scripts/check_versioning.py
```

Expected:

```text
PASS pyproject version: 2026.12.29
PASS src/p3if/__init__.py __version__: 2026.12.29
PASS CITATION.cff version: 2026.12.29
PASS CHANGELOG newest: 2026.12.29
```

## 5. Repository compliance audit

```bash
python -m pip install pyyaml
git clone --quiet https://github.com/docxology/template_docxology_public.git /tmp/template_docxology_public
DOCXOLOGY_STANDARD_ROOT=/tmp/template_docxology_public python scripts/check_compliance.py --root .
```

`scripts/check_compliance.py` is a thin wrapper that runs the authoritative
audit from the `DOCXOLOGY_STANDARD_ROOT` checkout; it prints a clear error if
that variable is unset.

Expected: all required checks pass; on adoption the audit reports 49/49
required checks passed and 0 recommended warnings (when run with the optional
`docs/releases/` and `docs/api/index.md` additions in place).

## CI

- `.github/workflows/ci.yml` (existing, unchanged): test matrix on Python
  3.13, 3.14, 3.15.2 with locked `uv sync --frozen`, ruff, black, mypy,
  `pytest tests/ --cov=p3if --cov-report=xml`, and `uv build`.
- `.github/workflows/compliance.yml` (added): SHA-pinned `actions/checkout`
  v7.0.1 and `actions/setup-python` v7.1.0; runs the standard contract tests,
  manuscript validate/render/check, version consistency, and compliance audit.
