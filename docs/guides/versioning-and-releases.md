# Versioning and releases — P3IF

P3IF uses Semantic Versioning. Current version: `2.5.0` (released 2026-07-23).

## Where the version appears

| File | Field |
| --- | --- |
| `pyproject.toml` | `[project].version = "2.5.0"` |
| `src/p3if/__init__.py` | `__version__ = "2.5.0"` |
| `CITATION.cff` | `version: "2.5.0"` |
| `CHANGELOG.md` (root) | newest released heading `## [2.5.0] - 2026-07-23`; keeps `## [Unreleased]` |
| `codemeta.json` | `"version": "2.5.0"` |
| `docs/manuscript/config.yaml` | `paper.version: "2.5.0"` |

Check with:

```bash
python scripts/check_versioning.py
```

## Changelog maintenance

- `CHANGELOG.md` at the repository root satisfies the docxology standard
  (Keep a Changelog headings; newest released heading matches the package
  version) and links to the detailed maintained changelog at
  `docs/releases/CHANGELOG.md`.
- `docs/releases/CHANGELOG.md` remains the authoritative detailed history
  (`Unreleased` plus 2.5.0 down to 2.0.0); `docs/releases/README.md` links the
  GitHub v2.5.0 release. When releasing a new version, update both files,
  `docs/releases/v<version>.md`, and every version field above together.
- The v2.5.0 release was a type-annotations and test-coverage release: fixed
  `OperationFailedError` constructor, added type annotations, `AnalysisReport`
  `__repr__`, and new tests. It also includes the earlier interchange,
  analysis, audit, transition, visualization, and repository-standard work
  recorded in the detailed changelog.

## Release checklist

1. Run `uv lock --check`, `uv sync --frozen`, the lint/type/test/build commands
   in [../verification.md](../verification.md), and
   `python scripts/render_manuscript.py --root . --check`.
2. Update `pyproject.toml`, `src/p3if/__init__.py`, `CITATION.cff`,
   `CHANGELOG.md`, `docs/releases/CHANGELOG.md`, `docs/releases/v<version>.md`,
   `codemeta.json`, and `docs/manuscript/config.yaml`.
3. Tag/publish only with maintainer authorization. Never move or delete tags
   or minted DOIs; cite via [../../CITATION.cff](../../CITATION.cff)
   (`license: MIT`, repository code `https://github.com/docxology/p3if`).
