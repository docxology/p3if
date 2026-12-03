# Maintaining P3IF release records

Record changes under `Unreleased` until they belong to a tagged release. Use
the tag and release date to describe what shipped. Preserve older entries
with their historical version and interpreter details. [Changelog](CHANGELOG.md) ·
[Release index](README.md)

Verify current package versions and the Python floor in the package metadata.
Check CI separately for the actual tested versions. [Package metadata](../../pyproject.toml) ·
[CI workflow](../../.github/workflows/ci.yml)
