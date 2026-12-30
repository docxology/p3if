# Versioning and releases — P3IF

P3IF uses CalVer for new development. The planned version is `2026.12.29`.
Use `YYYY.MM.DD` and append a positive revision such as `.1` for another
version on the same day. Add `date-released` to the citation only when the
software is published. The [2.5.0 release](../releases/v2.5.0.md) retains
its July 23, 2026 publication date.

Keep zero padding in the source metadata. Python packaging normalizes the
numeric components in the lockfile and built distributions. For example,
the source date `2027.01.03` becomes `2027.1.3` there. Regenerate the lockfile
with `uv lock` and review the root package record before committing.

## Where the version appears

| File | Field |
| --- | --- |
| `VERSION`, `uv.lock`, `.zenodo.json`, `compliance_profile.yaml` | project version `2026.12.29` |
| `pyproject.toml` | `[project].version = "2026.12.29"` |
| `src/p3if/__init__.py` | `__version__ = "2026.12.29"` |
| `CITATION.cff` | `version: "2026.12.29"` |
| `CHANGELOG.md` (root) | first numbered heading `## [2026.12.29] (planned)` |
| `codemeta.json` | `"version": "2026.12.29"` |
| `docs/manuscript/config.yaml` | `paper.version: "2026.12.29"` |

Check with:

```bash
python scripts/check_versioning.py
```

## Changelog maintenance

- `CHANGELOG.md` at the repository root satisfies the docxology standard
  (Keep a Changelog headings; first numbered heading matches the package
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
