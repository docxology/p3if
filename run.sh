#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

PYTHON="${PYTHON:-python3}"

# Full repository suite in the locked environment (pytest.ini defaults to -n auto;
# cap workers for shared machines). Skip when uv is unavailable.
if command -v uv >/dev/null 2>&1; then
  uv run --no-sync pytest tests/ -n 2
else
  "$PYTHON" -m pytest -q -o addopts="" --noconftest tests/unit/test_repository_standard.py
fi

# Standard manuscript validate/render/check (requires pyyaml) and version check.
"$PYTHON" scripts/render_manuscript.py --root . --formats md,html
"$PYTHON" scripts/render_manuscript.py --root . --check
"$PYTHON" scripts/check_versioning.py
