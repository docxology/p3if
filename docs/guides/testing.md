# Testing — P3IF

Tests live under `tests/` (`unit/`, `integration/`, `visualization/`, plus
`data/`, `fixtures/`, and `utils/`). `pytest.ini` sets `testpaths = tests`,
`pythonpath = src`, and `-n auto --dist loadgroup`; `tests/conftest.py` adds
`src` to `sys.path` and groups test modules that write fixed repository paths
onto one xdist worker.

## Run the full suite

```bash
uv lock --check
uv sync --frozen
uv run --no-sync pytest tests/ -n 2
```

Cap `-n` on shared machines; CI runs `uv run --no-sync pytest tests/
--cov=p3if --cov-report=xml` across Python 3.13, 3.14, and 3.15.2 (see
`.github/workflows/ci.yml`).

## Run the repository-standard contract tests alone

```bash
python -m pytest -q -o addopts="" --noconftest tests/unit/test_repository_standard.py
```

The tests check docs, manuscript sections, version `2026.12.29` consistency,
README, MIT license and the CONTRIBUTING pointer. The profile parsing test
requires PyYAML and skips when it is absent. The locked environment and
compliance job include PyYAML.

## Conventions

- The repository prohibits mocking behavior under test; use real P3IF classes
  and `pytest.skip` when an optional dependency is missing (see
  `tests/AGENTS.md`).
- Lint and type gates in CI: `uv run --no-sync ruff check src tests`,
  `uv run --no-sync black --check src tests`,
  `uv run --no-sync mypy src/p3if --ignore-missing-imports`.
- `tests/visualization/test_output/` is committed output from past test runs,
  not an input the suite asserts on.
- CI also runs `.github/workflows/compliance.yml` for manuscript validation,
  version consistency, and the compliance audit.
